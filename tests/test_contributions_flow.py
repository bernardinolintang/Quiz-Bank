import io, zipfile, json
from backend.app import app, db

def make_zip_bytes(filename='q1.txt', content=b'This is question 1'):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr(filename, content)
    buf.seek(0)
    return buf


def test_upload_and_approve(tmp_path):
    client = app.test_client()
    # ensure bootstrap creates tables
    with app.app_context():
        try:
            from backend.app import bootstrap
            bootstrap()
        except Exception:
            pass

    # upload as instructor (jwt not enforced in test client by default)
    z = make_zip_bytes()
    data = {
        'file': (z, 'exam.zip'),
        'uploader': 'prof@example.com'
    }
    resp = client.post('/contributions/upload', data=data, content_type='multipart/form-data')
    assert resp.status_code == 200
    j = resp.get_json()
    cid = j['id']

    # approve
    resp2 = client.post(f'/contributions/{cid}/review', json={'action': 'approve', 'review_note': 'ok'})
    assert resp2.status_code == 200
    j2 = resp2.get_json()
    assert j2['status'] == 'approved'
    created = j2.get('created_question_ids') or []
    assert len(created) > 0

    # verify question exists
    from sqlalchemy import text
    with app.app_context():
        row = db.session.execute(text("SELECT id FROM questions WHERE id = :id"), {'id': created[0]}).mappings().first()
        assert row is not None
