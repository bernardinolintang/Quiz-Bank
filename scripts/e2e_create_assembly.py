import requests
import sqlite3
import time
import os

BASE = 'http://127.0.0.1:8000'
TEST_ZIP = os.path.join(os.path.dirname(__file__), '..', 'test.zip')


def login():
    r = requests.post(BASE + '/auth/login', json={'email': 'test@example.com', 'password': 'test123'}, timeout=10)
    r.raise_for_status()
    return r.json()['token']


def upload_zip(token):
    headers = {'Authorization': f'Bearer {token}'}
    with open(TEST_ZIP, 'rb') as f:
        files = {'file': ('test.zip', f, 'application/zip')}
        r = requests.post(BASE + '/questions/ingest_zip', headers=headers, files=files, timeout=120)
        r.raise_for_status()
        return r.json()


def find_new_questions():
    r = requests.get(BASE + '/questions', params={'q': 'test'}, timeout=10)
    r.raise_for_status()
    return r.json().get('items', [])


def get_children(file_path):
    r = requests.get(BASE + '/questions/children', params={'file_path': file_path}, timeout=10)
    r.raise_for_status()
    return r.json()


def create_assembly(token, qids):
    headers = {'Authorization': f'Bearer {token}'}
    body = {'title': 'E2E Assembly', 'course': 'TEST101', 'question_ids': qids}
    r = requests.post(BASE + '/assemblies', json=body, headers=headers, timeout=20)
    r.raise_for_status()
    return r.json()


def dump_db():
    dbpath = os.path.join(os.path.dirname(__file__), '..', 'instance', 'dev.db')
    if not os.path.exists(dbpath):
        print('No sqlite db found at', dbpath); return
    conn = sqlite3.connect(dbpath)
    cur = conn.cursor()
    print('\nAssemblies:')
    for row in cur.execute('SELECT id, title, course, created_at FROM assemblies ORDER BY created_at DESC LIMIT 10'):
        print(row)
    print('\nAssembly items:')
    for row in cur.execute('SELECT id, assembly_id, question_id FROM assembly_questions ORDER BY id DESC LIMIT 40'):
        print(row)
    conn.close()


if __name__ == '__main__':
    print('Logging in...')
    tok = login()
    print('Token len', len(tok))
    print('Uploading zip...')
    up = upload_zip(tok)
    print('Upload response', up)
    # allow backend to finish processing a bit
    time.sleep(1)
    items = find_new_questions()
    print('Recent questions found:', len(items))
    # find a recent tex/pdf that has children
    candidates = [it for it in items if it.get('ext') in ('.tex', '.pdf')]
    if not candidates and items:
        candidates = items[:1]
    if not candidates:
        print('No candidates found'); dump_db(); exit(1)
    # prefer a candidate that has an actual file_path (uploaded file), otherwise fallback
    candidate_with_fp = next((c for c in candidates if c.get('file_path')), None)
    if candidate_with_fp:
        fp = candidate_with_fp.get('file_path')
        print('Using file_path', fp)
        try:
            children = get_children(fp)
            print('Children count', len(children))
            qids = [c['id'] for c in (children or [])][:5]
        except Exception as e:
            print('Failed to fetch children for file_path, falling back to top items:', e)
            qids = [it['id'] for it in items[:5]]
    else:
        print('No candidate with file_path; using top items')
        qids = [it['id'] for it in items[:5]]
    print('Creating assembly with', len(qids), 'items')
    asm = create_assembly(tok, qids)
    print('Assembly created', asm)
    dump_db()
