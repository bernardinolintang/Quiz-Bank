"""Compute similarity between questions and populate `similar_pairs` table.

Usage (from repo root):
  python backend/compute_similarity.py --limit 500 --min-score 0.6 --top-k 5

It will try to use `sentence_transformers` if available for embeddings + cosine similarity.
If not available, falls back to `rapidfuzz` token_sort_ratio normalized to [0,1].

This script is best-effort and idempotent: it will upsert scores for pairs that meet min-score.
"""
import os
import sys
import math
import argparse
import logging
from typing import List, Tuple
import uuid
import datetime as dt
from sqlalchemy import text

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# import app & db similarly to other scripts
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from backend.app import app, db
except Exception:
    import importlib.util, pathlib
    p = pathlib.Path(__file__).resolve().parent / 'app.py'
    spec = importlib.util.spec_from_file_location('app_module', str(p))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    app = getattr(mod, 'app')
    db = getattr(mod, 'db')


def fetch_questions(limit: int = None, dataset: str = None) -> List[Tuple[str, str]]:
    """Return list of (id, text) for questions with content."""
    with app.app_context():
        sql = "SELECT id, COALESCE(title,'') || '\n' || COALESCE(content,'') AS text FROM questions WHERE (content IS NOT NULL AND content <> '')"
        params = {}
        if dataset:
            sql += ' AND COALESCE(dataset,\'\') = :ds'
            params['ds'] = dataset
        if limit:
            sql += ' LIMIT :lim'
            params['lim'] = int(limit)
        # Ensure textual SQL is explicitly wrapped with sqlalchemy.text() to be compatible
        # with SQLAlchemy versions that require explicit TextClause objects.
        rows = db.session.execute(text(sql), params).mappings().all()
        return [(r['id'], r['text'] or '') for r in rows]


def upsert_pair(qa: str, qb: str, score: float):
    """Insert or update a similar_pairs row. Stores pair ordered (a < b)."""
    a, b = (qa, qb) if qa < qb else (qb, qa)
    with app.app_context():
        # Try update
        try:
            res = db.session.execute(text("SELECT id FROM similar_pairs WHERE question_a = :a AND question_b = :b"), {'a': a, 'b': b}).mappings().first()
            if res:
                db.session.execute(text("UPDATE similar_pairs SET score = :s WHERE id = :id"), {'s': float(score), 'id': res['id']})
            else:
                nid = os.urandom(8).hex()
                db.session.execute(text("INSERT INTO similar_pairs (id, question_a, question_b, score) VALUES (:id, :a, :b, :s)"), {'id': nid, 'a': a, 'b': b, 's': float(score)})
            db.session.commit()
        except Exception:
            try:
                db.session.rollback()
            except Exception:
                pass


def compute_with_embeddings(texts: List[str]):
    try:
        from sentence_transformers import SentenceTransformer
        import numpy as np
    except Exception:
        log.info('sentence_transformers not available; skipping embeddings')
        return None
    model_name = os.getenv('SENTENCE_TRANSFORMER_MODEL', 'all-MiniLM-L6-v2')
    model = SentenceTransformer(model_name)
    embs = model.encode(texts, convert_to_numpy=True, show_progress_bar=True)
    # normalize
    norms = (embs * embs).sum(axis=1) ** 0.5
    norms[norms == 0] = 1.0
    embs = embs / norms[:, None]
    return embs


def cosine_sim_matrix(embs):
    import numpy as np
    return float(0),  # placeholder


