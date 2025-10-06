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

with app.app_context():
    if is_sqlite:
        # Create a SQLite-friendly performance table
        db.session.execute(
            text(
                """
        CREATE TABLE IF NOT EXISTS performance (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          question_id TEXT,
          cohort TEXT,
          avg_score REAL,
          num_attempts INTEGER,
          date DATE
        );
        """
            )
        )
        db.session.commit()
        print("SQLite: Migration 006 created performance table (SQLite compatible).")
    else:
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
        db.session.execute(text(SQL))
        db.session.commit()
        print("Migration 006 complete.")
