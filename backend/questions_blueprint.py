from flask import Blueprint, request, jsonify, current_app
import logging
import os
from sqlalchemy import text
import threading
import uuid
import os
from zipfile import ZipFile
from typing import List, Dict, Any
import json
try:
    import requests
except Exception:
    requests = None

bp = Blueprint('questions', __name__, url_prefix='/api/questions')

# Import our new extractors
try:
    from backend.file_extractors import extract_any_file, parse_question_from_text
    from backend.pdf_to_latex import pdf_to_latex, extract_text_from_pdf
except ImportError:
    extract_any_file = None
    parse_question_from_text = None
    pdf_to_latex = None
    extract_text_from_pdf = None


@bp.route('/ingest_zip', methods=['POST'])
def ingest_zip():
    # Accept multipart/form-data with file field 'file'
    log = logging.getLogger(__name__)
    try:
        db_url = getattr(current_app.db, 'engine').url
    except Exception:
        db_url = current_app.config.get('SQLALCHEMY_DATABASE_URI')
    log.info('ingest_zip called; DB URL=%s cwd=%s', db_url, os.getcwd())
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'missing file field "file"'}), 400

    filename = f.filename or f'{uuid.uuid4()}.zip'
    tmpdir = current_app.config.get('TEMP_UPLOAD_DIR', '/tmp')
    os.makedirs(tmpdir, exist_ok=True)
    dest = os.path.join(tmpdir, filename)
    f.save(dest)

    inserted = []
    updated = []
    errors = []

    try:
        with ZipFile(dest, 'r') as z:
            # delegate to existing ingest helper if available
            try:
                from scripts.ingest_files import parse_metadata_from_zip, extract_text_any, upsert_question
            except Exception:
                parse_metadata_from_zip = None
                extract_text_any = None
                upsert_question = None

            meta = parse_metadata_from_zip(z) if parse_metadata_from_zip else {}

            for name in z.namelist():
                if name.endswith('/'):
                    continue
                try:
                    data = z.read(name)
                    # write to a temp file to reuse extractors
                    tf = os.path.join(tmpdir, f'{uuid.uuid4()}_{os.path.basename(name)}')
                    with open(tf, 'wb') as out:
                        out.write(data)

                    content, err = (None, 'no extractor')
                    if extract_text_any:
                        try:
                            content, err = extract_text_any(tf)
                        except Exception as e:
                            err = str(e)

                    # If we have a parser that can split a file into multiple
                    # question dicts, use it and insert each resulting question.
                    try:
                        if parse_question_from_text and content:
                            parsed = parse_question_from_text(content, os.path.splitext(name)[1].lstrip('.'))
                        else:
                            parsed = None
                    except Exception:
                        parsed = None

                    def _make_rec_from_parsed(pdict, base_fname):
                        return {
                            'id': str(uuid.uuid4()),
                            'title': pdict.get('title') or os.path.splitext(os.path.basename(base_fname))[0],
                            'course': pdict.get('course') or meta.get(os.path.basename(base_fname), {}).get('course'),
                            'q_type': pdict.get('q_type'),
                            'content': json.dumps(pdict) if isinstance(pdict, dict) else str(pdict),
                            'file_path': tf,
                            'ext': os.path.splitext(name)[1].lower(),
                            'tags': pdict.get('tags'),
                            'difficulty': pdict.get('difficulty') or meta.get(os.path.basename(base_fname), {}).get('difficulty'),
                            'times_used': 0,
                            'last_used': None,
                            'created_by': None,
                        }

                    if parsed:
                        # parsed may be a single dict or a list
                        to_insert = parsed if isinstance(parsed, list) else [parsed]
                        for p in to_insert:
                            rec = _make_rec_from_parsed(p, name)
                            if upsert_question:
                                ok = upsert_question(rec)
                                if ok:
                                    inserted.append(rec['id'])
                                else:
                                    updated.append(rec['id'])
                            else:
                                try:
                                    current_app.db.session.execute(text(
                                        'INSERT INTO questions (id, title, course, q_type, content, file_path, ext, tags, difficulty, times_used, last_used) VALUES (:id, :title, :course, :q_type, :content, :file_path, :ext, :tags, :difficulty, :times_used, :last_used)'
                                    ), {
                                        'id': rec['id'],
                                        'title': rec['title'],
                                        'course': rec.get('course'),
                                        'q_type': rec.get('q_type'),
                                        'content': rec.get('content'),
                                        'file_path': rec.get('file_path'),
                                        'ext': rec.get('ext'),
                                        'tags': rec.get('tags'),
                                        'difficulty': rec.get('difficulty'),
                                        'times_used': rec.get('times_used', 0),
                                        'last_used': rec.get('last_used')
                                    })
                                    current_app.db.session.commit()
                                    inserted.append(rec['id'])
                                except Exception as e:
                                    try:
                                        current_app.db.session.rollback()
                                    except Exception:
                                        pass
                                    try:
                                        with open(tf + '.json', 'w', encoding='utf8') as w:
                                            import json as _j
                                            _j.dump(rec, w)
                                        inserted.append(rec['id'])
                                    except Exception:
                                        errors.append({'file': name, 'error': str(e)})
                    else:
                        rec = {
                            'id': str(uuid.uuid4()),
                            'title': os.path.splitext(os.path.basename(name))[0],
                            'course': meta.get(os.path.basename(name), {}).get('course'),
                            'q_type': None,
                            'content': content,
                            'file_path': tf,
                            'ext': os.path.splitext(name)[1].lower(),
                            'tags': None,
                            'difficulty': meta.get(os.path.basename(name), {}).get('difficulty'),
                            'times_used': 0,
                            'last_used': None,
                            'created_by': None,
                        }

                        if upsert_question:
                            ok = upsert_question(rec)
                            if ok:
                                inserted.append(rec['id'])
                            else:
                                updated.append(rec['id'])
                        else:
                            try:
                                current_app.db.session.execute(text(
                                    'INSERT INTO questions (id, title, course, q_type, content, file_path, ext, tags, difficulty, times_used, last_used) VALUES (:id, :title, :course, :q_type, :content, :file_path, :ext, :tags, :difficulty, :times_used, :last_used)'
                                ), {
                                    'id': rec['id'],
                                    'title': rec['title'],
                                    'course': rec.get('course'),
                                    'q_type': rec.get('q_type'),
                                    'content': rec.get('content'),
                                    'file_path': rec.get('file_path'),
                                    'ext': rec.get('ext'),
                                    'tags': rec.get('tags'),
                                    'difficulty': rec.get('difficulty'),
                                    'times_used': rec.get('times_used', 0),
                                    'last_used': rec.get('last_used')
                                })
                                current_app.db.session.commit()
                                inserted.append(rec['id'])
                            except Exception as e:
                                try:
                                    current_app.db.session.rollback()
                                except Exception:
                                    pass
                                try:
                                    with open(tf + '.json', 'w', encoding='utf8') as w:
                                        import json as _j
                                        _j.dump(rec, w)
                                    inserted.append(rec['id'])
                                except Exception:
                                    errors.append({'file': name, 'error': str(e)})
                    # (handled above) either parsed insertion or single rec insertion

                except Exception as e:
                    errors.append({'file': name, 'error': str(e)})

    except Exception as e:
        return jsonify({'error': 'failed to process zip', 'detail': str(e)}), 500

    # enqueue similarity jobs for newly inserted questions (background)
    if inserted:
        try:
            # use background enqueue helper so failures don't affect HTTP response
            from backend.compute_similarity import enqueue_compute_for_single_question

            for qid in inserted:
                try:
                    enqueue_compute_for_single_question(qid)
                except Exception:
                    # ignore failures to enqueue (best-effort)
                    pass
        except Exception:
            # best-effort: ignore if worker isn't available
            pass

    # normalize response keys to what the frontend expects
    return jsonify({'added': len(inserted), 'updated': len(updated), 'skipped': 0, 'errors': errors, 'inserted': inserted, 'updated_ids': updated})


