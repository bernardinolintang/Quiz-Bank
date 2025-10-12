from pathlib import Path
import os, sys, json
import sqlite3
try:
    from sentence_transformers import SentenceTransformer
except Exception:
    print("Install sentence-transformers: pip install sentence-transformers")
    raise

MODEL = "all-MiniLM-L6-v2"
model = SentenceTransformer(MODEL)

DB = Path(__file__).resolve().parents[1] / "instance" / "dev.db"
conn = sqlite3.connect(str(DB))
cur = conn.cursor()

cur.execute("SELECT id, coalesce(content, title) FROM questions")
rows = cur.fetchall()
texts = [r[1] or "" for r in rows]
ids = [r[0] for r in rows]

batch = 64
for i in range(0, len(texts), batch):
    batch_texts = texts[i:i+batch]
    vecs = model.encode(batch_texts, show_progress_bar=True)
    for j, v in enumerate(vecs):
        qid = ids[i+j]
        v_json = json.dumps(v.tolist())
        cur.execute("""
          INSERT INTO question_embeddings (question_id, model, vector, computed_at)
          VALUES (?,?,?, CURRENT_TIMESTAMP)
          ON CONFLICT(question_id) DO UPDATE SET model=excluded.model, vector=excluded.vector, computed_at=excluded.computed_at
        """, (qid, MODEL, v_json))
    conn.commit()

print("done, built embeddings for", len(ids))
conn.close()