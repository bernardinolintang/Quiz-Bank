#!/usr/bin/env python3
import requests
import sqlite3
import pathlib
import json
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / 'instance' / 'dev.db'
ZIP = ROOT / 'test.zip'
BASE = 'http://127.0.0.1:8000'

print('ROOT =', ROOT)
print('Checking DB exists:', DB.exists())
print('Checking zip exists:', ZIP.exists())

# login
try:
    r = requests.post(BASE + '/auth/login', json={'email':'test@example.com','password':'test123'}, timeout=10)
except Exception as e:
    print('Login request failed:', e)
    sys.exit(2)
print('login status', r.status_code)
print(r.text)
if r.status_code != 200:
    print('Login failed, aborting upload')
    sys.exit(1)

tok = r.json().get('token')
if not tok:
    print('No token returned')
    sys.exit(1)

headers = {'Authorization': f'Bearer {tok}'}

# upload zip if exists
if ZIP.exists():
    try:
        with open(ZIP, 'rb') as fh:
            files = {'file': ('test.zip', fh, 'application/zip')}
            print('Uploading', ZIP)
            ru = requests.post(BASE + '/questions/ingest_zip', headers=headers, files=files, timeout=60)
            print('upload status', ru.status_code)
            try:
                print('upload response:', ru.json())
            except Exception:
                print('upload response text:', ru.text)
    except Exception as e:
        print('Upload failed:', e)
else:
    print('test.zip not found; skipping upload')

# dump DB rows
if DB.exists():
    conn = sqlite3.connect(str(DB))
    cur = conn.cursor()
    q = "SELECT id, title, ext, file_path, substr(content,1,800) FROM questions ORDER BY ROWID DESC LIMIT 40"
    rows = list(cur.execute(q))
    print('\n=== Latest questions (max 40) ===')
    for r in rows:
        try:
            print(json.dumps({'id': r[0], 'title': r[1], 'ext': r[2], 'file_path': r[3], 'preview': r[4]}, ensure_ascii=False))
        except Exception:
            print({'id': r[0], 'title': r[1], 'ext': r[2], 'file_path': r[3], 'preview_len': len(r[4]) if r[4] else 0})
    conn.close()
else:
    print('DB not found')

print('\nDone.')
