# app.py
import os, uuid, datetime as dt
from functools import wraps
from typing import Optional, Dict, Any, List
from flask import Flask, jsonify, request, make_response, g, redirect, send_from_directory, current_app
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from rapidfuzz import fuzz
import jwt
import logging
from lxml import etree
import json
import markdown

# Import our security utilities for password hashing
from backend.security import hash_password, verify_password, needs_rehash

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)
from sqlalchemy import Table, Column, String, Float, ForeignKey, Integer
from sqlalchemy.dialects.sqlite import JSON as SQLITE_JSON
import math
try:
    import numpy as np
except Exception:
    np = None

# Make SentenceTransformer optional to avoid TensorFlow import errors
try:
    # Set TF_CPP_MIN_LOG_LEVEL to reduce TensorFlow warnings
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
    from sentence_transformers import SentenceTransformer
except Exception as e:
    logger.warning(f"SentenceTransformer not available: {str(e)[:100]}")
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

_base_dir = pathlib.Path(__file__).resolve().parent
# Use PostgreSQL for this project
default_db = "postgresql://postgres:postgres@db:5432/postgres"
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", default_db)

# Ensure a repo-local temporary upload dir is configured and exists. This
# makes file paths consistent across processes instead of using system /tmp.
default_tmp = os.getenv("TEMP_UPLOAD_DIR", str(_base_dir / "tmp_uploads"))
app.config["TEMP_UPLOAD_DIR"] = default_tmp
try:
    os.makedirs(app.config["TEMP_UPLOAD_DIR"], exist_ok=True)
except Exception:
    pass
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET"] = os.getenv("JWT_SECRET", "devsecret-change-me")
db = SQLAlchemy(app)
# expose the db on the app object for modules that expect current_app.db
app.db = db

# Wait for the database to be reachable before proceeding with heavy route imports.
# This reduces transient OperationalError failures when the backend starts before
# the Postgres container's internal DNS/port is ready. We keep a short retry loop
# so the container will still start quickly if DB is available.
try:
    import time as _time
    _start = _time.time()
    _timeout = int(os.getenv('DB_STARTUP_TIMEOUT', '30'))
    while True:
        try:
            # simple lightweight probe
            db.session.execute(text('SELECT 1'))
            break
        except Exception:
            if _time.time() - _start > _timeout:
                logger.warning('Timed out waiting for DB to become available')
                break
            logger.info('Waiting for DB to be available...')
            _time.sleep(1)
except Exception:
    # Non-fatal: if the probe mechanism itself fails, continue and let later
    # DB operations surface errors; we avoid crashing the app at import time.
    logger.exception('DB availability probe failed')

# enable CORS for Streamlit/dev
CORS(app, resources={r"/*": {"origins": "*"}})

# Try to register internal blueprints if present
try:
    # backend package may exist in repo layout
    import importlib
    spec = importlib.util.find_spec('backend.questions_blueprint')
    if spec is not None:
        qmod = importlib.import_module('backend.questions_blueprint')
        app.register_blueprint(qmod.bp)
    else:
        # try relative import path
        from backend.questions_blueprint import bp as questions_bp
        app.register_blueprint(questions_bp)
except Exception:
    try:
        # best-effort: try loading by file path
        qpath = pathlib.Path(__file__).resolve().parent / 'backend' / 'questions_blueprint.py'
        if qpath.exists():
            spec = importlib.util.spec_from_file_location('questions_blueprint', str(qpath))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            app.register_blueprint(mod.bp)
    except Exception:
        pass