def compute_similarity(args):
    rows = fetch_questions(limit=args.limit, dataset=args.dataset)
    if not rows:
        log.info('No questions found to process')
        return

    ids = [r[0] for r in rows]
    texts = [r[1] for r in rows]

    # try embeddings first
    embs = compute_with_embeddings(texts)
    use_embeddings = embs is not None

    if use_embeddings:
        import numpy as np
        # cosine similarity matrix via dot product of normalized vectors
        sim = np.dot(embs, embs.T)
        n = len(ids)
        for i in range(n):
            # get top-k indices excluding self
            row = sim[i]
            idxs = list(range(n))
            pairs = []
            for j in idxs:
                if i == j:
                    continue
                score = float(row[j])
                if score >= args.min_score:
                    pairs.append((j, score))
            pairs.sort(key=lambda x: x[1], reverse=True)
            for j, score in pairs[:args.top_k]:
                upsert_pair(ids[i], ids[j], score)
    else:
        # fallback to rapidfuzz
        try:
            from rapidfuzz import fuzz
        except Exception:
            log.error('No similarity backend available (sentence_transformers or rapidfuzz). Install one to run similarity worker.')
            return

        n = len(ids)
        for i in range(n):
            scores = []
            for j in range(i + 1, n):
                try:
                    s = fuzz.token_sort_ratio(texts[i][:10000], texts[j][:10000]) / 100.0
                except Exception:
                    s = 0.0
                if s >= args.min_score:
                    scores.append((j, s))
            scores.sort(key=lambda x: x[1], reverse=True)
            for j, s in scores[:args.top_k]:
                upsert_pair(ids[i], ids[j], float(s))


def compute_for_single_question(qid: str, top_k: int = 5, min_score: float = 0.6, dataset: str = None):
    """Compute similarity of a single question against others and upsert top_k pairs."""
    with app.app_context():
        # ensure jobs table exists
        try:
            db.session.execute(text('''
            CREATE TABLE IF NOT EXISTS similarity_jobs (
                id TEXT PRIMARY KEY,
                question_id TEXT,
                status TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                started_at TIMESTAMP,
                finished_at TIMESTAMP,
                error TEXT
            );
            '''))
            db.session.commit()
        except Exception:
            try:
                db.session.rollback()
            except Exception:
                pass

        # create job record
        job_id = str(uuid.uuid4())
        try:
            db.session.execute(text('INSERT INTO similarity_jobs (id, question_id, status, created_at) VALUES (:id, :q, :s, :c)'),
                               {'id': job_id, 'q': qid, 's': 'queued', 'c': dt.datetime.now(dt.timezone.utc)})
            db.session.commit()
        except Exception:
            try:
                db.session.rollback()
            except Exception:
                pass

        # mark running
        try:
            db.session.execute(text('UPDATE similarity_jobs SET status = :s, started_at = :st WHERE id = :id'),
                               {'s': 'running', 'st': dt.datetime.now(dt.timezone.utc), 'id': job_id})
            db.session.commit()
        except Exception:
            pass

        # perform computation and record failures
        try:
            # fetch target text
            # fetch the target question text; wrap SQL in text()
            row = db.session.execute(text("SELECT id, COALESCE(title,'') || '\n' || COALESCE(content,'') AS text FROM questions WHERE id = :q"), {'q': qid}).mappings().first()
            if not row:
                log.warning('Question %s not found', qid)
                return
            target_text = row['text'] or ''

            # fetch candidates
            sql = "SELECT id, COALESCE(title,'') || '\n' || COALESCE(content,'') AS text FROM questions WHERE id != :q"
            params = {'q': qid}
            if dataset:
                sql += ' AND COALESCE(dataset,\'\') = :ds'
                params['ds'] = dataset
            # fetch candidate questions; wrap SQL in text()
            rows = db.session.execute(text(sql), params).mappings().all()
            if not rows:
                return

            ids = [r['id'] for r in rows]
            texts = [r['text'] or '' for r in rows]

            # try embeddings
            embs = None
            try:
                from sentence_transformers import SentenceTransformer
                import numpy as np
                model_name = os.getenv('SENTENCE_TRANSFORMER_MODEL', 'all-MiniLM-L6-v2')
                model = SentenceTransformer(model_name)
                target_emb = model.encode([target_text], convert_to_numpy=True)
                cand_embs = model.encode(texts, convert_to_numpy=True)
                # normalize
                def norm(e):
                    n = (e * e).sum() ** 0.5
                    return e / (n if n else 1.0)
                tvec = norm(target_emb[0])
                cvecs = [norm(c) for c in cand_embs]
                scores = [float((tvec * c).sum()) for c in cvecs]
                pairs = sorted([(ids[i], scores[i]) for i in range(len(ids))], key=lambda x: x[1], reverse=True)
                for other_id, score in pairs[:top_k]:
                    if score >= min_score:
                        upsert_pair(qid, other_id, float(score))
                # finished successfully
                try:
                    db.session.execute(text('UPDATE similarity_jobs SET status = :s, finished_at = :ft WHERE id = :id'),
                                       {'s': 'done', 'ft': dt.datetime.now(dt.timezone.utc), 'id': job_id})
                    db.session.commit()
                except Exception:
                    pass
                return
            except Exception:
                # fall through to rapidfuzz path
                pass

            # rapidfuzz fallback
            try:
                from rapidfuzz import fuzz
            except Exception:
                err_msg = 'No similarity backend available for single-question compute'
                log.error(err_msg)
                try:
                    db.session.execute(text('UPDATE similarity_jobs SET status = :s, error = :err, finished_at = :ft WHERE id = :id'),
                                       {'s': 'failed', 'err': err_msg, 'ft': dt.datetime.now(dt.timezone.utc), 'id': job_id})
                    db.session.commit()
                except Exception:
                    pass
                return

            scores = []
            for i, txt in enumerate(texts):
                try:
                    s = fuzz.token_sort_ratio(target_text[:10000], txt[:10000]) / 100.0
                except Exception:
                    s = 0.0
                if s >= min_score:
                    scores.append((ids[i], s))
            scores.sort(key=lambda x: x[1], reverse=True)
            for other_id, s in scores[:top_k]:
                upsert_pair(qid, other_id, float(s))

            # finished
            try:
                db.session.execute(text('UPDATE similarity_jobs SET status = :s, finished_at = :ft WHERE id = :id'),
                                   {'s': 'done', 'ft': dt.datetime.now(dt.timezone.utc), 'id': job_id})
                db.session.commit()
            except Exception:
                pass
        except Exception as e:
            # record failure on job
            try:
                db.session.execute(text('UPDATE similarity_jobs SET status = :s, error = :err, finished_at = :ft WHERE id = :id'),
                                   {'s': 'failed', 'err': str(e), 'ft': dt.datetime.now(dt.timezone.utc), 'id': job_id})
                db.session.commit()
            except Exception:
                try:
                    db.session.rollback()
                except Exception:
                    pass
            log.exception('similarity job %s failed: %s', job_id, e)
            return


