from flask import Blueprint, request, jsonify, current_app, g
from sqlalchemy import text
import uuid, os
from zipfile import ZipFile
import threading

# try importing auth helpers from app; fall back to no-op decorators if unavailable
try:
    from backend.app import maybe_skip_auth, require_role
except Exception:
    def maybe_skip_auth(x):
        return x
    def require_role(*roles):
        def deco(fn):
            return fn
        return deco

bp = Blueprint('contributions', __name__, url_prefix='/contributions')


@bp.route('/upload', methods=['POST'])
@require_role('instructor', 'admin')
def upload_contribution():
    # Accept multipart form with file or JSON payload
    f = request.files.get('file')
    uploader = request.form.get('uploader') or (getattr(g, 'user', {}) or {}).get('sub')
    if not f and not request.data:
        return jsonify({'error': 'missing file or payload'}), 400

    cid = str(uuid.uuid4())
    filename = f.filename if f else None
    payload_text = None

    tmpdir = current_app.config.get('TEMP_UPLOAD_DIR', '/tmp')
    os.makedirs(tmpdir, exist_ok=True)

    if f:
        dest = os.path.join(tmpdir, f'{cid}_{filename}')
        f.save(dest)
        # store file path in payload so we can reprocess on approval
        payload_text = dest
    else:
        try:
            payload_text = request.get_data(as_text=True)
        except Exception:
            payload_text = ''

    try:
        current_app.db.session.execute(text('INSERT INTO contributions (id, uploader, filename, payload, status) VALUES (:id, :uploader, :filename, :payload, :status)'), {
            'id': cid, 'uploader': uploader, 'filename': filename, 'payload': payload_text, 'status': 'pending'
        })
        current_app.db.session.commit()
        return jsonify({'id': cid, 'status': 'pending'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('', methods=['GET'])
def list_contributions():
    status = request.args.get('status')
    params = {}
    sql = 'SELECT id, uploader, filename, status, review_note, created_at, reviewed_at FROM contributions'
    if status:
        sql += ' WHERE status = :status'
        params['status'] = status
    try:
        rows = current_app.db.session.execute(text(sql), params).mappings().all()
        return jsonify({'items': [dict(r) for r in rows]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/<cid>', methods=['GET'])
def get_contribution(cid):
    try:
        row = current_app.db.session.execute(text('SELECT * FROM contributions WHERE id = :id'), {'id': cid}).mappings().first()
        if not row:
            return jsonify({'error': 'not found'}), 404
        return jsonify(dict(row))
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/<cid>/review', methods=['POST'])
@require_role('instructor', 'admin')
def review_contribution(cid):
    # Expected JSON: { action: 'approve'|'reject', review_note: '...' }
    body = request.get_json(silent=True) or {}
    action = (body.get('action') or '').lower()
    note = body.get('review_note')

    if action not in ('approve', 'reject'):
        return jsonify({'error': 'invalid action'}), 400

    try:
        row = current_app.db.session.execute(text('SELECT * FROM contributions WHERE id = :id'), {'id': cid}).mappings().first()
        if not row:
            return jsonify({'error': 'not found'}), 404

        if action == 'reject':
            current_app.db.session.execute(text('UPDATE contributions SET status = :s, review_note = :note, reviewed_at = CURRENT_TIMESTAMP WHERE id = :id'), {'s': 'rejected', 'note': note, 'id': cid})
            current_app.db.session.commit()
            return jsonify({'status': 'rejected'})

        # approve: perform creation inside a transaction; only mark approved if at least one question created
        payload = row['payload']
        created_qids = []

        try:
            # reuse extraction helpers when available
            try:
                from scripts.ingest_files import parse_metadata_from_zip, extract_text_any, upsert_question
            except Exception:
                parse_metadata_from_zip = None
                extract_text_any = None
                upsert_question = None

            meta = {}
            if payload and os.path.isfile(payload) and payload.lower().endswith('.zip'):
                with ZipFile(payload, 'r') as z:
                    if parse_metadata_from_zip:
                        try:
                            meta = parse_metadata_from_zip(z) or {}
                        except Exception:
                            meta = {}

                    for name in z.namelist():
                        if name.endswith('/'):
                            continue
                        data = z.read(name)
                        tf = os.path.join(current_app.config.get('TEMP_UPLOAD_DIR','/tmp'), f"{uuid.uuid4()}_{os.path.basename(name)}")
                        with open(tf, 'wb') as out:
                            out.write(data)

                        content = None
                        if extract_text_any:
                            try:
                                content, _ = extract_text_any(tf)
                            except Exception:
                                content = None

                        qid = str(uuid.uuid4())
                        created_qids.append(qid)

                        # try to use upsert helper; otherwise insert into questions table directly
                        if upsert_question:
                            try:
                                upsert_question({
                                    'id': qid,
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
                                    'created_by': row['uploader'],
                                })
                            except Exception:
                                # if helper fails, fall back to direct insert below
                                upsert_question = None

                        if not upsert_question:
                            # direct SQL insert into questions
                            current_app.db.session.execute(text('INSERT INTO questions (id, title, course, q_type, content, file_path, ext, tags, difficulty, times_used, last_used) VALUES (:id, :title, :course, :q_type, :content, :file_path, :ext, :tags, :difficulty, :times_used, :last_used)'), {
                                'id': qid,
                                'title': os.path.splitext(os.path.basename(name))[0],
                                'course': meta.get(os.path.basename(name), {}).get('course'),
                                'q_type': None,
                                'content': content,
                                'file_path': tf,
                                'ext': os.path.splitext(name)[1].lower(),
                                'tags': None,
                                'difficulty': meta.get(os.path.basename(name), {}).get('difficulty'),
                                'times_used': 0,
                                'last_used': None
                            })

            else:
                # For non-zip payloads we do not yet support automatic conversion; treat as failure
                raise Exception('unsupported payload for approval')

            # all creation succeeded; ensure at least one question was created
            if not created_qids:
                raise Exception('no questions created during approval')

            # commit all inserts
            try:
                current_app.db.session.commit()
            except Exception:
                try:
                    current_app.db.session.rollback()
                except Exception:
                    pass
                raise

            # update contribution status after commit
            current_app.db.session.execute(text('UPDATE contributions SET status = :s, review_note = :note, reviewed_at = CURRENT_TIMESTAMP WHERE id = :id'), {'s': 'approved', 'note': note, 'id': cid})
            try:
                current_app.db.session.commit()
            except Exception:
                try:
                    current_app.db.session.rollback()
                except Exception:
                    pass
                raise
        except Exception as e:
            # transaction will be rolled back; report error
            return jsonify({'error': str(e)}), 500

        # enqueue similarity for any created qids (best-effort)
        if created_qids:
            try:
                from backend.compute_similarity import enqueue_compute_for_single_question

                for qid in created_qids:
                    try:
                        enqueue_compute_for_single_question(qid)
                    except Exception:
                        pass
            except Exception:
                pass

        return jsonify({'status': 'approved', 'created_question_ids': created_qids})

    except Exception as e:
        return jsonify({'error': str(e)}), 500
