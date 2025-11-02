import importlib.util
from sqlalchemy import text
spec = importlib.util.spec_from_file_location("app_module", "/app/backend/app.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
app, db = m.app, m.db

SQL = """
CREATE TABLE IF NOT EXISTS performance (
  id SERIAL PRIMARY KEY,
  question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
  cohort TEXT,
  avg_score DOUBLE PRECISION,
  num_attempts INT,
  date DATE
);
"""
with app.app_context():
    db.session.execute(text(SQL))
    db.session.commit()
print("Migration 006 complete.")
