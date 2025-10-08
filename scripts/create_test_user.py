#!/usr/bin/env python3
"""Create a simple test admin user for local development.

Usage:
    python scripts/create_test_user.py [--email EMAIL] [--password PASS]

Defaults: test@example.com / test123
"""
import sqlite3
import sys
import uuid
from pathlib import Path

import bcrypt


def main():
    email = sys.argv[1] if len(sys.argv) > 1 else "test@example.com"
    password = sys.argv[2] if len(sys.argv) > 2 else "test123"

    db_path = Path(__file__).resolve().parents[1] / "instance" / "dev.db"
    if not db_path.exists():
        print(f"DB not found at {db_path}. Create the database first or run migrations.")
        return 1

    conn = sqlite3.connect(db_path.as_posix())
    cur = conn.cursor()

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

    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    cur.execute("SELECT id FROM users WHERE email = ?", (email,))
    row = cur.fetchone()
    if row:
        uid = row[0]
        cur.execute("UPDATE users SET password_hash = ?, role = ? WHERE id = ?", (pw_hash, "admin", uid))
        print(f"updated {email}")
    else:
        uid = str(uuid.uuid4())
        cur.execute(
            "INSERT INTO users (id,email,name,role,password_hash) VALUES (?,?,?,?,?)",
            (uid, email, email.split("@")[0], "admin", pw_hash),
        )
        print(f"created {email}")

    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
