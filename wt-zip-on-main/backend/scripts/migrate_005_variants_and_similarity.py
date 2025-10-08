import importlib.util
import os
from pathlib import Path

from sqlalchemy import text

container_app = "/app/app.py"
local_app = str(Path(__file__).resolve().parents[1] / "app.py")
app_path = container_app if os.path.exists(container_app) else local_app
spec = importlib.util.spec_from_file_location("app_module", app_path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
app, db = m.app, m.db

is_sqlite = False
try:
    is_sqlite = app.config.get("SQLALCHEMY_DATABASE_URI", "").startswith("sqlite")
except Exception:
    pass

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
    if is_sqlite:
        # Skip Postgres-only constructs when running with SQLite for local dev
        print(
            "SQLite detected — skipping Postgres-specific migration 005 (variants/similarity)."
        )
    else:
        for s in [x for x in SQL.split(";") if x.strip()]:
            db.session.execute(text(s))
        db.session.commit()
        print("Migration 005 complete.")
