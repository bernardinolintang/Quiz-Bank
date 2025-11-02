# backend/scripts/migrate_007_assemblies.py
import importlib.util
from sqlalchemy import text

# Load app + db
spec = importlib.util.spec_from_file_location("app_module", "/app/backend/app.py")
app_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_module)
app = app_module.app
db  = app_module.db

with app.app_context():
    # Assemblies table
    db.session.execute(text("""
    CREATE TABLE IF NOT EXISTS assemblies (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        owner TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT NOW()
    );
    """))

    # Items in assemblies
    db.session.execute(text("""
    CREATE TABLE IF NOT EXISTS assembly_items (
        id TEXT PRIMARY KEY,
        assembly_id TEXT REFERENCES assemblies(id) ON DELETE CASCADE,
        question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
        order_index INTEGER,
        points INTEGER
    );
    """))

    db.session.commit()
    print("Migration 007 (Assemblies) complete.")
