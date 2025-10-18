"""
Migration 013: Create cart and assemblies tables
"""

import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy import create_engine, text
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_migration():
    """Create cart and assemblies tables"""
    
    # Database connection
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/quizbank")
    engine = create_engine(db_url)
    
    with engine.begin() as conn:
        logger.info("Creating cart table...")
        
        # Cart table
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS cart (
                id VARCHAR(36) PRIMARY KEY,
                user_id VARCHAR(36) NOT NULL,
                question_id VARCHAR(36) NOT NULL,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
                UNIQUE (user_id, question_id)
            )
        """))
        
        logger.info("Creating cart index...")
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_cart_user ON cart(user_id)
        """))
        
        logger.info("Creating assemblies table...")
        
        # Assemblies table
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS assemblies (
                id VARCHAR(36) PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                created_by VARCHAR(36) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE
            )
        """))
        
        logger.info("Creating assembly_questions table...")
        
        # Assembly questions (junction table)
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS assembly_questions (
                id VARCHAR(36) PRIMARY KEY,
                assembly_id VARCHAR(36) NOT NULL,
                question_id VARCHAR(36) NOT NULL,
                position INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (assembly_id) REFERENCES assemblies(id) ON DELETE CASCADE,
                FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
                UNIQUE (assembly_id, question_id)
            )
        """))
        
        logger.info("Creating assembly_questions index...")
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_assembly_questions ON assembly_questions(assembly_id)
        """))
        
        logger.info("✅ Migration 013 completed successfully!")
        
        # Check tables
        result = conn.execute(text("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_name IN ('cart', 'assemblies', 'assembly_questions')
            ORDER BY table_name
        """))
        
        tables = [row[0] for row in result]
        logger.info(f"Created tables: {', '.join(tables)}")

if __name__ == "__main__":
    try:
        run_migration()
    except Exception as e:
        logger.error(f"❌ Migration failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
