# app.py
import os, uuid, datetime as dt
from functools import wraps
from typing import Optional, Dict, Any, List
from flask import Flask, jsonify, request, make_response, g
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from rapidfuzz import fuzz
import jwt
from passlib.hash import bcrypt
from lxml import etree
import json
from sqlalchemy import Table, Column, String, Float, ForeignKey, Integer
from sqlalchemy.dialects.sqlite import JSON as SQLITE_JSON
import math
try:
    import numpy as np
except Exception:
    np = None

try:
    from sentence_transformers import SentenceTransformer
except Exception:
    SentenceTransformer = None
import json as _json
import importlib.util
import pathlib
import sys
import traceback

# ingest helper is imported lazily inside handlers to avoid circular imports
# from scripts.ingest_files import parse_metadata_from_zip

# --------------------------------------------------------------------
# App & DB setup
# --------------------------------------------------------------------
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@db:5432/postgres"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET"] = os.getenv("JWT_SECRET", "devsecret-change-me")
db = SQLAlchemy(app)

# --------------------------------------------------------------------
# Auth helpers
# --------------------------------------------------------------------
def _get_auth_header():
    ah = request.headers.get("Authorization") or ""
    if ah.lower().startswith("bearer "):
        return ah.split(" ", 1)[1].strip()
    return None

def current_user() -> Optional[Dict[str, Any]]:
    tok = _get_auth_header()
    if not tok:
        return None
    try:
        return jwt.decode(tok, app.config["JWT_SECRET"], algorithms=["HS256"])
    except Exception:
        return None

def require_role(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                return jsonify({"error": "unauthorised"}), 401
            if roles and user.get("role") not in roles:
                return jsonify({"error": "forbidden", "need_role": roles}), 403
            g.user = user
            return fn(*args, **kwargs)
        return wrapper
    return deco

# --------------------------------------------------------------------
# Bootstrap schema & indexes (idempotent)
# --------------------------------------------------------------------
def bootstrap():
    with app.app_context():
        # ensure questions table (example - keep your existing definition)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS questions (
          id TEXT PRIMARY KEY,
          title TEXT,
          course TEXT,
          q_type TEXT,
          content TEXT,
          file_path TEXT,
          ext TEXT,
          tags TEXT,
          difficulty TEXT,
          times_used INTEGER DEFAULT 0,
          last_used TIMESTAMP
        );
        """))

        # performance table (portable)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS performance (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          cohort TEXT,
          course TEXT,
          avg_score REAL,
          num_attempts INTEGER,
          date DATE
        );
        """))

        # calibrated_difficulty (use CURRENT_TIMESTAMP and REAL/INTEGER types)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS calibrated_difficulty (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          course TEXT,
          cohort TEXT,
          difficulty REAL,
          method TEXT,
          computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """))

        # question_solutions (use CURRENT_TIMESTAMP)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS question_solutions (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          content TEXT,
          file_path TEXT,
          ext TEXT,
          uploaded_by TEXT,
          uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """))

        # question_revisions (use CURRENT_TIMESTAMP)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS question_revisions (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          editor TEXT,
          edited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          title TEXT,
          course TEXT,
          q_type TEXT,
          content TEXT,
          tags TEXT
        );
        """))

        # contributions (use CURRENT_TIMESTAMP)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS contributions (
          id TEXT PRIMARY KEY,
          uploader TEXT,
          filename TEXT,
          payload TEXT,
          status TEXT DEFAULT 'pending',
          review_note TEXT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          reviewed_at TIMESTAMP
        );
        """))

        # usage_log (use CURRENT_TIMESTAMP)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS usage_log (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          assembly_id TEXT REFERENCES assemblies(id) ON DELETE CASCADE,
          used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          used_by TEXT
        );
        """))

        # question_embeddings table (portable)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS question_embeddings (
          question_id TEXT PRIMARY KEY REFERENCES questions(id) ON DELETE CASCADE,
          model TEXT,
          vector TEXT,
          computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """))

        # ensure commits
        db.session.commit()

def _try_load_file(path: pathlib.Path) -> bool:
    if not path.exists():
        return False
    try:
        # read file and make minimal SQL compatibility replacements so bootstrap() in external files
        # can run against SQLite without failing on Postgres-specific tokens like NOW()/SERIAL
        src = path.read_text(encoding="utf-8")
        src = src.replace("NOW()", "CURRENT_TIMESTAMP")
        src = src.replace("SERIAL", "INTEGER")
        src = src.replace("DOUBLE PRECISION", "REAL")
        # load module from modified source (avoid executing original on-disk file)
        spec = importlib.util.spec_from_file_location(f"external_routes_{path.stem}", str(path))
        mod = importlib.util.module_from_spec(spec)
        # expose current app object to the loaded module
        setattr(mod, "app", app)
        sys.modules[spec.name] = mod
        exec(compile(src, str(path), "exec"), mod.__dict__)
        print(f"Loaded routes from {path}")
        return True
    except Exception:
        print(f"Failed loading routes from {path}")
        traceback.print_exc()
        return False

# Try common locations that contain the real route definitions.
_base = pathlib.Path(__file__).resolve().parent
_candidates = [
    _base / "repo-clean" / "app.py",
    _base / "wt-zip-on-main" / "app.py",
    _base / "backend" / "app.py",
    _base / "repo" / "app.py",
]

for candidate in _candidates:
    if _try_load_file(candidate):
        break