# analytics blueprint
try:
    spec = importlib.util.find_spec('backend.analytics_blueprint')
    if spec is not None:
        amod = importlib.import_module('backend.analytics_blueprint')
        app.register_blueprint(amod.bp)
    else:
        a_path = pathlib.Path(__file__).resolve().parent / 'backend' / 'analytics_blueprint.py'
        if a_path.exists():
            spec = importlib.util.spec_from_file_location('analytics_blueprint', str(a_path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            app.register_blueprint(mod.bp)
except Exception:
    pass

# Ensure the questions blueprint (ingest route) is available even if prior dynamic loads missed it
try:
    has_ingest = any('/questions/ingest_zip' == r.rule for r in app.url_map.iter_rules())
    if not has_ingest:
        q_path = pathlib.Path(__file__).resolve().parent / 'backend' / 'questions_blueprint.py'
        if q_path.exists():
            spec = importlib.util.spec_from_file_location('questions_blueprint_local', str(q_path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, 'bp'):
                try:
                    app.register_blueprint(mod.bp)
                except Exception:
                    pass
except Exception:
    pass

# contributions blueprint
try:
    spec = importlib.util.find_spec('backend.contributions_blueprint')
    if spec is not None:
        cmod = importlib.import_module('backend.contributions_blueprint')
        app.register_blueprint(cmod.bp)
    else:
        c_path = pathlib.Path(__file__).resolve().parent / 'backend' / 'contributions_blueprint.py'
        if c_path.exists():
            spec = importlib.util.spec_from_file_location('contributions_blueprint', str(c_path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            app.register_blueprint(mod.bp)
except Exception:
    pass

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
        # Users table for authentication
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY,
          first_name TEXT,
          last_name TEXT,
          username TEXT UNIQUE,
          email TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL,
          dob TEXT,
          institution TEXT,
          role TEXT DEFAULT 'instructor',
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """))
        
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
          last_used TIMESTAMP,
          created_by TEXT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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


        # question_embeddings table (portable)
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS question_embeddings (
          question_id TEXT PRIMARY KEY REFERENCES questions(id) ON DELETE CASCADE,
          model TEXT,
          vector TEXT,
          computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """))

        # cart table
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS cart (
          id TEXT PRIMARY KEY,
          user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """))
        
        # assemblies table for exams
        db.session.execute(text("""
        DROP TABLE IF EXISTS assemblies;
                                
        CREATE TABLE IF NOT EXISTS assemblies (
          id TEXT PRIMARY KEY,
          title TEXT,
          description TEXT,
          created_by TEXT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP                      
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

        # assembly_questions table
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS assembly_questions (
          id TEXT PRIMARY KEY,
          assembly_id TEXT REFERENCES assemblies(id) ON DELETE CASCADE,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          points INTEGER DEFAULT 1,
          position INTEGER
        );
        CREATE INDEX IF NOT EXISTS idx_assembly_questions ON assembly_questions(assembly_id);
        """))

        # bookmarks table
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS bookmarks (
          id TEXT PRIMARY KEY,
          user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          notes TEXT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_bookmarks_user ON bookmarks(user_id);
        """))

        # user_courses table for instructor course tracking
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS user_courses (
          id TEXT PRIMARY KEY,
          user_id TEXT NOT NULL,
          course_code TEXT NOT NULL,
          semester TEXT NOT NULL,
          status TEXT CHECK (status IN ('Completed', 'In Progress', 'To Be Taught')) DEFAULT 'To Be Taught',
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_user_courses_user_id ON user_courses(user_id);
        """))

        # ensure commits
        db.session.commit()


def seed_sample_questions():
    """Insert sample questions from backend/sample questions folder if the questions table is empty"""
    with app.app_context():
        try:
            # Check if questions table is empty
            count = db.session.execute(text("SELECT COUNT(*) FROM questions")).scalar()
            
            if count > 0:
                logger.info(f"Questions table already has {count} questions, skipping seed")
                return
            
            logger.info("Seeding sample questions from files...")
            
            # Import file extraction functions
            try:
                from backend.file_extractors import extract_any_file, parse_question_from_text
                from backend.pdf_to_latex import pdf_to_latex
            except ImportError as e:
                logger.error(f"Failed to import file extractors: {e}")
                return
            
            # Define the sample questions folder path (inside the backend package)
            # __file__ is <repo>/backend/app.py, so parent is <repo>/backend
            sample_questions_dir = pathlib.Path(__file__).parent / "sample questions"
            
            if not sample_questions_dir.exists():
                logger.warning(f"Sample questions directory not found: {sample_questions_dir}")
                return
            
            inserted_count = 0
            error_count = 0
            
            # Supported file extensions
            supported_extensions = {'.pdf', '.docx', '.doc', '.r', '.html', '.htm', '.txt', '.md'}
            
            # Walk through all subdirectories (course codes)
            for course_dir in sample_questions_dir.iterdir():
                if not course_dir.is_dir():
                    continue
                
                course_code = course_dir.name  # e.g., DSA1101, ST2131, ST2137
                logger.info(f"Processing course: {course_code}")
                
                # Process each file in the course directory
                for file_path in course_dir.iterdir():
                    if not file_path.is_file():
                        continue
                    
                    file_ext = file_path.suffix.lower()
                    if file_ext not in supported_extensions:
                        logger.info(f"Skipping unsupported file: {file_path.name}")
                        continue
                    
                    logger.info(f"Processing file: {file_path.name}")
                    
                    try:
                        # Extract content based on file type
                        content_str = None
                        parsed_questions = None
                        
                        if file_ext == '.pdf':
                            # Use PDF to LaTeX converter
                            latex_content, error = pdf_to_latex(str(file_path))
                            if error:
                                logger.error(f"PDF extraction error for {file_path.name}: {error}")
                                error_count += 1
                                continue
                            content_str = latex_content
                        
                        elif file_ext in ['.docx', '.doc', '.r', '.html', '.htm', '.txt', '.md']:
                            # Use generic file extractor
                            extracted_text, error = extract_any_file(str(file_path))
                            if error:
                                logger.error(f"File extraction error for {file_path.name}: {error}")
                                error_count += 1
                                continue
                            content_str = extracted_text
                        
                        # Try to parse multiple questions from the content
                        if content_str and parse_question_from_text:
                            try:
                                parsed_questions = parse_question_from_text(content_str, file_ext.lstrip('.'))
                            except Exception as e:
                                logger.warning(f"Could not parse questions from {file_path.name}: {e}")
                                parsed_questions = None
                        
                        # Normalize parsed questions into a list
                        if parsed_questions:
                            questions_to_insert = parsed_questions if isinstance(parsed_questions, list) else [parsed_questions]
                        else:
                            # Fallback: create a single question from the entire file content
                            questions_to_insert = [{
                                'title': file_path.stem,
                                'course': course_code,
                                'q_type': 'Essay',
                                'difficulty': 3,
                                'tags': f"{course_code.lower()},{file_ext.lstrip('.')}",
                                'stem_md': content_str[:2000] if content_str else ''
                            }]
                        
                        # Insert each question into the database
                        for q_data in questions_to_insert:
                            qid = str(uuid.uuid4())
                            
                            # Build content JSON
                            content_payload = {
                                'stem_md': q_data.get('stem_md', '')[:2000],
                                'explanation_md': q_data.get('explanation_md', ''),
                                'source_format': file_ext.lstrip('.'),
                                'source_file': file_path.name,
                                'concept': q_data.get('concept', 'General')
                            }
                            
                            # Add options if available (for MCQ)
                            if 'options' in q_data:
                                content_payload['options'] = q_data['options']
                            if 'answer' in q_data:
                                content_payload['answer'] = q_data['answer']
                            
                            question_record = {
                                'id': qid,
                                'title': q_data.get('title', file_path.stem)[:200],
                                'course': course_code,
                                'q_type': q_data.get('q_type', 'Essay'),
                                'difficulty': str(q_data.get('difficulty', 3)),
                                'tags': q_data.get('tags', f"{course_code.lower()},{file_ext.lstrip('.')}"),
                                'content': json.dumps(content_payload),
                                'times_used': 0
                            }
                            
                            db.session.execute(text("""
                                INSERT INTO questions (id, title, course, q_type, difficulty, tags, content, times_used, created_at)
                                VALUES (:id, :title, :course, :q_type, :difficulty, :tags, :content, :times_used, CURRENT_TIMESTAMP)
                            """), question_record)
                            
                            inserted_count += 1
                            logger.debug(f"Inserted question: {question_record['title']}")
                    
                    except Exception as e:
                        logger.error(f"Error processing file {file_path.name}: {str(e)}")
                        error_count += 1
                        continue
            
            db.session.commit()
            logger.info(f"Successfully seeded {inserted_count} questions from sample files ({error_count} errors)")
            
        except Exception as e:
            logger.error(f"Error seeding sample questions: {str(e)}")
            logger.exception(e)
            db.session.rollback()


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
_candidates = []
# Intentionally do NOT auto-load other top-level app.py variants from the repo.
# Those files often run their own bootstrap which attempts to connect to Postgres
# (host "db") and will raise during local test runs where Postgres isn't present.
# The project's blueprints are imported above from `backend/*.py` directly, and
# this loader is unnecessary for tests. Leaving _candidates empty avoids noisy
# OperationalError exceptions during test runs.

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

# --------------------------------------------------------------------
# Root route - API info (Streamlit frontend runs separately)
# --------------------------------------------------------------------
@app.route("/", methods=["GET"])
def root():
    """API root - returns basic info since Streamlit runs on its own port"""
    return jsonify({
        "name": "QuizArena API",
        "version": "1.0.0",
        "description": "Backend API for QuizArena quiz bank system",
        "frontend": "Streamlit (runs separately on port 8501)",
        "endpoints": {
            "health": "GET /_health",
            "api_health": "GET /health",
            "auth": {
                "login": "POST /auth/login",
                "signup": "POST /auth/signup",
                "reset_password": "POST /auth/reset-password"
            },
            "users": {
                "get_profile": "GET /api/users/me",
                "update_profile": "PUT /api/users/me"
            },
            "questions": {
                "list": "GET /questions",
                "create": "POST /questions",
                "get": "GET /questions/<id>",
                "update": "PUT /questions/<id>",
                "delete": "DELETE /questions/<id>"
            }
        }
    })

from flask import request, jsonify
import json
from urllib.parse import parse_qs
import datetime as dt

# --------------------------------------------------------------------
# Authentication Endpoints for Streamlit Frontend
# --------------------------------------------------------------------

@app.route("/auth/signup", methods=["POST"])
def auth_signup():
    """Create a new user account"""
    try:
        data = request.get_json(silent=True)
        if not data:
            if request.form:
                data = request.form.to_dict()
            else:
                raw = request.get_data(as_text=True) or ""
                if raw.strip():
                    try:
                        data = json.loads(raw)
                    except Exception:
                        try:
                            parsed = parse_qs(raw)
                            data = {k: v[0] for k, v in parsed.items()}
                        except Exception:
                            data = {}
                else:
                    data = {}
        
        # Extract fields
        first_name = (data.get("first_name") or "").strip()
        last_name = (data.get("last_name") or "").strip()
        username = (data.get("username") or "").strip()
        email = (data.get("email") or "").strip().lower()
        password = (data.get("password") or "").strip()
        dob = data.get("dob")
        institution = data.get("institution")
        
        # Validation
        if not all([first_name, last_name, username, email, password]):
            return jsonify({"error": "Missing required fields"}), 400
        
        if len(password) < 8:
            return jsonify({"error": "Password must be at least 8 characters"}), 400
        
        # No maximum length restriction - bcrypt_sha256 handles long passwords
        
        # Check if user already exists
        existing = db.session.execute(
            text("SELECT id FROM users WHERE email = :email OR username = :username"),
            {"email": email, "username": username}
        ).first()
        
        if existing:
            return jsonify({"error": "Email or username already exists"}), 409
        
        # Hash password using our security module
        # Accepts passwords of ANY length - no 72-byte limit with bcrypt_sha256
        logger.info("Creating user account for: %s", email)
        password_hash = hash_password(password)
        
        # Create user
        user_id = str(uuid.uuid4())
        db.session.execute(text("""
            INSERT INTO users (id, first_name, last_name, username, email, password_hash, dob, institution, role)
            VALUES (:id, :first_name, :last_name, :username, :email, :password_hash, :dob, :institution, :role)
        """), {
            "id": user_id,
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
            "email": email,
            "password_hash": password_hash,
            "dob": str(dob) if dob else None,
            "institution": institution,
            "role": "instructor"
        })
        db.session.commit()
        
        # Generate token
        payload = {
            "sub": user_id,
            "email": email,
            "username": username,
            "first_name": first_name,
            "last_name": last_name,
            "role": "instructor",
            "iat": int(dt.datetime.now(dt.timezone.utc).timestamp())
        }
        token = jwt.encode(payload, app.config.get("JWT_SECRET", "devsecret-change-me"), algorithm="HS256")
        
        return jsonify({
            "success": True,
            "message": "Account created successfully",
            "token": token,
            "user": {
                "id": user_id,
                "email": email,
                "username": username,
                "first_name": first_name,
                "last_name": last_name,
                "institution": institution
            }
        }), 201
    except ValueError as e:
        # Validation errors (e.g., from hash_password type checking)
        logger.warning("Signup validation error: %s", e)
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        # Log full error server-side, return generic message to client
        logger.error("Signup error: %s", e, exc_info=True)
        # Don't leak internal details to client
        return jsonify({"error": "An error occurred during signup. Please try again."}), 500

@app.route("/auth/login", methods=["POST"])
def auth_login():
    """Login endpoint - supports email or username with password rehashing"""
    try:
        data = request.get_json(silent=True)
        if not data:
            if request.form:
                data = request.form.to_dict()
            else:
                raw = request.get_data(as_text=True) or ""
                raw = raw.strip()
                if raw:
                    try:
                        data = json.loads(raw)
                    except Exception:
                        try:
                            parsed = parse_qs(raw)
                            data = {k: v[0] for k, v in parsed.items()}
                        except Exception:
                            data = {}
                else:
                    data = {}

        email_or_username = (data.get("email") or data.get("username") or "").strip().lower()
        password = (data.get("password") or "").strip()
        
        if not email_or_username or not password:
            return jsonify({"error": "Missing credentials"}), 400

        # Find user by email or username
        user = db.session.execute(text("""
            SELECT id, first_name, last_name, username, email, password_hash, role, institution
            FROM users 
            WHERE LOWER(email) = :login OR LOWER(username) = :login
        """), {"login": email_or_username}).mappings().first()
        
        if not user:
            logger.info("Login attempt for non-existent user: %s", email_or_username)
            return jsonify({"error": "Invalid credentials"}), 401
        
        # Verify password using our security module
        if not verify_password(password, user["password_hash"]):
            logger.info("Failed login attempt for user: %s", user["email"])
            return jsonify({"error": "Invalid credentials"}), 401
        
        logger.info("Successful login for user: %s", user["email"])
        
        # Check if password hash needs upgrade (bcrypt -> bcrypt_sha256)
        if needs_rehash(user["password_hash"]):
            try:
                logger.info("Upgrading password hash for user: %s", user["email"])
                new_hash = hash_password(password)
                db.session.execute(text("""
                    UPDATE users SET password_hash = :new_hash, updated_at = CURRENT_TIMESTAMP
                    WHERE id = :user_id
                """), {"new_hash": new_hash, "user_id": user["id"]})
                db.session.commit()
                logger.info("Password hash upgraded successfully for user: %s", user["email"])
            except Exception as rehash_error:
                # Don't fail login if rehash fails, just log it
                logger.warning("Failed to upgrade password hash for user %s: %s", 
                             user["email"], rehash_error)
                db.session.rollback()
        
        # Generate token
        payload = {
            "sub": user["id"],
            "email": user["email"],
            "username": user["username"],
            "first_name": user["first_name"],
            "last_name": user["last_name"],
            "role": user["role"],
            "iat": int(dt.datetime.now(dt.timezone.utc).timestamp())
        }
        token = jwt.encode(payload, app.config.get("JWT_SECRET", "devsecret-change-me"), algorithm="HS256")
        
        return jsonify({
            "success": True,
            "token": token,
            "user": {
                "id": user["id"],
                "email": user["email"],
                "username": user["username"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
                "role": user["role"],
                "institution": user["institution"]
            }
        })
    except ValueError as e:
        logger.warning("Login validation error: %s", e)
        return jsonify({"error": "Invalid input"}), 400
    except Exception as e:
        logger.error("Login error: %s", e, exc_info=True)
        return jsonify({"error": "An error occurred during login. Please try again."}), 500


@app.route("/auth/reset-password", methods=["POST"])
def auth_reset_password():
    """Reset password directly using email/username and new password"""
    try:
        # ... (Extraction and Validation code is fine, no change needed there) ...
        data = request.get_json(silent=True)
        if not data:
            data = request.form.to_dict() if request.form else {}
        
        email_or_username = (data.get("email") or data.get("username") or "").strip().lower()
        new_password = (data.get("new_password") or "").strip()
        
        if not email_or_username or not new_password:
            return jsonify({"error": "Missing email/username or new password"}), 400

        # Find user
        user = db.session.execute(
            text("SELECT id FROM users WHERE LOWER(email) = :login OR LOWER(username) = :login"),
            {"login": email_or_username}
        ).mappings().first()
        
        if not user:
            logger.warning("Password reset attempt for non-existent user: %s", email_or_username)
            return jsonify({"error": "User not found."}), 404
        
        # Hash the new password
        logger.info("Resetting password for user: %s", email_or_username)
        new_hash = hash_password(new_password)
        
        # --- Start Transaction Scope ---
        try:
            # Update the database
            db.session.execute(text("""
                UPDATE users SET password_hash = :new_hash, updated_at = CURRENT_TIMESTAMP
                WHERE id = :user_id
            """), {"new_hash": new_hash, "user_id": user["id"]})
            
            db.session.commit() # COMMIT IS HERE
            
            return jsonify({
                "success": True,
                "message": "Password updated successfully."
            })
            
        except Exception as db_e:
            # Catch DB-specific errors (like bad data type, constraint violation)
            db.session.rollback()
            logger.error("DB Update failed (Rolling back): %s", db_e, exc_info=True)
            return jsonify({"error": "Database failed to save the new password."}), 500

    except Exception as e:
        # Catch general errors (e.g., hash_password failing)
        logger.error("General Password reset error: %s", e, exc_info=True)
        return jsonify({"error": "An internal error occurred during password reset."}), 500



@app.route("/api/users/me", methods=["GET"])
def get_current_user():
    """Get current user profile"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    # Fetch full user details from database
    user_data = db.session.execute(text("""
        SELECT id, first_name, last_name, username, email, dob, institution, role, created_at
        FROM users WHERE id = :id
    """), {"id": user["sub"]}).mappings().first()
    
    if not user_data:
        return jsonify({"error": "User not found"}), 404
    
    return jsonify(dict(user_data))

# ================== Questions API ==================

# ================== Questions API ==================

@app.route("/api/questions/<qid>", methods=["DELETE"])
@require_role('instructor', 'admin')
def delete_question(qid):
    """Delete a question by ID"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        # Check if question exists and get owner
        row = db.session.execute(text("""
            SELECT created_by FROM questions WHERE id = :id
        """), {"id": qid}).first()
        
        if not row:
            return jsonify({"error": "Question not found"}), 404
        
        # Only allow admins or the question creator to delete
        if user.get("role") != "admin" and row[0] != user["sub"]:
            return jsonify({"error": "Forbidden - you can only delete your own questions"}), 403
        
        # Delete the question - cascading deletes will handle related records
        result = db.session.execute(text("""
            DELETE FROM questions WHERE id = :id
        """), {"id": qid})
        
        db.session.commit()
        
        return jsonify({"success": True})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting question {qid}: {str(e)}")
        return jsonify({"error": "Failed to delete question", "detail": str(e)}), 500

@app.route("/api/questions/<qid>", methods=["GET"])
def get_question(qid):
    """Get a single question by ID"""
    try:
        row = db.session.execute(text("""
            SELECT id, title, course, q_type, difficulty, tags, content, 
                   times_used, last_used, created_at, file_path, ext
            FROM questions WHERE id = :id
        """), {"id": qid}).mappings().first()
        
        if not row:
            return jsonify({"error": "Question not found"}), 404
        
        return jsonify(dict(row))
        
    except Exception as e:
        logger.error(f"Error fetching question {qid}: {str(e)}")
        return jsonify({"error": "Failed to fetch question", "detail": str(e)}), 500

# ================== Cart API ==================

@app.route("/api/cart", methods=["GET"])
def get_cart():
    """Get current user's cart items"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        # Get cart items with question details
        rows = db.session.execute(text("""
            SELECT c.id as cart_id, c.question_id, c.added_at,
                   q.title, q.course, q.q_type, q.difficulty, q.tags
            FROM cart c
            JOIN questions q ON c.question_id = q.id
            WHERE c.user_id = :user_id
            ORDER BY c.added_at DESC
        """), {"user_id": user_id}).mappings().all()
        
        items = [dict(row) for row in rows]
        
        return jsonify({
            "items": items,
            "count": len(items)
        })
        
    except Exception as e:
        logger.error(f"Error fetching cart: {str(e)}")
        return jsonify({"error": "Failed to fetch cart", "detail": str(e)}), 500

@app.route("/api/cart", methods=["POST"])
def add_to_cart():
    """Add a question to cart"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        data = request.get_json()
        question_id = data.get("question_id")
        
        if not question_id:
            return jsonify({"error": "question_id is required"}), 400
        
        user_id = user["sub"]
        
        # Check if already in cart
        existing = db.session.execute(text("""
            SELECT id FROM cart WHERE user_id = :user_id AND question_id = :question_id
        """), {"user_id": user_id, "question_id": question_id}).first()
        
        if existing:
            return jsonify({"success": True, "message": "Already in cart"})
        
        # Add to cart
        cart_id = str(uuid.uuid4())
        db.session.execute(text("""
            INSERT INTO cart (id, user_id, question_id, added_at)
            VALUES (:id, :user_id, :question_id, CURRENT_TIMESTAMP)
        """), {"id": cart_id, "user_id": user_id, "question_id": question_id})
        
        db.session.commit()
        
        return jsonify({"success": True, "cart_id": cart_id})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding to cart: {str(e)}")
        return jsonify({"error": "Failed to add to cart", "detail": str(e)}), 500

@app.route("/api/cart/<cart_id>", methods=["DELETE"])
def remove_from_cart(cart_id):
    """Remove an item from cart"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        # Delete cart item (only if it belongs to current user)
        result = db.session.execute(text("""
            DELETE FROM cart WHERE id = :cart_id AND user_id = :user_id
        """), {"cart_id": cart_id, "user_id": user_id})
        
        db.session.commit()
        
        if result.rowcount == 0:
            return jsonify({"error": "Cart item not found"}), 404
        
        return jsonify({"success": True})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error removing from cart: {str(e)}")
        return jsonify({"error": "Failed to remove from cart", "detail": str(e)}), 500

# ================== Bookmarks API ==================

@app.route("/api/bookmarks", methods=["GET"])
def get_bookmarks():
    """Get user's bookmarked questions"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        rows = db.session.execute(text("""
            SELECT b.id, b.question_id, q.title, q.course, q.q_type, 
                   q.difficulty, q.tags, b.notes, b.created_at
            FROM bookmarks b
            JOIN questions q ON b.question_id = q.id
            WHERE b.user_id = :user_id
            ORDER BY b.created_at DESC
        """), {"user_id": user_id}).mappings().all()
        
        return jsonify({
            "items": [dict(row) for row in rows],
            "count": len(rows)
        })
        
    except Exception as e:
        logger.error(f"Error fetching bookmarks: {str(e)}")
        return jsonify({"error": "Failed to fetch bookmarks", "detail": str(e)}), 500

@app.route("/api/bookmarks", methods=["POST"])
@require_role('instructor', 'admin')
def add_bookmark():
    """Add a question to bookmarks"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        data = request.get_json()
        question_id = data.get("question_id")
        notes = data.get("notes", "")
        
        if not question_id:
            return jsonify({"error": "question_id is required"}), 400
        
        user_id = user["sub"]
        
        # Check if already bookmarked
        existing = db.session.execute(text("""
            SELECT id FROM bookmarks 
            WHERE user_id = :user_id AND question_id = :question_id
        """), {"user_id": user_id, "question_id": question_id}).first()
        
        if existing:
            return jsonify({"success": True, "message": "Already bookmarked"})
        
        # Add bookmark
        bookmark_id = str(uuid.uuid4())
        db.session.execute(text("""
            INSERT INTO bookmarks (id, user_id, question_id, notes, created_at)
            VALUES (:id, :user_id, :question_id, :notes, CURRENT_TIMESTAMP)
        """), {
            "id": bookmark_id,
            "user_id": user_id,
            "question_id": question_id,
            "notes": notes
        })
        
        db.session.commit()
        
        return jsonify({"success": True, "bookmark_id": bookmark_id})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding bookmark: {str(e)}")
        return jsonify({"error": "Failed to add bookmark", "detail": str(e)}), 500

@app.route("/api/bookmarks/<bookmark_id>", methods=["DELETE"])
def delete_bookmark(bookmark_id):
    """Remove a bookmark"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        result = db.session.execute(text("""
            DELETE FROM bookmarks 
            WHERE id = :bookmark_id AND user_id = :user_id
        """), {"bookmark_id": bookmark_id, "user_id": user_id})
        
        db.session.commit()
        
        if result.rowcount == 0:
            return jsonify({"error": "Bookmark not found"}), 404
            
        return jsonify({"success": True})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error removing bookmark: {str(e)}")
        return jsonify({"error": "Failed to remove bookmark", "detail": str(e)}), 500

@app.route("/api/cart/clear", methods=["POST"])
def clear_cart():
    """Clear all items from cart"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        db.session.execute(text("""
            DELETE FROM cart WHERE user_id = :user_id
        """), {"user_id": user_id})
        
        db.session.commit()
        
        return jsonify({"success": True})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error clearing cart: {str(e)}")
        return jsonify({"error": "Failed to clear cart", "detail": str(e)}), 500

# ================== Assemblies/Exams API ==================

@app.route("/api/assemblies", methods=["GET"])
def get_assemblies():
    """Get user's exam assemblies"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        rows = db.session.execute(text("""
            SELECT id, title, description, created_at, updated_at
            FROM assemblies
            WHERE created_by = :user_id
            ORDER BY created_at DESC
        """), {"user_id": user_id}).mappings().all()
        
        assemblies = []
        for row in rows:
            assembly = dict(row)
            
            # Get question count for this assembly
            count = db.session.execute(text("""
                SELECT COUNT(*) FROM assembly_questions WHERE assembly_id = :assembly_id
            """), {"assembly_id": assembly["id"]}).scalar()
            
            assembly["question_count"] = count
            assemblies.append(assembly)
        
        return jsonify({"items": assemblies})
        
    except Exception as e:
        logger.error(f"Error fetching assemblies: {str(e)}")
        return jsonify({"error": "Failed to fetch assemblies", "detail": str(e)}), 500

@app.route("/api/assemblies", methods=["POST"])
def create_assembly():
    """Create a new exam assembly"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        data = request.get_json()
        title = data.get("title")
        description = data.get("description", "")
        question_ids = data.get("question_ids", [])
        
        if not title:
            return jsonify({"error": "title is required"}), 400
        
        user_id = user["sub"]
        assembly_id = str(uuid.uuid4())
        
        # Create assembly
        db.session.execute(text("""
            INSERT INTO assemblies (id, title, description, created_by, created_at, updated_at)
            VALUES (:id, :title, :description, :created_by, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """), {
            "id": assembly_id,
            "title": title,
            "description": description,
            "created_by": user_id
        })
        
        # Add questions to assembly
        for idx, qid in enumerate(question_ids):
            db.session.execute(text("""
                INSERT INTO assembly_questions (id, assembly_id, question_id, position)
                VALUES (:id, :assembly_id, :question_id, :position)
            """), {
                "id": str(uuid.uuid4()),
                "assembly_id": assembly_id,
                "question_id": qid,
                "position": idx
            })
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "assembly_id": assembly_id,
            "question_count": len(question_ids)
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating assembly: {str(e)}")
        return jsonify({"error": "Failed to create assembly", "detail": str(e)}), 500

@app.route("/api/assemblies/<assembly_id>", methods=["GET"])
def get_assembly(assembly_id):
    """Get assembly details with questions"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        # Get assembly
        assembly_row = db.session.execute(text("""
            SELECT id, title, description, created_at, updated_at
            FROM assemblies
            WHERE id = :id AND created_by = :user_id
        """), {"id": assembly_id, "user_id": user_id}).mappings().first()
        
        if not assembly_row:
            return jsonify({"error": "Assembly not found"}), 404
        
        assembly = dict(assembly_row)
        
        # Get questions
        question_rows = db.session.execute(text("""
            SELECT aq.position, q.id, q.title, q.course, q.q_type, q.difficulty, q.content
            FROM assembly_questions aq
            JOIN questions q ON aq.question_id = q.id
            WHERE aq.assembly_id = :assembly_id
            ORDER BY aq.position
        """), {"assembly_id": assembly_id}).mappings().all()
        
        assembly["questions"] = [dict(row) for row in question_rows]
        
        return jsonify(assembly)
        
    except Exception as e:
        logger.error(f"Error fetching assembly: {str(e)}")
        return jsonify({"error": "Failed to fetch assembly", "detail": str(e)}), 500

@app.route("/api/assemblies/<assembly_id>/export", methods=["GET"])
def export_assembly(assembly_id):
    """Export an assembly in specified format (markdown, pdf, qti)"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        format = request.args.get("format", "markdown").lower()
        
        if format not in ["markdown", "pdf", "qti"]:
            return jsonify({"error": "Invalid format. Supported formats: markdown, pdf, qti"}), 400
        
        # Get assembly info
        assembly = db.session.execute(text("""
            SELECT a.id, a.title, a.description, 
                   u.first_name, u.last_name, u.institution
            FROM assemblies a
            JOIN users u ON a.created_by = u.id
            WHERE a.id = :id AND a.created_by = :user_id
        """), {"id": assembly_id, "user_id": user_id}).mappings().first()
        
        if not assembly:
            return jsonify({"error": "Assembly not found"}), 404
            
        # Get questions
        questions = db.session.execute(text("""
            SELECT q.id, q.title, q.content, q.q_type, aq.position, aq.points
            FROM assembly_questions aq
            JOIN questions q ON aq.question_id = q.id
            WHERE aq.assembly_id = :assembly_id
            ORDER BY aq.position
        """), {"assembly_id": assembly_id}).mappings().all()
        

        # --- Generate clean markdown content (REMOVE METADATA) ---
        md_content = f"# {assembly['title']}\n\n"
        if assembly.get('description'):
            md_content += f"{assembly['description']}\n\n"
            md_content += "---\n\n" # Clean separator instead of creator info

        # Process questions to get the clean text and add a blank space
        for q in questions:
            # 1. Safely parse the JSON content field
            try:
                content_data = json.loads(q['content'])
                question_stem = content_data.get('stem_md', 'Question text not found.')
                # Remove any known answer placeholders from the stem for student view
                question_stem = re.sub(r'Ans:\s*[A-Za-z0-9().]*', '', question_stem, flags=re.IGNORECASE)
                question_stem = re.sub(r'Ans:\s*.*$', '', question_stem, flags=re.DOTALL | re.IGNORECASE)
                question_stem = re.sub(r'\n\nAns:.*$', '', question_stem, flags=re.DOTALL | re.IGNORECASE)
                question_stem = question_stem.split("\n\nAns:")[0].strip()
                question_stem = re.split(r"\n+Ans?\s*:", question_stem, flags=re.IGNORECASE)[0].strip()

            except Exception:
                # Fallback to raw content if JSON parsing fails
                question_stem = q['content']

            # 2. Add question header
            md_content += f"## Question {q['position'] + 1 } ({q['points']} points)\n\n"
            
            
            # 3. Add the clean question stem
            md_content += f"{question_stem.strip()}\n\n"
            
            # 4. ADD BLANK SPACE FOR STUDENT ANSWER
            md_content += "\n\n" # Two blank lines
            md_content += "**Answer:**\n\n"
            md_content += "\n" * 10 # 10 new lines for a visible blank area (works better in PDF)
            md_content += "---\n\n" # Separator for next question   

        if format == "markdown":
            # Return markdown
            response = make_response(md_content)
            response.headers['Content-Type'] = 'text/markdown'
            response.headers['Content-Disposition'] = f'attachment; filename="{assembly["title"]}.md"'
            return response
            
        elif format == "pdf":
            # Convert markdown to HTML first
            html = markdown.markdown(md_content)
            
            # Add some basic styling
            styled_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; }}
                    h1 {{ color: #2c3e50; }}
                    h2 {{ color: #34495e; margin-top: 30px; }}
                    .question {{ margin-bottom: 30px; }}
                </style>
            </head>
            <body>
                {html}
            </body>
            </html>
            """
            
            # Convert to PDF using WeasyPrint (optional dependency)
            HTML = None
            try:
                import importlib
                # Use find_spec to avoid static import errors in linters/IDEs
                if importlib.util.find_spec("weasyprint") is not None:
                    weasyprint = importlib.import_module("weasyprint")
                    HTML = getattr(weasyprint, "HTML", None)
            except Exception:
                HTML = None

            if HTML is None:
                logger.warning("WeasyPrint not available; cannot export PDF.")
                return jsonify({
                    "error": "PDF export is unavailable. Please install the optional dependency 'weasyprint' to enable PDF export."
                }), 503

            pdf = HTML(string=styled_html).write_pdf()
            
            response = make_response(pdf)
            response.headers['Content-Type'] = 'application/pdf'
            response.headers['Content-Disposition'] = f'attachment; filename="{assembly["title"]}.pdf"'
            return response
            
        else:  # QTI format
            # Create QTI assessment XML
            assessment = etree.Element('assessment', 
                                    title=assembly['title'],
                                    identifier=f"assessment_{assembly_id}")
            
            for q in questions:
                item = etree.SubElement(assessment, 'item',
                                      identifier=f"question_{q['id']}",
                                      title=q['title'])
                                      
                # Add question content
                content = etree.SubElement(item, 'presentation')
                material = etree.SubElement(content, 'material')
                mattext = etree.SubElement(material, 'mattext')
                mattext.text = q['content']
                
                # Add metadata
                metadata = etree.SubElement(item, 'metadata')
                qmd_type = etree.SubElement(metadata, 'qmd_type')
                qmd_type.text = q['q_type']
                
                points = etree.SubElement(metadata, 'qmd_points')
                points.text = str(q['points'])
            
            # Convert to string with pretty printing
            qti_xml = etree.tostring(assessment, pretty_print=True, 
                                   encoding='unicode', xml_declaration=True)
            
            response = make_response(qti_xml)
            response.headers['Content-Type'] = 'application/xml'
            response.headers['Content-Disposition'] = f'attachment; filename="{assembly["title"]}.xml"'
            return response
            
    except Exception as e:
        logger.error(f"Error exporting assembly {assembly_id}: {str(e)}")
        return jsonify({"error": "Failed to export assembly", "detail": str(e)}), 500

# ================== User Statistics API ==================

@app.route("/api/users/me/stats", methods=["GET"])
def get_user_stats():
    """Get current user's statistics"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        # Count questions used (from usage_log or assemblies)
        questions_used = db.session.execute(text("""
            SELECT COUNT(DISTINCT question_id) 
            FROM assembly_questions aq
            JOIN assemblies a ON aq.assembly_id = a.id
            WHERE a.created_by = :user_id
        """), {"user_id": user_id}).scalar() or 0
        
        # Count exams created
        exams_created = db.session.execute(text("""
            SELECT COUNT(*) FROM assemblies WHERE created_by = :user_id
        """), {"user_id": user_id}).scalar() or 0
        
        # Count cart items
        cart_items = db.session.execute(text("""
            SELECT COUNT(*) FROM cart WHERE user_id = :user_id
        """), {"user_id": user_id}).scalar() or 0
        
        # Count contributions (if contributions table exists)
        try:
            questions_shared = db.session.execute(text("""
                SELECT COUNT(*) FROM contributions 
                WHERE uploader = :user_id AND status = 'approved'
            """), {"user_id": user_id}).scalar() or 0
        except:
            questions_shared = 0
        
        return jsonify({
            "questions_used": questions_used,
            "exams_created": exams_created,
            "cart_items": cart_items,
            "questions_shared": questions_shared
        })
        
    except Exception as e:
        logger.error(f"Error fetching user stats: {str(e)}")
        return jsonify({"error": "Failed to fetch stats", "detail": str(e)}), 500


@app.route("/api/users/me/recommendations", methods=["GET"])
def get_user_recommendations():
    """
    Get AI-recommended questions based on user's activity and interests
    Uses collaborative filtering and content-based recommendations
    """
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        limit = int(request.args.get("limit", 10))
        
        # Get user's recent activity (courses, q_types, difficulty levels)
        user_profile = db.session.execute(text("""
            SELECT 
                q.course,
                q.q_type,
                q.difficulty,
                q.tags,
                COUNT(*) as usage_count
            FROM assembly_questions aq
            JOIN assemblies a ON aq.assembly_id = a.id
            JOIN questions q ON aq.question_id = q.id
            WHERE a.created_by = :user_id
            GROUP BY q.course, q.q_type, q.difficulty, q.tags
            ORDER BY usage_count DESC
            LIMIT 10
        """), {"user_id": user_id}).mappings().all()
        
        if not user_profile:
            # New user - recommend popular questions
            recommended = db.session.execute(text("""
                SELECT id, title, course, q_type, difficulty, tags, times_used
                FROM questions
                WHERE times_used > 0
                ORDER BY times_used DESC, created_at DESC
                LIMIT :limit
            """), {"limit": limit}).mappings().all()
        else:
            # Extract user preferences
            preferred_courses = [row['course'] for row in user_profile if row['course']]
            preferred_types = [row['q_type'] for row in user_profile if row['q_type']]
            avg_difficulty = sum(row['difficulty'] or 3 for row in user_profile) / len(user_profile)
            
            # Get user's already used questions
            used_questions = db.session.execute(text("""
                SELECT DISTINCT q.id
                FROM assembly_questions aq
                JOIN assemblies a ON aq.assembly_id = a.id
                JOIN questions q ON aq.question_id = q.id
                WHERE a.created_by = :user_id
            """), {"user_id": user_id}).scalars().all()
            
            used_ids_str = ','.join(f"'{qid}'" for qid in used_questions) if used_questions else "''"
            
            # Recommend similar questions (not yet used)
            query = f"""
                SELECT id, title, course, q_type, difficulty, tags, times_used,
                    CASE
                        WHEN course IN ({','.join(f"'{c}'" for c in preferred_courses if c)}) THEN 3
                        ELSE 0
                    END +
                    CASE
                        WHEN q_type IN ({','.join(f"'{t}'" for t in preferred_types if t)}) THEN 2
                        ELSE 0
                    END +
                    CASE
                        WHEN ABS(difficulty - {avg_difficulty:.1f}) <= 1 THEN 2
                        ELSE 0
                    END as relevance_score
                FROM questions
                WHERE id NOT IN ({used_ids_str})
                    AND (course IN ({','.join(f"'{c}'" for c in preferred_courses if c)})
                         OR q_type IN ({','.join(f"'{t}'" for t in preferred_types if t)}))
                ORDER BY relevance_score DESC, times_used DESC, created_at DESC
                LIMIT :limit
            """
            
            recommended = db.session.execute(text(query), {"limit": limit}).mappings().all()
        
        recommendations = []
        for row in recommended:
            rec = dict(row)
            rec['reason'] = _generate_recommendation_reason(rec, user_profile)
            recommendations.append(rec)
        
        return jsonify({
            "recommendations": recommendations,
            "count": len(recommendations)
        })
        
    except Exception as e:
        logger.error(f"Error fetching recommendations: {str(e)}")
        return jsonify({"error": "Failed to fetch recommendations", "detail": str(e)}), 500


def _generate_recommendation_reason(question: dict, user_profile: list) -> str:
    """Generate human-readable reason for recommendation"""
    reasons = []
    
    if user_profile:
        # Check if matches user's preferred course
        for row in user_profile:
            if row['course'] and row['course'] == question.get('course'):
                reasons.append(f"Matches your interest in {row['course']}")
                break
        
        # Check if matches preferred type
        for row in user_profile:
            if row['q_type'] and row['q_type'] == question.get('q_type'):
                reasons.append(f"Similar type: {row['q_type']}")
                break
        
        # Check difficulty match
        avg_diff = sum(row['difficulty'] or 3 for row in user_profile) / len(user_profile)
        if abs((question.get('difficulty') or 3) - avg_diff) <= 1:
            reasons.append(f"Appropriate difficulty level")
    
    # Popularity
    if question.get('times_used', 0) > 10:
        reasons.append(f"Popular question (used {question['times_used']} times)")
    
    if not reasons:
        reasons.append("New and trending")
    
    return " • ".join(reasons[:3])


# ================== User Courses API ==================

@app.route("/api/users/me/courses", methods=["GET"])
def get_user_courses():
    """Get current user's course list"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        rows = db.session.execute(text("""
            SELECT id, course_code, semester, status, created_at, updated_at
            FROM user_courses
            WHERE user_id = :user_id
            ORDER BY created_at DESC
        """), {"user_id": user_id}).mappings().all()
        
        courses = [dict(row) for row in rows]
        
        return jsonify({
            "courses": courses,
            "count": len(courses)
        })
        
    except Exception as e:
        logger.error(f"Error fetching user courses: {str(e)}")
        return jsonify({"error": "Failed to fetch courses", "detail": str(e)}), 500


@app.route("/api/users/me/courses", methods=["POST"])
def add_user_course():
    """Add a new course to user's list"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        course_code = data.get("course_code", "").strip()
        semester = data.get("semester", "").strip()
        status = data.get("status", "To Be Taught")
        
        if not course_code or not semester:
            return jsonify({"error": "course_code and semester are required"}), 400
        
        if status not in ["Completed", "In Progress", "To Be Taught"]:
            return jsonify({"error": "Invalid status. Must be Completed, In Progress, or To Be Taught"}), 400
        
        user_id = user["sub"]
        course_id = str(uuid.uuid4())
        
        db.session.execute(text("""
            INSERT INTO user_courses (id, user_id, course_code, semester, status, created_at, updated_at)
            VALUES (:id, :user_id, :course_code, :semester, :status, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """), {
            "id": course_id,
            "user_id": user_id,
            "course_code": course_code,
            "semester": semester,
            "status": status
        })
        
        db.session.commit()
        
        # Fetch the created record
        row = db.session.execute(text("""
            SELECT id, course_code, semester, status, created_at, updated_at
            FROM user_courses WHERE id = :id
        """), {"id": course_id}).mappings().first()
        
        return jsonify({
            "success": True,
            "course": dict(row)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding user course: {str(e)}")
        return jsonify({"error": "Failed to add course", "detail": str(e)}), 500


@app.route("/api/users/me/courses/<course_id>", methods=["PUT"])
def update_user_course(course_id):
    """Update an existing course in user's list"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        # Check if course belongs to user
        existing = db.session.execute(text("""
            SELECT id FROM user_courses WHERE id = :id AND user_id = :user_id
        """), {"id": course_id, "user_id": user_id}).first()
        
        if not existing:
            return jsonify({"error": "Course not found"}), 404
        
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        # Build update query dynamically
        updates = []
        params = {"id": course_id, "user_id": user_id}
        
        if "course_code" in data:
            updates.append("course_code = :course_code")
            params["course_code"] = data["course_code"].strip()
        
        if "semester" in data:
            updates.append("semester = :semester")
            params["semester"] = data["semester"].strip()
        
        if "status" in data:
            status = data["status"]
            if status not in ["Completed", "In Progress", "To Be Taught"]:
                return jsonify({"error": "Invalid status"}), 400
            updates.append("status = :status")
            params["status"] = status
        
        if not updates:
            return jsonify({"error": "No fields to update"}), 400
        
        updates.append("updated_at = CURRENT_TIMESTAMP")
        
        query = f"UPDATE user_courses SET {', '.join(updates)} WHERE id = :id AND user_id = :user_id"
        db.session.execute(text(query), params)
        db.session.commit()
        
        # Fetch updated record
        row = db.session.execute(text("""
            SELECT id, course_code, semester, status, created_at, updated_at
            FROM user_courses WHERE id = :id
        """), {"id": course_id}).mappings().first()
        
        return jsonify({
            "success": True,
            "course": dict(row)
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating user course: {str(e)}")
        return jsonify({"error": "Failed to update course", "detail": str(e)}), 500


@app.route("/api/users/me/courses/<course_id>", methods=["DELETE"])
def delete_user_course(course_id):
    """Delete a course from user's list"""
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        user_id = user["sub"]
        
        # Check if course belongs to user
        existing = db.session.execute(text("""
            SELECT id FROM user_courses WHERE id = :id AND user_id = :user_id
        """), {"id": course_id, "user_id": user_id}).first()
        
        if not existing:
            return jsonify({"error": "Course not found"}), 404
        
        db.session.execute(text("""
            DELETE FROM user_courses WHERE id = :id AND user_id = :user_id
        """), {"id": course_id, "user_id": user_id})
        
        db.session.commit()
        
        return jsonify({"success": True})
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting user course: {str(e)}")
        return jsonify({"error": "Failed to delete course", "detail": str(e)}), 500


@app.route("/api/nusmods/modules", methods=["GET"])
def get_nusmods_modules():
    """
    Fetch filtered module codes from NUSMods API
    Returns only modules starting with DSA, DSE, DSS, or ST
    Results are cached for 1 hour
    """
    try:
        import requests
        from datetime import datetime, timedelta
        
        # Check cache (simple in-memory cache)
        cache_key = "nusmods_modules"
        cache_expiry = "nusmods_modules_expiry"
        
        if hasattr(app, cache_key):
            expiry = getattr(app, cache_expiry, None)
            if expiry and datetime.now() < expiry:
                return jsonify({
                    "modules": getattr(app, cache_key),
                    "cached": True
                })
        
        # Fetch from NUSMods API
        response = requests.get(
            "https://api.nusmods.com/v2/2025-2026/moduleList.json",
            timeout=10
        )
        response.raise_for_status()
        
        all_modules = response.json()
        
        # Filter for DSA, DSE, DSS, ST modules
        filtered_modules = [
            module["moduleCode"]
            for module in all_modules
            if module["moduleCode"].startswith(("DSA", "DSE", "DSS", "ST"))
        ]
        
        # Sort alphabetically
        filtered_modules.sort()
        
        # Cache for 1 hour
        setattr(app, cache_key, filtered_modules)
        setattr(app, cache_expiry, datetime.now() + timedelta(hours=1))
        
        return jsonify({
            "modules": filtered_modules,
            "count": len(filtered_modules),
            "cached": False
        })
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching NUSMods data: {str(e)}")
        # Return fallback list if API fails
        fallback_modules = [
            "DSA1101", "DSA2101", "DSA3101", "DSA4101",
            "DSE1101", "DSE2101", "DSE3101",
            "DSS1101", "DSS2101", "DSS3101",
            "ST1131", "ST2131", "ST2132", "ST3131", "ST3236"
        ]
        return jsonify({
            "modules": fallback_modules,
            "count": len(fallback_modules),
            "error": "Using fallback list due to API error"
        })
    except Exception as e:
        logger.error(f"Unexpected error in NUSMods endpoint: {str(e)}")
        return jsonify({"error": "Failed to fetch modules", "detail": str(e)}), 500


# ================== Upload Questions API ==================

@app.route("/api/questions/upload", methods=["POST"])
@require_role('instructor', 'admin')
def upload_questions():
    """
    Upload questions via CSV/JSON file or JSON payload
    Supports: multipart/form-data with file, or JSON body
    """
    try:
        import csv
        import io
        
        inserted_ids = []
        errors = []
        
        # Check if file upload
        if 'file' in request.files:
            file = request.files['file']
            filename = file.filename.lower()
            
            if filename.endswith('.csv'):
                # Parse CSV
                content = file.read().decode('utf-8')
                reader = csv.DictReader(io.StringIO(content))
                questions_data = list(reader)
                
            elif filename.endswith('.json'):
                # Parse JSON file
                questions_data = json.load(file)
                if not isinstance(questions_data, list):
                    questions_data = [questions_data]
            else:
                return jsonify({"error": "Unsupported file type. Use CSV or JSON"}), 400
                
        else:
            # JSON body
            data = request.get_json()
            if not data:
                return jsonify({"error": "No data provided"}), 400
            
            if "questions" in data:
                questions_data = data["questions"]
            else:
                # Single question
                questions_data = [data]
        
        # Process each question
        for idx, q_data in enumerate(questions_data):
            try:
                # Extract fields
                title = q_data.get('title', '').strip()
                course = q_data.get('course', '').strip()
                q_type = q_data.get('q_type', 'MCQ').strip().upper()
                difficulty = q_data.get('difficulty')
                tags = q_data.get('tags', '')
                
                if not title:
                    errors.append({"index": idx, "error": "Missing title"})
                    continue
                
                # Normalize difficulty (1-5)
                try:
                    difficulty = int(difficulty) if difficulty else None
                    if difficulty and (difficulty < 1 or difficulty > 5):
                        difficulty = None
                except:
                    difficulty = None
                
                # Normalize tags (comma-separated, lowercase)
                if isinstance(tags, list):
                    tags = ','.join(tags)
                tags = ','.join([t.strip().lower() for t in str(tags).split(',') if t.strip()])
                
                # Build content JSON payload
                question_payload = {
                    "stem_md": q_data.get('stem_md', q_data.get('stem', '')),
                    "explanation_md": q_data.get('explanation_md', q_data.get('explanation', '')),
                    "time_limit_sec": int(q_data.get('time_limit_sec', 60))
                }
                
                # MCQ-specific fields
                if q_type == 'MCQ':
                    options = q_data.get('options', q_data.get('options_json', []))
                    if isinstance(options, str):
                        options = json.loads(options)
                    question_payload["options"] = options
                    
                    answer = q_data.get('answer', q_data.get('answer_json', {}))
                    if isinstance(answer, str):
                        answer = json.loads(answer)
                    question_payload["answer"] = answer
                elif q_type in ['FITB', 'FILL_IN_BLANK']:
                    answer = q_data.get('answer', q_data.get('answer_json', {}))
                    if isinstance(answer, str):
                        answer = json.loads(answer) if answer.startswith('{') else {"correct": [answer]}
                    question_payload["answer"] = answer
                
                # Serialize to JSON string
                content_json = json.dumps(question_payload)
                
                # Insert question
                question_id = str(uuid.uuid4())
                db.session.execute(text("""
                    INSERT INTO questions 
                    (id, title, course, q_type, difficulty, tags, content, times_used, last_used, created_at)
                    VALUES (:id, :title, :course, :q_type, :difficulty, :tags, :content, 0, NULL, CURRENT_TIMESTAMP)
                """), {
                    "id": question_id,
                    "title": title,
                    "course": course,
                    "q_type": q_type,
                    "difficulty": difficulty,
                    "tags": tags,
                    "content": content_json
                })
                
                # Insert initial revision
                revision_id = str(uuid.uuid4())
                db.session.execute(text("""
                    INSERT INTO question_revisions 
                    (id, question_id, title, course, q_type, content, tags, editor, edited_at)
                    VALUES (:id, :qid, :title, :course, :q_type, :content, :tags, :editor, CURRENT_TIMESTAMP)
                """), {
                    "id": revision_id,
                    "qid": question_id,
                    "title": title,
                    "course": course,
                    "q_type": q_type,
                    "content": content_json,
                    "tags": tags,
                    "editor": g.user.get('email', 'system')
                })
                
                inserted_ids.append(question_id)
                logger.info(f"Uploaded question: {title} (ID: {question_id})")
                
            except Exception as e:
                errors.append({"index": idx, "error": str(e), "data": q_data.get('title', 'N/A')})
                logger.error(f"Error processing question {idx}: {str(e)}")
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "inserted": len(inserted_ids),
            "question_ids": inserted_ids,
            "errors": errors
        }), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Upload questions failed: {str(e)}")
        return jsonify({"error": "Upload failed", "detail": str(e)}), 500

# ================== Update Question API ==================

@app.route("/api/questions/<qid>", methods=["PUT"])
@require_role('instructor', 'admin')
def update_question(qid):
    """Update a question and create revision snapshot"""
    try:
        data = request.get_json()
        
        # Get current state for revision snapshot
        current = db.session.execute(text("""
            SELECT title, course, q_type, content, tags 
            FROM questions WHERE id = :id
        """), {"id": qid}).mappings().first()
        
        if not current:
            return jsonify({"error": "Question not found"}), 404
        
        # Save pre-update snapshot to revisions
        revision_id = str(uuid.uuid4())
        db.session.execute(text("""
            INSERT INTO question_revisions 
            (id, question_id, title, course, q_type, content, tags, editor, edited_at)
            VALUES (:id, :qid, :title, :course, :q_type, :content, :tags, :editor, CURRENT_TIMESTAMP)
        """), {
            "id": revision_id,
            "qid": qid,
            "title": current["title"],
            "course": current["course"],
            "q_type": current["q_type"],
            "content": current["content"],
            "tags": current["tags"],
            "editor": g.user.get('email', 'system')
        })
        
        # Update question
        update_fields = []
        params = {"id": qid}
        
        if "title" in data:
            update_fields.append("title = :title")
            params["title"] = data["title"]
        if "course" in data:
            update_fields.append("course = :course")
            params["course"] = data["course"]
        if "q_type" in data:
            update_fields.append("q_type = :q_type")
            params["q_type"] = data["q_type"]
        if "difficulty" in data:
            update_fields.append("difficulty = :difficulty")
            params["difficulty"] = int(data["difficulty"])
        if "tags" in data:
            tags = data["tags"]
            if isinstance(tags, list):
                tags = ','.join(tags)
            tags = ','.join([t.strip().lower() for t in str(tags).split(',') if t.strip()])
            update_fields.append("tags = :tags")
            params["tags"] = tags
        if "content" in data:
            # If content is dict, serialize it
            content = data["content"]
            if isinstance(content, dict):
                content = json.dumps(content)
            update_fields.append("content = :content")
            params["content"] = content
        
        if update_fields:
            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            sql = f"UPDATE questions SET {', '.join(update_fields)} WHERE id = :id"
            db.session.execute(text(sql), params)
            db.session.commit()
        
        # Return updated record
        updated = db.session.execute(text("""
            SELECT * FROM questions WHERE id = :id
        """), {"id": qid}).mappings().first()
        
        return jsonify(dict(updated))
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating question {qid}: {str(e)}")
        return jsonify({"error": "Update failed", "detail": str(e)}), 500

# ================== Version History API ==================

@app.route("/api/questions/<qid>/versions", methods=["GET"])
def get_question_versions(qid):
    """Get version history for a question"""
    try:
        rows = db.session.execute(text("""
            SELECT id, edited_at, editor, title, q_type
            FROM question_revisions
            WHERE question_id = :qid
            ORDER BY edited_at DESC
        """), {"qid": qid}).mappings().all()
        
        versions = [dict(row) for row in rows]
        
        return jsonify({"versions": versions, "count": len(versions)})
        
    except Exception as e:
        logger.error(f"Error fetching versions for {qid}: {str(e)}")
        return jsonify({"error": "Failed to fetch versions", "detail": str(e)}), 500

@app.route("/api/questions/<qid>/diff", methods=["GET"])
def get_question_diff(qid):
    """Get HTML diff between two versions"""
    try:
        import difflib
        
        rev_from = request.args.get('from')
        rev_to = request.args.get('to')
        
        if not rev_from or not rev_to:
            return jsonify({"error": "Missing 'from' or 'to' parameters"}), 400
        
        # Get both versions
        from_rev = db.session.execute(text("""
            SELECT title, content, tags FROM question_revisions WHERE id = :id
        """), {"id": rev_from}).mappings().first()
        
        to_rev = db.session.execute(text("""
            SELECT title, content, tags FROM question_revisions WHERE id = :id
        """), {"id": rev_to}).mappings().first()
        
        if not from_rev or not to_rev:
            return jsonify({"error": "Version not found"}), 404
        
        # Generate HTML diff
        differ = difflib.HtmlDiff()
        
        # Title diff
        title_diff = differ.make_table(
            [from_rev["title"]], 
            [to_rev["title"]],
            fromdesc="From",
            todesc="To"
        )
        
        # Content diff (split by lines)
        from_content = str(from_rev["content"] or "").split('\n')
        to_content = str(to_rev["content"] or "").split('\n')
        content_diff = differ.make_table(
            from_content,
            to_content,
            fromdesc="From",
            todesc="To",
            context=True,
            numlines=3
        )
        
        # Tags diff
        tags_diff = differ.make_table(
            [from_rev["tags"] or ""],
            [to_rev["tags"] or ""],
            fromdesc="From",
            todesc="To"
        )
        
        html = f"""
        <div class="diff-container">
            <h3>Title</h3>
            {title_diff}
            <h3>Content</h3>
            {content_diff}
            <h3>Tags</h3>
            {tags_diff}
        </div>
        """
        
        return jsonify({"html": html})
        
    except Exception as e:
        logger.error(f"Error generating diff for {qid}: {str(e)}")
        return jsonify({"error": "Failed to generate diff", "detail": str(e)}), 500

# ================== Similar Questions API ==================

@app.route("/api/questions/<qid>/similar", methods=["GET"])
def get_similar_questions(qid):
    """Find similar questions using fuzzy matching or embeddings"""
    try:
        k = int(request.args.get('k', 10))
        
        # Get source question
        source = db.session.execute(text("""
            SELECT title, content, tags FROM questions WHERE id = :id
        """), {"id": qid}).mappings().first()
        
        if not source:
            return jsonify({"error": "Question not found"}), 404
        
        # Build searchable text
        source_text = f"{source['title']} {source['content']} {source['tags'] or ''}"
        
        # Try embeddings first (if available)
        try:
            source_embedding = db.session.execute(text("""
                SELECT embedding FROM question_embeddings WHERE question_id = :id
            """), {"id": qid}).scalar()
            
            if source_embedding:
                # Use cosine similarity (requires vector data)
                logger.info("Using embeddings for similarity")
                # Placeholder: implement if embeddings are proper vectors
                pass
        except:
            pass
        
        # Fallback: fuzzy text matching
        logger.info("Using fuzzy matching for similarity")
        
        # Get candidate questions (exclude source)
        candidates = db.session.execute(text("""
            SELECT id, title, content, course, q_type, difficulty, tags
            FROM questions
            WHERE id != :qid
            LIMIT 200
        """), {"qid": qid}).mappings().all()
        
        # Calculate similarity scores
        results = []
        for candidate in candidates:
            candidate_text = f"{candidate['title']} {candidate['content']} {candidate['tags'] or ''}"
            score = fuzz.token_sort_ratio(source_text, candidate_text)
            
            if score > 30:  # Threshold
                results.append({
                    "id": candidate["id"],
                    "title": candidate["title"],
                    "score": score,
                    "course": candidate["course"],
                    "q_type": candidate["q_type"],
                    "difficulty": candidate["difficulty"],
                    "tags": candidate["tags"]
                })
        
        # Sort by score descending
        results.sort(key=lambda x: x["score"], reverse=True)
        
        # Return top k
        return jsonify({"similar": results[:k], "count": len(results[:k])})
        
    except Exception as e:
        logger.error(f"Error finding similar questions for {qid}: {str(e)}")
        return jsonify({"error": "Failed to find similar questions", "detail": str(e)}), 500

# ================== Create Variant API ==================

@app.route("/api/questions/<qid>/variant", methods=["POST"])
@require_role('instructor', 'admin')
def create_variant(qid):
    """Clone a question to create a variant"""
    try:
        data = request.get_json() or {}
        
        # Get source question
        source = db.session.execute(text("""
            SELECT title, course, q_type, difficulty, tags, content
            FROM questions WHERE id = :id
        """), {"id": qid}).mappings().first()
        
        if not source:
            return jsonify({"error": "Source question not found"}), 404
        
        # Create new question ID
        new_id = str(uuid.uuid4())
        
        # Prepare title
        new_title = data.get('title', f"Variant: {source['title']}")
        
        # Insert variant
        db.session.execute(text("""
            INSERT INTO questions 
            (id, title, course, q_type, difficulty, tags, content, times_used, last_used, created_at)
            VALUES (:id, :title, :course, :q_type, :difficulty, :tags, :content, 0, NULL, CURRENT_TIMESTAMP)
        """), {
            "id": new_id,
            "title": new_title,
            "course": source["course"],
            "q_type": source["q_type"],
            "difficulty": source["difficulty"],
            "tags": source["tags"],
            "content": source["content"]
        })
        
        # Insert initial revision for variant
        revision_id = str(uuid.uuid4())
        db.session.execute(text("""
            INSERT INTO question_revisions 
            (id, question_id, title, course, q_type, content, tags, editor, edited_at)
            VALUES (:id, :qid, :title, :course, :q_type, :content, :tags, :editor, CURRENT_TIMESTAMP)
        """), {
            "id": revision_id,
            "qid": new_id,
            "title": new_title,
            "course": source["course"],
            "q_type": source["q_type"],
            "content": source["content"],
            "tags": source["tags"],
            "editor": g.user.get('email', 'system')
        })
        
        db.session.commit()
        
        logger.info(f"Created variant {new_id} from {qid}")
        
        return jsonify({"success": True, "new_id": new_id, "title": new_title}), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating variant from {qid}: {str(e)}")
        return jsonify({"error": "Failed to create variant", "detail": str(e)}), 500

# ================== Auto-Build Assembly API ==================

@app.route("/api/assemblies/auto_build", methods=["POST"])
@require_role('instructor', 'admin')
def auto_build_assembly():
    """Auto-build an assembly based on constraints"""
    try:
        data = request.get_json()
        title = data.get('title', 'Auto-Generated Assembly')
        constraints = data.get('constraints', {})
        
        num_questions = constraints.get('num_questions', 20)
        difficulty_mix = constraints.get('difficulty_mix', {})  # {1: 2, 2: 4, ...}
        composition = constraints.get('composition', {})  # {"MCQ": 14, "FITB": 4, ...}
        include_courses = constraints.get('include_courses', [])
        include_concepts = constraints.get('include_concepts', [])
        exclude_tags = constraints.get('exclude_tags', [])
        min_days_since_last_used = constraints.get('min_days_since_last_used', 0)
        
        # Build SQL filters
        filters = []
        params = {}
        
        if include_courses:
            placeholders = ', '.join([f":course{i}" for i in range(len(include_courses))])
            filters.append(f"course IN ({placeholders})")
            for i, course in enumerate(include_courses):
                params[f"course{i}"] = course
        
        if exclude_tags:
            for i, tag in enumerate(exclude_tags):
                filters.append(f"(tags NOT LIKE :excl_tag{i} OR tags IS NULL)")
                params[f"excl_tag{i}"] = f"%{tag}%"
        
        if min_days_since_last_used > 0:
            filters.append(f"(last_used IS NULL OR last_used < CURRENT_TIMESTAMP - INTERVAL '{min_days_since_last_used} days')")
        
        where_clause = " AND ".join(filters) if filters else "1=1"
        
        # Fetch candidate pool
        sql = f"""
            SELECT id, title, q_type, difficulty, course, tags, content, last_used
            FROM questions
            WHERE {where_clause}
            ORDER BY COALESCE(last_used, '1900-01-01') ASC, RANDOM()
            LIMIT 500
        """
        
        candidates = db.session.execute(text(sql), params).mappings().all()
        
        if not candidates:
            return jsonify({"error": "No questions match the constraints"}), 400
        
        # Select questions greedily
        selected = []
        selected_ids = set()
        
        # Group by composition (MCQ, FITB, Essay, etc.)
        for q_type, needed_count in composition.items():
            type_candidates = [q for q in candidates if q["q_type"] == q_type.upper() and q["id"] not in selected_ids]
            
            # Further filter by difficulty if mix specified
            if difficulty_mix:
                for diff_level, diff_count in difficulty_mix.items():
                    diff_level = int(diff_level)
                    diff_candidates = [q for q in type_candidates if q["difficulty"] == diff_level and q["id"] not in selected_ids]
                    
                    for q in diff_candidates[:diff_count]:
                        if len(selected) < num_questions:
                            selected.append(dict(q))
                            selected_ids.add(q["id"])
            else:
                # No difficulty mix, just pick by type
                for q in type_candidates[:needed_count]:
                    if len(selected) < num_questions:
                        selected.append(dict(q))
                        selected_ids.add(q["id"])
        
        # Fill remaining slots if needed
        while len(selected) < num_questions and len(candidates) > len(selected_ids):
            for q in candidates:
                if q["id"] not in selected_ids:
                    selected.append(dict(q))
                    selected_ids.add(q["id"])
                    if len(selected) >= num_questions:
                        break
        
        if len(selected) == 0:
            return jsonify({"error": "Could not select any questions"}), 400
        
        # Create assembly
        assembly_id = str(uuid.uuid4())
        user_id = g.user["sub"]
        
        db.session.execute(text("""
            INSERT INTO assemblies (id, title, description, created_by, created_at, updated_at)
            VALUES (:id, :title, :desc, :created_by, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """), {
            "id": assembly_id,
            "title": title,
            "desc": json.dumps(constraints),
            "created_by": user_id
        })
        
        # Add questions to assembly
        for idx, question in enumerate(selected):
            db.session.execute(text("""
                INSERT INTO assembly_questions (id, assembly_id, question_id, position)
                VALUES (:id, :assembly_id, :question_id, :position)
            """), {
                "id": str(uuid.uuid4()),
                "assembly_id": assembly_id,
                "question_id": question["id"],
                "position": idx
            })
        
        db.session.commit()
        
        logger.info(f"Auto-built assembly {assembly_id} with {len(selected)} questions")
        
        return jsonify({
            "success": True,
            "assembly_id": assembly_id,
            "selected": selected,
            "count": len(selected)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error auto-building assembly: {str(e)}")
        return jsonify({"error": "Failed to auto-build assembly", "detail": str(e)}), 500

# ================== Enhanced Browse Questions ==================

@app.route("/api/questions", methods=["GET"])
def get_questions():
    """
    Get questions list with filters and pagination
    Query params: course, q_type, difficulty, difficulty_min, difficulty_max, 
                  tags, tag, search, q (keyword), page, size
    """
    try:
        # Get query parameters
        course = request.args.get("course")
        q_type = request.args.get("q_type")
        difficulty = request.args.get("difficulty")
        difficulty_min = request.args.get("difficulty_min")
        difficulty_max = request.args.get("difficulty_max")
        tags = request.args.get("tags")
        tag = request.args.get("tag")
        search = request.args.get("search") or request.args.get("q")
        page = int(request.args.get("page", 1))
        size = int(request.args.get("size", 50))
        
        # Build query
        conditions = []
        params = {}
        
        if course:
            conditions.append("course = :course")
            params["course"] = course
        
        if q_type:
            conditions.append("q_type = :q_type")
            params["q_type"] = q_type
        
        if difficulty:
            conditions.append("difficulty = :difficulty")
            params["difficulty"] = int(difficulty)
        
        if difficulty_min:
            conditions.append("difficulty >= :difficulty_min")
            params["difficulty_min"] = int(difficulty_min)
        
        if difficulty_max:
            conditions.append("difficulty <= :difficulty_max")
            params["difficulty_max"] = int(difficulty_max)
        
        if tags:
            conditions.append("tags LIKE :tags")
            params["tags"] = f"%{tags}%"
        
        if tag:
            conditions.append("tags LIKE :tag")
            params["tag"] = f"%{tag}%"
        
        if search:
            conditions.append("(title LIKE :search OR content LIKE :search OR tags LIKE :search)")
            params["search"] = f"%{search}%"
        
        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        
        # Get total count
        count_sql = f"SELECT COUNT(*) as total FROM questions{where_clause}"
        total = db.session.execute(text(count_sql), params).scalar()
        
        # Get paginated results
        offset = (page - 1) * size
        params["limit"] = size
        params["offset"] = offset
        
        query_sql = f"""
            SELECT id, title, course, q_type, difficulty, tags, content, 
                   times_used, last_used, created_at
            FROM questions
            {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """
        
        rows = db.session.execute(text(query_sql), params).mappings().all()
        items = [dict(row) for row in rows]
        
        return jsonify({
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "pages": math.ceil(total / size) if size > 0 else 0
        })
        
    except Exception as e:
        logger.error(f"Error fetching questions: {str(e)}")
        return jsonify({"error": "Failed to fetch questions", "detail": str(e)}), 500

if __name__ == "__main__":
    # Ensure DB schema is created even if the app started just as DB became available.
    # Retry bootstrap within the same DB startup timeout window.
    try:
        import time as _time
        _deadline = _time.time() + int(os.getenv('DB_STARTUP_TIMEOUT', '30'))
        while True:
            try:
                bootstrap()
                break
            except Exception as _e:
                if _time.time() > _deadline:
                    logger.warning(f"Bootstrap failed after timeout: {_e}")
                    break
                logger.info(f"Bootstrap not ready, retrying in 1s: {_e}")
                _time.sleep(1)
        
        # Seed sample questions after successful bootstrap
        try:
            seed_sample_questions()
        except Exception as _e:
            logger.warning(f"Failed to seed sample questions: {_e}")
            
    except Exception:
        # Last-resort: don't crash the process; routes may still function and later operations can create tables
        logger.exception("Unexpected error running bootstrap")

    print("Registered routes:")
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: str(r)):
        methods = ",".join(sorted(rule.methods - {"HEAD", "OPTIONS"}))
        print(f"{methods:20} -> {rule}")

    app.run(host=os.getenv("FLASK_HOST","0.0.0.0"), port=int(os.getenv("FLASK_PORT","8000")))
