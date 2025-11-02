"""
Migration 014: Add user_courses table for tracking courses taught by instructors
"""
import importlib.util
from sqlalchemy import text

spec = importlib.util.spec_from_file_location("app_module", "/app/backend/app.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
app, db = m.app, m.db

with app.app_context():
    db.session.execute(text("""
    CREATE TABLE IF NOT EXISTS user_courses (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        course_code TEXT NOT NULL,
        semester TEXT NOT NULL,
        status TEXT CHECK (status IN ('Completed', 'In Progress', 'To Be Taught')) DEFAULT 'To Be Taught',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """))
    
    db.session.execute(text("""
    CREATE INDEX IF NOT EXISTS idx_user_courses_user_id ON user_courses(user_id);
    """))
    
    db.session.commit()
    print("Migration 014 (user_courses) complete.")