@bp.route('/generate_from_dataset', methods=['POST'])
def generate_from_dataset():
    body = request.get_json() or {}
    dataset = body.get('dataset') or 'default'
    prompts = body.get('prompts') or []
    n = int(body.get('num_questions') or 5)

    try:
        from backend.ai.generate import generate_questions
    except Exception:
        def generate_questions(ds, prompts, n, difficulty_target=None):
            # fallback stub
            out = []
            for i in range(n):
                out.append({'title': f'Generated {i+1} from {ds}', 'body': f'Explain aspect {i+1}.', 'latex': None})
            return out

    drafts = generate_questions(dataset, prompts, n, body.get('difficulty_target'))
    return jsonify({'drafts': drafts})


@bp.route('/<qid>/history', methods=['GET'])
def question_history(qid):
    # lightweight implementation: read question_revisions table
    from sqlalchemy import text
    try:
        rows = current_app.db.session.execute(text('SELECT id, editor, edited_at, title FROM question_revisions WHERE question_id = :q ORDER BY edited_at DESC'), {'q': qid}).mappings().all()
        return jsonify({'history': [dict(r) for r in rows]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/<qid>/revert', methods=['POST'])
def question_revert(qid):
    body = request.get_json() or {}
    vid = body.get('version_id')
    if not vid:
        return jsonify({'error': 'missing version_id'}), 400
    from sqlalchemy import text
    try:
        # load version
        row = current_app.db.session.execute(text('SELECT title, course, q_type, content, tags FROM question_revisions WHERE id = :v'), {'v': vid}).mappings().first()
        if not row:
            return jsonify({'error': 'version not found'}), 404
        # apply to questions table
        current_app.db.session.execute(text('UPDATE questions SET title = :title, course = :course, q_type = :q_type, content = :content, tags = :tags WHERE id = :q'), {
            'title': row['title'], 'course': row['course'], 'q_type': row['q_type'], 'content': row['content'], 'tags': row['tags'], 'q': qid
        })
        current_app.db.session.commit()
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/<qid>/analytics', methods=['GET'])
def question_analytics(qid):
    """Return analytics for a question: cohort breakdown, computed difficulty, usage history, recent versions."""
    try:
        sql = "SELECT cohort, attempts, correct, avg_time, last_seen_at FROM cohort_results WHERE question_id = :q"
        rows = current_app.db.session.execute(text(sql), {'q': qid}).mappings().all()
        cohorts = [dict(r) for r in rows]
    except Exception:
        cohorts = []

    # aggregated difficulty
    difficulty = None
    try:
        agg = current_app.db.session.execute(text('SELECT SUM(attempts) AS total_attempts, SUM(correct) AS total_correct FROM cohort_results WHERE question_id = :q'), {'q': qid}).mappings().first()
        ta = int(agg['total_attempts'] or 0)
        tc = int(agg['total_correct'] or 0)
        if ta > 0:
            difficulty = 1.0 - (tc / ta)
    except Exception:
        difficulty = None

    # usage history (from usage_log or questions.times_used)
    usage = []
    try:
        rows = current_app.db.session.execute(text('SELECT used_at, used_by, assembly_id FROM usage_log WHERE question_id = :q ORDER BY used_at DESC LIMIT 50'), {'q': qid}).mappings().all()
        usage = [dict(r) for r in rows]
    except Exception:
        usage = []

    # recent versions
    versions = []
    try:
        rows = current_app.db.session.execute(text('SELECT id, editor, message, created_at FROM question_versions WHERE question_id = :q ORDER BY created_at DESC LIMIT 20'), {'q': qid}).mappings().all()
        versions = [dict(r) for r in rows]
    except Exception:
        versions = []

    return jsonify({'question_id': qid, 'difficulty': difficulty, 'cohorts': cohorts, 'usage': usage, 'versions': versions})


@bp.route('/upload_multi_format', methods=['POST'])
def upload_multi_format():
    """
    Upload questions from various file formats: PDF, HTML, Word, R, CSV, JSON, ZIP
    """
    log = logging.getLogger(__name__)
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'missing file field "file"'}), 400

    filename = f.filename or f'{uuid.uuid4()}.file'
    ext = os.path.splitext(filename)[1].lower()
    
    tmpdir = current_app.config.get('TEMP_UPLOAD_DIR', '/tmp')
    os.makedirs(tmpdir, exist_ok=True)
    dest = os.path.join(tmpdir, filename)
    f.save(dest)
    
    log.info(f'upload_multi_format called; file={filename}, ext={ext}')
    
    inserted = []
    errors = []
    
    try:
        # Handle PDF files with LaTeX conversion
        if ext == '.pdf':
            if pdf_to_latex:
                latex_content, error = pdf_to_latex(dest)
                if error:
                    return jsonify({'error': error}), 400
                
                # Create question from LaTeX
                qid = str(uuid.uuid4())
                question_data = {
                    'id': qid,
                    'title': f'PDF Import: {filename}',
                    'course': 'Imported',
                    'q_type': 'Essay',
                    'difficulty': 3,
                    'tags': 'pdf,latex',
                    'content': json.dumps({
                        'stem_md': latex_content[:1000],
                        'latex_full': latex_content,
                        'source_file': filename
                    }),
                    'times_used': 0
                }
                
                current_app.db.session.execute(text(
                    'INSERT INTO questions (id, title, course, q_type, difficulty, tags, content, times_used, created_at) '
                    'VALUES (:id, :title, :course, :q_type, :difficulty, :tags, :content, :times_used, CURRENT_TIMESTAMP)'
                ), question_data)
                current_app.db.session.commit()
                inserted.append(qid)
            else:
                return jsonify({'error': 'PDF processing not available'}), 500
        
        # Handle other file formats
        elif ext in ['.html', '.htm', '.docx', '.r', '.txt', '.md']:
            if extract_any_file and parse_question_from_text:
                extracted_text, error = extract_any_file(dest)
                if error:
                    return jsonify({'error': error}), 400

                try:
                    parsed = parse_question_from_text(extracted_text, ext[1:])
                except Exception as e:
                    # Don't fail the whole upload if parsing heuristics blow up.
                    # Log the exception for debugging and fall back to using the
                    # raw extracted text as a single-question payload.
                    log.exception('parse_question_from_text failed; falling back to raw content')
                    parsed = None

                # Normalize parsed into an iterable of question dicts. If parsing
                # returned None (or failed), create a single fallback question using
                # the raw extracted text to ensure the upload proceeds.
                to_process = parsed if isinstance(parsed, list) else ([parsed] if parsed is not None else None)
                if to_process is None:
                    p = {
                        'title': os.path.splitext(filename)[0],
                        'course': 'Imported',
                        'q_type': 'Essay',
                        'difficulty': 3,
                        'tags': ext[1:],
                        'stem_md': extracted_text[:2000] if extracted_text else ''
                    }
                    to_process = [p]
                for p in to_process:
                    qid = str(uuid.uuid4())
                    content_payload = {
                        'stem_md': p.get('stem_md', ''),
                        'explanation_md': p.get('explanation_md', ''),
                        'source_format': ext[1:],
                        'source_file': filename
                    }

                    question_data = {
                        'id': qid,
                        'title': p.get('title', filename)[:200],
                        'course': p.get('course', 'Imported')[:100],
                        'q_type': p.get('q_type', 'Essay'),
                        'difficulty': p.get('difficulty', 3),
                        'tags': p.get('tags', ext[1:]),
                        'content': json.dumps(content_payload),
                        'times_used': 0
                    }

                    current_app.db.session.execute(text(
                        'INSERT INTO questions (id, title, course, q_type, difficulty, tags, content, times_used, created_at) '
                        'VALUES (:id, :title, :course, :q_type, :difficulty, :tags, :content, :times_used, CURRENT_TIMESTAMP)'
                    ), question_data)
                    current_app.db.session.commit()
                    inserted.append(qid)
            else:
                return jsonify({'error': 'File extraction not available'}), 500
        
        # Handle ZIP files (delegate to existing ingest_zip logic)
        elif ext == '.zip':
            # Reuse existing ingest_zip logic
            with ZipFile(dest, 'r') as z:
                for name in z.namelist():
                    if name.endswith('/'):
                        continue
                    try:
                        data = z.read(name)
                        file_ext = os.path.splitext(name)[1].lower()
                        
                        # Save to temp file and process
                        tf = os.path.join(tmpdir, f"{uuid.uuid4()}_{os.path.basename(name)}")
                        with open(tf, 'wb') as out:
                            out.write(data)
                        
                        # Process based on file type
                        content_str = None
                        if file_ext == '.pdf' and pdf_to_latex:
                            latex_content, pdf_error = pdf_to_latex(tf)
                            if not pdf_error:
                                content_str = json.dumps({'stem_md': latex_content[:1000], 'latex_full': latex_content})
                            else:
                                raise Exception(f"PDF processing error: {pdf_error}")
                        elif file_ext in ['.html', '.htm', '.docx', '.r'] and extract_any_file:
                            extracted_text, extract_error = extract_any_file(tf)
                            if extract_error:
                                raise Exception(f"Text extraction error: {extract_error}")

                            # Parse into one or more questions
                            try:
                                parsed = parse_question_from_text(extracted_text, file_ext.lstrip('.')) if parse_question_from_text else None
                            except Exception:
                                parsed = None

                            if parsed:
                                items = parsed if isinstance(parsed, list) else [parsed]
                                for p in items:
                                    qid = str(uuid.uuid4())
                                    question_data = {
                                        'id': qid,
                                        'title': p.get('title', os.path.splitext(os.path.basename(name))[0])[:200],
                                        'course': p.get('course', 'Imported'),
                                        'q_type': p.get('q_type', 'Essay'),
                                        'difficulty': p.get('difficulty', 3),
                                        'tags': p.get('tags', file_ext.lstrip('.')),
                                        'content': json.dumps({'stem_md': p.get('stem_md', '')[:1000], 'full_text': extracted_text}),
                                        'times_used': 0
                                    }
                                    current_app.db.session.execute(text(
                                        'INSERT INTO questions (id, title, course, q_type, difficulty, tags, content, times_used, created_at) '
                                        'VALUES (:id, :title, :course, :q_type, :difficulty, :tags, :content, :times_used, CURRENT_TIMESTAMP)'
                                    ), question_data)
                                    current_app.db.session.commit()
                                    inserted.append(qid)
                                # skip the generic content_str path since we've inserted items
                                content_str = None
                            else:
                                content_str = json.dumps({'stem_md': extracted_text[:1000], 'full_text': extracted_text})
                        else:
                            content_str = json.dumps({'stem_md': f'Imported from {name}'})
                        
                        if content_str:
                            qid = str(uuid.uuid4())
                            question_data = {
                                'id': qid,
                                'title': os.path.splitext(os.path.basename(name))[0][:200],
                                'course': 'Imported',
                                'q_type': 'Essay',
                                'difficulty': 3,
                                'tags': file_ext[1:] if file_ext else 'imported',
                                'content': content_str,
                                'times_used': 0
                            }
                            
                            current_app.db.session.execute(text(
                                'INSERT INTO questions (id, title, course, q_type, difficulty, tags, content, times_used, created_at) '
                                'VALUES (:id, :title, :course, :q_type, :difficulty, :tags, :content, :times_used, CURRENT_TIMESTAMP)'
                            ), question_data)
                            current_app.db.session.commit()
                            inserted.append(qid)
                    except Exception as e:
                        errors.append({'file': name, 'error': str(e)})
                        log.error(f'Error processing {name} from ZIP: {str(e)}')
        
        else:
            return jsonify({'error': f'Unsupported file format: {ext}'}), 400
        
        return jsonify({
            'success': True,
            'inserted': len(inserted),
            'question_ids': inserted,
            'errors': errors
        })
    
    except Exception as e:
        log.error(f'Error in upload_multi_format: {str(e)}')
        return jsonify({'error': str(e)}), 500

