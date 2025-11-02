import importlib.util
from sqlalchemy import text
spec = importlib.util.spec_from_file_location("app_module","/app/backend/app.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
app, db = m.app, m.db

with app.app_context():
    db.session.execute(text("""
    CREATE TABLE IF NOT EXISTS question_solutions (
      id TEXT PRIMARY KEY,
      question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
      content TEXT,
      file_path TEXT,
      ext TEXT,
      uploaded_by TEXT,
      uploaded_at TIMESTAMP DEFAULT NOW()
    );
    """))
    db.session.commit()
    print("Migration 012 (solutions) complete.")
