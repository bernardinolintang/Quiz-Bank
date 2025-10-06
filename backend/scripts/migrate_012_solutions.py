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

is_sqlite = app.config.get("SQLALCHEMY_DATABASE_URI", "").startswith("sqlite")

with app.app_context():
    if is_sqlite:
        db.session.execute(
            text(
                """
        CREATE TABLE IF NOT EXISTS question_solutions (
          id TEXT PRIMARY KEY,
          question_id TEXT,
          content TEXT,
          file_path TEXT,
          ext TEXT,
          uploaded_by TEXT,
          uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
            )
        )
    else:
        db.session.execute(
            text(
                """
        CREATE TABLE IF NOT EXISTS question_solutions (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          content TEXT,
          file_path TEXT,
          ext TEXT,
          uploaded_by TEXT,
          uploaded_at TIMESTAMP DEFAULT NOW()
        );
        """
            )
        )
    db.session.commit()
    print("Migration 012 (solutions) complete.")
