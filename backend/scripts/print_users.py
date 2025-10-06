import sqlite3
import sys
from pathlib import Path

db_path = Path(__file__).resolve().parents[1] / "instance" / "dev.db"
if not db_path.exists():
    print(f"No DB found at {db_path}")
    sys.exit(1)

conn = sqlite3.connect(db_path.as_posix())
conn.row_factory = sqlite3.Row
cur = conn.cursor()
try:
    cur.execute("SELECT id, email, name, role, password_hash FROM users")
except Exception as e:
    print(f"Error querying users table: {e}")
    conn.close()
    sys.exit(1)

rows = cur.fetchall()
if not rows:
    print("No users found in the database.")
else:
    for r in rows:
        print(f"id={r['id']} email={r['email']} name={r['name']} role={r['role']} has_password={bool(r['password_hash'])}")

conn.close()
