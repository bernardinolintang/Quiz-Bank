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
        # SQLite: add columns individually if missing
        existing = [
            r[1]
            for r in db.session.execute(
                text("PRAGMA table_info(questions);")
            ).fetchall()
        ]
        to_add = {
            "tags": "TEXT",
            "difficulty": "TEXT",
            "times_used": "INTEGER DEFAULT 0",
            "last_used": "TIMESTAMP",
        }
        for col, coldef in to_add.items():
            if col not in existing:
                db.session.execute(
                    text(f"ALTER TABLE questions ADD COLUMN {col} {coldef};")
                )
        db.session.commit()
        # Skip Postgres-only extensions/indexes
        print(
            "SQLite: Migration 008 applied (added missing columns, skipped Postgres extensions)."
        )
    else:
        db.session.execute(
            text(
                """
        ALTER TABLE questions
          ADD COLUMN IF NOT EXISTS tags TEXT,
          ADD COLUMN IF NOT EXISTS difficulty TEXT,
          ADD COLUMN IF NOT EXISTS times_used INTEGER DEFAULT 0,
          ADD COLUMN IF NOT EXISTS last_used TIMESTAMP;
        """
            )
        )
        # GIN full-text index (title+content)
        db.session.execute(
            text(
                """
        CREATE EXTENSION IF NOT EXISTS pg_trgm;
        CREATE EXTENSION IF NOT EXISTS unaccent;
        """
            )
        )
        db.session.execute(
            text(
                """
        DO $$
        BEGIN
          IF NOT EXISTS (
            SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_fts'
          ) THEN
            EXECUTE 'CREATE INDEX idx_questions_fts ON questions USING GIN (' ||
            '(to_tsvector(''english'', coalesce(title,'''')||'' ''||coalesce(content, '''')))' || ');';
          END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_course') THEN
            EXECUTE 'CREATE INDEX idx_questions_course ON questions(course)';
          END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_qtype') THEN
            EXECUTE 'CREATE INDEX idx_questions_qtype ON questions(q_type)';
          END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_ext') THEN
            EXECUTE 'CREATE INDEX idx_questions_ext ON questions(ext)';
          END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_tags_trgm') THEN
            EXECUTE 'CREATE INDEX idx_questions_tags_trgm ON questions USING GIN (LOWER(tags) gin_trgm_ops)';
          END IF;
        END$$;
        """
            )
        )
        db.session.commit()
        print("Migration 008 (findability) complete.")
