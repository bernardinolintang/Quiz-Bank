from flask import Blueprint, request, jsonify, current_app
import uuid
from sqlalchemy import text

bp = Blueprint('analytics', __name__, url_prefix='/cohorts')


@bp.route('/<cid>/results', methods=['POST'])
def ingest_cohort_results(cid):
    body = request.get_json() or {}
    results = body.get('results') or []
    if not isinstance(results, list):
        return jsonify({'error': 'results must be a list'}), 400

    inserted = 0
    updated = 0
    affected = set()

    for r in results:
        qid = r.get('question_id')
        if not qid:
            continue
        attempts = int(r.get('attempts') or 0)
        correct = int(r.get('correct') or 0)
        avg_time = float(r.get('avg_time') or 0)
        last_seen = r.get('last_seen_at')

        # upsert by question_id + cohort
        existing = current_app.db.session.execute(
            text('SELECT id FROM cohort_results WHERE question_id = :q AND cohort = :c'),
            {'q': qid, 'c': cid}
        ).mappings().first()

        if existing:
            current_app.db.session.execute(
                text('UPDATE cohort_results SET attempts = :a, correct = :corr, avg_time = :at, last_seen_at = :ls WHERE id = :id'),
                {'a': attempts, 'corr': correct, 'at': avg_time, 'ls': last_seen, 'id': existing['id']}
            )
            updated += 1
        else:
            nid = str(uuid.uuid4())
            current_app.db.session.execute(
                text('INSERT INTO cohort_results (id, question_id, cohort, attempts, correct, avg_time, last_seen_at) VALUES (:id, :q, :c, :a, :corr, :at, :ls)'),
                {'id': nid, 'q': qid, 'c': cid, 'a': attempts, 'corr': correct, 'at': avg_time, 'ls': last_seen}
            )
            inserted += 1

        affected.add(qid)

    current_app.db.session.commit()

    # recompute aggregate metrics for affected questions
    for q in list(affected):
        row = current_app.db.session.execute(
            text('SELECT SUM(attempts) AS total_attempts, SUM(correct) AS total_correct, MAX(last_seen_at) AS last_seen FROM cohort_results WHERE question_id = :q'),
            {'q': q}
        ).mappings().first()

        total_attempts = int(row['total_attempts'] or 0)
        total_correct = int(row['total_correct'] or 0)
        last_seen = row['last_seen']

        difficulty = None
        if total_attempts > 0:
            success_rate = total_correct / total_attempts
            difficulty = 1.0 - success_rate

        # update questions table (multiple column names may exist depending on migration)
        try:
            current_app.db.session.execute(
                text('UPDATE questions SET difficulty = :d, times_used = COALESCE(times_used,0) + :inc, last_used = :lu WHERE id = :q'),
                {'d': difficulty, 'inc': total_attempts, 'lu': last_seen, 'q': q}
            )
        except Exception:
            pass

        try:
            current_app.db.session.execute(
                text('UPDATE questions SET difficulty_score = :d, times_used = COALESCE(times_used,0) + :inc, last_used_at = :lu WHERE id = :q'),
                {'d': difficulty, 'inc': total_attempts, 'lu': last_seen, 'q': q}
            )
        except Exception:
            pass

    current_app.db.session.commit()

    return jsonify({'inserted': inserted, 'updated': updated, 'affected': list(affected)})


@bp.route('/similarity/jobs', methods=['GET'])
def list_similarity_jobs():
    try:
        rows = current_app.db.session.execute(text('SELECT id, question_id, status, created_at, started_at, finished_at FROM similarity_jobs ORDER BY created_at DESC LIMIT 100')).mappings().all()
        return jsonify({'jobs': [dict(r) for r in rows]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/similarity/jobs/<job_id>', methods=['GET'])
def get_similarity_job(job_id):
    try:
        row = current_app.db.session.execute(text('SELECT * FROM similarity_jobs WHERE id = :id'), {'id': job_id}).mappings().first()
        if not row:
            return jsonify({'error': 'not found'}), 404
        return jsonify(dict(row))
    except Exception as e:
        return jsonify({'error': str(e)}), 500
