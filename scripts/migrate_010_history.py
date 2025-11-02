import importlib.util
from sqlalchemy import text
spec = importlib.util.spec_from_file_location("app_module","/app/backend/app.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
app, db = m.app, m.db

with app.app_context():
    db.session.execute(text("""
    CREATE TABLE IF NOT EXISTS question_revisions (
      id TEXT PRIMARY KEY,
      question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
      editor TEXT,
      edited_at TIMESTAMP DEFAULT NOW(),
      title TEXT, course TEXT, q_type TEXT, content TEXT, tags TEXT
    );
    """))
    db.session.execute(text("""
    CREATE TABLE IF NOT EXISTS usage_log (
      id TEXT PRIMARY KEY,
      question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
      assembly_id TEXT REFERENCES assemblies(id) ON DELETE CASCADE,
      used_at TIMESTAMP DEFAULT NOW(),
      used_by TEXT
    );
    """))
    db.session.commit()
    print("Migration 010 (history) complete.")
