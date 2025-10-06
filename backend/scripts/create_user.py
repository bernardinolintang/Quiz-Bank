import sqlite3
import sys
import uuid
from pathlib import Path

import bcrypt


def main():
    if len(sys.argv) < 3:
        print("Usage: create_user.py <email> <password>")
        return 2

    email = sys.argv[1].strip().lower()
    password = sys.argv[2]

    db_path = Path(__file__).resolve().parents[1] / "instance" / "dev.db"
    if not db_path.exists():
        print(f"DB not found at {db_path}. Create the database first or run migrations.")
        return 1

    conn = sqlite3.connect(db_path.as_posix())
    cur = conn.cursor()

    # Ensure users table exists (safe to run)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY,
          email TEXT UNIQUE,
          name TEXT,
          role TEXT CHECK (role IN ('instructor','student','admin')) DEFAULT 'instructor',
          password_hash TEXT
        );
        """
    )

    # bcrypt (the package) expects bytes input
    pw_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    # If user exists, update password_hash; else insert
    cur.execute("SELECT id FROM users WHERE email = ?", (email,))
    row = cur.fetchone()
    if row:
        uid = row[0]
        cur.execute("UPDATE users SET password_hash = ?, role = ? WHERE id = ?", (pw_hash, 'admin', uid))
        print(f"updated {email}")
    else:
        uid = str(uuid.uuid4())
        cur.execute(
            "INSERT INTO users (id,email,name,role,password_hash) VALUES (?,?,?,?,?)",
            (uid, email, email.split('@')[0], 'admin', pw_hash),
        )
        print(f"created {email}")

    conn.commit()
    conn.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
