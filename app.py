# app.py
import os, uuid, datetime as dt
from functools import wraps
from typing import Optional, Dict, Any, List
from flask import Flask, jsonify, request, make_response, g, redirect, send_from_directory, current_app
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
import re
from flask import jsonify
from flask_cors import CORS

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

# enable CORS for Streamlit/dev
CORS(app, resources={r"/*": {"origins": "*"}})

# Optional: allow skipping JWT during Streamlit prototyping
STREAMLIT_MODE = os.getenv("STREAMLIT_MODE", "0") == "1"

def maybe_skip_auth(deco_or_fn):
    """
    Use as a decorator wrapper to skip auth in STREAMLIT_MODE.
    If used like @maybe_skip_auth on a function it returns the function unchanged
    when STREAMLIT_MODE==1; otherwise behaves as identity (no-op wrapper).
    If you pass a decorator (e.g. require_role(...)), apply it conditionally:
      @maybe_skip_auth
      @require_role("admin")
      def protected(...):
          ...
    """
    # if called directly as a decorator on a function
    if callable(deco_or_fn) and not hasattr(deco_or_fn, "__closure__"):
        fn = deco_or_fn
        if STREAMLIT_MODE:
            return fn
        return fn
    # otherwise it's being used to wrap another decorator or function at definition time
    def wrapper(deco):
        if STREAMLIT_MODE:
            # return identity decorator (skip auth)
            def identity(fn):
                return fn
            return identity
        return deco
    return wrapper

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
        src = path.read_text(encoding="utf-8")

        # Only apply PostgreSQL -> SQLite compatibility fixes when using sqlite
        db_url = os.getenv("DATABASE_URL", "") or app.config.get("SQLALCHEMY_DATABASE_URI", "")
        if "sqlite" in db_url.lower():
            src = src.replace("NOW()", "CURRENT_TIMESTAMP")
            src = src.replace("SERIAL", "INTEGER")
            src = src.replace("DOUBLE PRECISION", "REAL")
            src = re.sub(r"DO\s*\$\$.*?\$\$\s*;", "", src, flags=re.IGNORECASE | re.DOTALL)
            src = re.sub(
                r"(CREATE\s+INDEX\s+.*?USING\s+GIN\s*\(.*?\);\s*)",
                lambda m: "-- " + m.group(1).replace("\n", " "),
                src,
                flags=re.IGNORECASE | re.DOTALL,
            )
            src = re.sub(r"EXECUTE\s+'[^']*CREATE\s+INDEX[^']*';", "", src, flags=re.IGNORECASE)

        # Prevent empty text("""...""") from producing an empty SQL string
        # Replace instances where triple quotes contain only whitespace with a harmless SELECT
        src = re.sub(
            r'text\(\s*"""(?:\s|\r|\n)*?"""\s*\)',
            "text('SELECT 1')",
            src,
            flags=re.DOTALL,
        )

        # load module from modified source (avoid executing original on-disk file)
        spec = importlib.util.spec_from_file_location(f"external_routes_{path.stem}", str(path))
        mod = importlib.util.module_from_spec(spec)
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

# add a tiny health endpoint that lists registered routes
@app.route("/_health", methods=["GET"])
def _health():
    routes = []
    for r in sorted(app.url_map.iter_rules(), key=lambda x: str(x)):
        routes.append({
            "rule": str(r),
            "methods": sorted(list(r.methods - {"HEAD", "OPTIONS"}))
        })
    return jsonify({"status": "ok", "routes": routes})

# health alias expected by docker healthcheck
@app.route("/health", methods=["GET"])
def health_alias():
    return _health()

# path where your frontend build is placed (set FRONTEND_DIR env to override)
FRONTEND_DIR = os.getenv(
    "FRONTEND_DIR",
    str(pathlib.Path(__file__).resolve().parent / "frontend" / "build"),
)

# replace the existing root handler to serve the frontend index if present
from flask import send_from_directory, redirect, jsonify

# serve Vite output (dist) or fall back to legacy build folder
FRONTEND_DIRS = [
    pathlib.Path(__file__).resolve().parent / "frontend" / "dist",   # Vite output
    pathlib.Path(__file__).resolve().parent / "frontend" / "build",  # other tools
]

def _find_frontend_dir():
    for p in FRONTEND_DIRS:
        if p.exists() and p.is_dir():
            return p
    return None

@app.route("/", methods=["GET"])
def root():
    build = _find_frontend_dir()
    if build:
        return send_from_directory(str(build), "index.html")
    return redirect("/_health")

@app.route("/<path:requested>", methods=["GET"])
def serve_frontend(requested):
    build = _find_frontend_dir()
    if not build:
        return redirect("/_health")
    target = build / requested
    if target.exists() and target.is_file():
        return send_from_directory(str(build), requested)
    return send_from_directory(str(build), "index.html")

from flask import request, jsonify
import json
from urllib.parse import parse_qs
import datetime as dt

# Dev-friendly auth endpoint (temporary)
@app.route("/auth/login", methods=["POST"])
def auth_login():
    # try Flask JSON first
    data = request.get_json(silent=True)
    if not data:
        # try request.form (multipart/x-www-form-urlencoded)
        if request.form:
            data = request.form.to_dict()
        else:
            # try raw body as JSON or urlencoded
            raw = request.get_data(as_text=True) or ""
            raw = raw.strip()
            if raw:
                try:
                    data = json.loads(raw)
                except Exception:
                    try:
                        # parse x-www-form-urlencoded fallback
                        parsed = parse_qs(raw)
                        data = {k: v[0] for k, v in parsed.items()}
                    except Exception:
                        data = {}
            else:
                data = {}

    email = (data.get("email") or data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    if not email or not password:
        return jsonify({"error": "missing credentials"}), 400

    # dev-only quick account
    if email == "test@example.com" and password == "test123":
        payload = {"sub": email, "iat": int(dt.datetime.utcnow().timestamp())}
        token = jwt.encode(payload, app.config.get("JWT_SECRET", "devsecret-change-me"), algorithm="HS256")
        return jsonify({"token": token})

    return jsonify({"error": "invalid credentials"}), 401

if __name__ == "__main__":
    try:
        bootstrap()
    except Exception:
        pass

    print("Registered routes:")
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: str(r)):
        methods = ",".join(sorted(rule.methods - {"HEAD", "OPTIONS"}))
        print(f"{methods:20} -> {rule}")

    app.run(host=os.getenv("FLASK_HOST","0.0.0.0"), port=int(os.getenv("FLASK_PORT","8000")))
