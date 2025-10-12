import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / "instance" / "dev.db"
sql = """
CREATE TABLE IF NOT EXISTS question_embeddings (
  question_id TEXT PRIMARY KEY REFERENCES questions(id) ON DELETE CASCADE,
  model TEXT,
  vector TEXT,
  computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""
conn = sqlite3.connect(str(DB))
cur = conn.cursor()
cur.executescript(sql)
conn.commit()
conn.close()
print("question_embeddings table ensured in", DB)