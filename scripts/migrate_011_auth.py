import importlib.util
from sqlalchemy import text
spec = importlib.util.spec_from_file_location("app_module","/app/backend/app.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
app, db = m.app, m.db

with app.app_context():
    db.session.execute(text("""
    CREATE TABLE IF NOT EXISTS users (
      id TEXT PRIMARY KEY,
      email TEXT UNIQUE,
      name TEXT,
      role TEXT CHECK (role IN ('instructor','student','admin')) DEFAULT 'instructor',
      password_hash TEXT
    );
    """))
    db.session.commit()
    print("Migration 011 (auth) complete.")
