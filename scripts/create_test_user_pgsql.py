# create_test_user_postgres.py

import sys
import uuid
import os
# Change this import
import psycopg2
import bcrypt
from psycopg2 import sql

def main():
    email = sys.argv[1] if len(sys.argv) > 1 else "test@example.com"
    password = sys.argv[2] if len(sys.argv) > 2 else "test123"

    # --- Use Docker Compose Environment Variables ---
    # The container needs to connect to the 'db' service name
    DB_HOST = os.getenv("DB_HOST", "db") 
    DB_NAME = os.getenv("DB_NAME", "postgres") # Matches your DATABASE_URL
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASS = os.getenv("DB_PASS", "postgres")

    try:
        # Establish PostgreSQL connection
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASS
        )
        cur = conn.cursor()
    except Exception as e:
        print(f"Error connecting to PostgreSQL: {e}")
        return 1

    # ... [Rest of the SQL logic would need to be updated] ...
    
    # Example of updated SQL logic (removing the CREATE TABLE part, 
    # as bootstrap() should handle that)

    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    # Use parameterized query (psycopg2 style)
    cur.execute(sql.SQL("SELECT id FROM users WHERE email = %s"), (email,))
    row = cur.fetchone()
    
    if row:
        uid = row[0]
        cur.execute(sql.SQL("UPDATE users SET password_hash = %s, role = %s WHERE id = %s"), 
                    (pw_hash, "admin", uid))
        print(f"updated {email}")
    else:
        uid = str(uuid.uuid4())
        # Note: You need to confirm your users table column names match this INSERT
        cur.execute(sql.SQL(
            "INSERT INTO users (id, email, username, role, password_hash, first_name, last_name) VALUES (%s, %s, %s, %s, %s, %s, %s)"
        ), (uid, email, email.split("@")[0], "admin", pw_hash, "Test", "User")) 
        print(f"created {email}")

    conn.commit()
    conn.close()
    return 0
# ... [if __name__ == "__main__" block] ...
