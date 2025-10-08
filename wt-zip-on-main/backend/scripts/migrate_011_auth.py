import importlib.util
import os
from pathlib import Path

from sqlalchemy import text

container_app = "/app/app.py"
local_app = str(Path(__file__).resolve().parents[1] / "app.py")
app_path = container_app if os.path.exists(container_app) else local_app
spec = importlib.util.spec_from_file_location("app_module", app_path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
app, db = m.app, m.db

with app.app_context():
    db.session.execute(
        text(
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
    )
    db.session.commit()
    print("Migration 011 (auth) complete.")
