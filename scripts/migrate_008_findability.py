import importlib.util
from sqlalchemy import text
spec = importlib.util.spec_from_file_location("app_module", "/app/backend/app.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
app, db = m.app, m.db

with app.app_context():
    db.session.execute(text("""
    ALTER TABLE questions
      ADD COLUMN IF NOT EXISTS tags TEXT,
      ADD COLUMN IF NOT EXISTS difficulty TEXT,
      ADD COLUMN IF NOT EXISTS times_used INTEGER DEFAULT 0,
      ADD COLUMN IF NOT EXISTS last_used TIMESTAMP;
    """))
    # GIN full-text index (title+content)
    db.session.execute(text("""
    CREATE EXTENSION IF NOT EXISTS pg_trgm;
    CREATE EXTENSION IF NOT EXISTS unaccent;
    """))
    db.session.execute(text("""
    DO $$
    BEGIN
      IF NOT EXISTS (
        SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_fts'
      ) THEN
        EXECUTE 'CREATE INDEX idx_questions_fts ON questions USING GIN ((to_tsvector(''english'', coalesce(title,'''')||'' ''||coalesce(content, ''''))));';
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
    """))
    db.session.commit()
    print("Migration 008 (findability) complete.")
