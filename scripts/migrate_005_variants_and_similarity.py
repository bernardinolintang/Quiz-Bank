import importlib.util
from sqlalchemy import text

spec = importlib.util.spec_from_file_location("app_module", "/app/backend/app.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
app, db = m.app, m.db

SQL = """
CREATE TABLE IF NOT EXISTS question_variants (
  id TEXT PRIMARY KEY,
  parent_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
  title TEXT,
  content TEXT,
  created_by TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS question_similarities (
  id SERIAL PRIMARY KEY,
  a_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
  b_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
  score DOUBLE PRECISION,
  created_at TIMESTAMPTZ DEFAULT now()
);
"""
with app.app_context():
    for s in [x for x in SQL.split(";") if x.strip()]:
        db.session.execute(text(s))
    db.session.commit()
print("Migration 005 complete.")
