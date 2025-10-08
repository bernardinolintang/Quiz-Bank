import importlib.util
import os
from pathlib import Path

from sqlalchemy import text

# --- Load app.py so we can reuse db + app context ---
container_app = "/app/app.py"
local_app = str(Path(__file__).resolve().parents[1] / "app.py")
app_path = container_app if os.path.exists(container_app) else local_app
spec = importlib.util.spec_from_file_location("app_module", app_path)
app_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_module)
app = app_module.app
db = app_module.db

SQL = """
ALTER TABLE questions ADD COLUMN IF NOT EXISTS difficulty DOUBLE PRECISION;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS times_used INT DEFAULT 0;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS last_used DATE;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS tags TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS created_by TEXT;
"""
is_sqlite = app.config.get("SQLALCHEMY_DATABASE_URI", "").startswith("sqlite")

with app.app_context():
    if is_sqlite:
        # SQLite doesn't support ADD COLUMN IF NOT EXISTS; check columns and add missing ones
        existing = [
            r[1]
            for r in db.session.execute(
                text("PRAGMA table_info(questions);")
            ).fetchall()
        ]
        to_add = {
            "difficulty": "REAL",
            "times_used": "INTEGER DEFAULT 0",
            "last_used": "DATE",
            "tags": "TEXT",
            "created_by": "TEXT",
        }
        for col, coldef in to_add.items():
            if col not in existing:
                db.session.execute(
                    text(f"ALTER TABLE questions ADD COLUMN {col} {coldef};")
                )
        db.session.commit()
        print("SQLite: Migration 001 applied (added missing columns if any).")
    else:
        for stmt in [s for s in SQL.split(";") if s.strip()]:
            db.session.execute(text(stmt))
        db.session.commit()
        print("✅ Migration 001 complete — questions table extended")
