import importlib.util
from sqlalchemy import text
spec = importlib.util.spec_from_file_location("app_module","/app/backend/app.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
app, db = m.app, m.db

with app.app_context():
    db.session.execute(text("""
    CREATE INDEX IF NOT EXISTS idx_perf_qid ON performance(question_id);
    """))
    db.session.commit()
    print("Migration 009 (performance index) complete.")