def enqueue_compute_for_single_question(qid: str):
    """Start compute_for_single_question in a daemon thread and return immediately.

    This wrapper ensures failures are isolated to the background thread. The
    compute_for_single_question function already records job status, but this
    wrapper will log and attempt to mark a job failed if an unexpected
    exception escapes.
    """
    import threading

    def _run():
        try:
            compute_for_single_question(qid)
        except Exception as e:
            # best-effort: record a failed job if possible
            try:
                with app.app_context():
                    jid = str(uuid.uuid4())
                    try:
                        db.session.execute(text('INSERT INTO similarity_jobs (id, question_id, status, created_at, finished_at, error) VALUES (:id, :q, :s, :c, :f, :err)'),
                                        {'id': jid, 'q': qid, 's': 'failed', 'c': dt.datetime.now(dt.timezone.utc), 'f': dt.datetime.now(dt.timezone.utc), 'err': str(e)})
                        db.session.commit()
                    except Exception:
                        try:
                            db.session.rollback()
                        except Exception:
                            pass
            except Exception:
                pass
            log.exception('enqueue wrapper caught exception for question %s: %s', qid, e)

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return t



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=500)
    parser.add_argument('--min-score', type=float, default=0.6)
    parser.add_argument('--top-k', type=int, default=5)
    parser.add_argument('--dataset', type=str, default=None)
    args = parser.parse_args()
    log.info('Starting similarity compute: limit=%s min_score=%s top_k=%s dataset=%s', args.limit, args.min_score, args.top_k, args.dataset)
    compute_similarity(args)


if __name__ == '__main__':
    main()
