"""Idempotent migration to add analytics and versioning tables.

Run this with the app context (python scripts/migrate_add_analytics.py) inside the project.
It tries to be portable between SQLite and Postgres.
"""
import os
import sys
from sqlalchemy import text

 # import app module (it exposes app and db)
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from app import app, db
except Exception:
    # if direct import fails, load the app.py by path
    import importlib.util, pathlib
    p = pathlib.Path(__file__).resolve().parent.parent / 'app.py'
    spec = importlib.util.spec_from_file_location('app_module', str(p))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    app = getattr(mod, 'app')
    db = getattr(mod, 'db')


def run():
    with app.app_context():
        # add columns to questions if missing
        try:
            db.session.execute(text("ALTER TABLE questions ADD COLUMN latex TEXT"))
        except Exception:
            pass

        try:
            db.session.execute(text("ALTER TABLE questions ADD COLUMN dataset TEXT"))
        except Exception:
            pass

        try:
            db.session.execute(text("ALTER TABLE questions ADD COLUMN difficulty_score REAL"))
        except Exception:
            pass

        try:
            db.session.execute(text("ALTER TABLE questions ADD COLUMN times_used INTEGER DEFAULT 0"))
        except Exception:
            pass

        try:
            db.session.execute(text("ALTER TABLE questions ADD COLUMN last_used_at TIMESTAMP"))
        except Exception:
            pass

        # create versions table
        db.session.execute(text('''
        CREATE TABLE IF NOT EXISTS question_versions (
            id TEXT PRIMARY KEY,
            question_id TEXT,
            diff_json TEXT,
            editor TEXT,
            message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        '''))

        # create cohort results
        db.session.execute(text('''
        CREATE TABLE IF NOT EXISTS cohort_results (
            id TEXT PRIMARY KEY,
            question_id TEXT,
            cohort TEXT,
            attempts INTEGER,
            correct INTEGER,
            avg_time REAL,
            last_seen_at TIMESTAMP
        );
        '''))

        # create similar pairs
        db.session.execute(text('''
        CREATE TABLE IF NOT EXISTS similar_pairs (
            id TEXT PRIMARY KEY,
            question_a TEXT,
            question_b TEXT,
            score REAL
        );
        '''))

        db.session.commit()
        print('Migration complete')


if __name__ == '__main__':
    run()
