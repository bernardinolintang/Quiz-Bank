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
        CREATE TABLE IF NOT EXISTS question_revisions (
          id TEXT PRIMARY KEY,
          question_id TEXT,
          editor TEXT,
          edited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          title TEXT, course TEXT, q_type TEXT, content TEXT, tags TEXT
        );
        """
            )
        )
        db.session.execute(
            text(
                """
        CREATE TABLE IF NOT EXISTS usage_log (
          id TEXT PRIMARY KEY,
          question_id TEXT,
          assembly_id TEXT,
          used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          used_by TEXT
        );
        """
            )
        )
    else:
        db.session.execute(
            text(
                """
        CREATE TABLE IF NOT EXISTS question_revisions (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          editor TEXT,
          edited_at TIMESTAMP DEFAULT NOW(),
          title TEXT, course TEXT, q_type TEXT, content TEXT, tags TEXT
        );
        """
            )
        )
        db.session.execute(
            text(
                """
        CREATE TABLE IF NOT EXISTS usage_log (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          assembly_id TEXT REFERENCES assemblies(id) ON DELETE CASCADE,
          used_at TIMESTAMP DEFAULT NOW(),
          used_by TEXT
        );
        """
            )
        )
    db.session.commit()
    print("Migration 010 (history) complete.")
