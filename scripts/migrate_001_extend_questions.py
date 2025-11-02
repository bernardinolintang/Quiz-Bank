import importlib.util
from sqlalchemy import text

# --- Load app.py so we can reuse db + app context ---
spec = importlib.util.spec_from_file_location("app_module", "/app/backend/app.py")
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

with app.app_context():
    for stmt in [s for s in SQL.split(";") if s.strip()]:
        db.session.execute(text(stmt))
    db.session.commit()

print("✅ Migration 001 complete — questions table extended")
