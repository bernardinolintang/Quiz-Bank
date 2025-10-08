# backend/scripts/ingest_files.py
import importlib.util

# --- Load app.py: prefer container path (/app/app.py) when present, else use local ../app.py ---
import os
import uuid
from pathlib import Path
from typing import Dict, Optional, Tuple

from sqlalchemy import text

container_app = "/app/app.py"
local_app = str(Path(__file__).resolve().parents[1] / "app.py")
app_path = container_app if os.path.exists(container_app) else local_app
spec = importlib.util.spec_from_file_location("app_module", app_path)
app_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_module)
app = app_module.app
db = app_module.db

MOUNT = "/data/questions"  # host folder bind-mounted here

# File types we will index (add more later if needed)
ALLOWED_EXTS = {".pdf", ".md", ".txt", ".docx", ".rmd"}
IGNORE_PREFIXES = {"~$"}  # e.g., Office temp files


def guess_course_from_path(path: str) -> Optional[str]:
    tokens = ["ST1131", "DSA1101", "ST2137", "IND5003", "ST2131", "DSA3101"]
    low = path.lower()
    for token in tokens:
        if token.lower() in low:
            return token
    return None


def extract_text_any(path: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Returns (content, error). If extraction fails or unsupported, content=None and error has message.
    """
    ext = os.path.splitext(path)[1].lower()

    try:
        if ext in (".md", ".txt", ".rmd"):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read(), None

        if ext == ".pdf":
            try:
                import pdfplumber  # must be in requirements.txt
            except Exception as e:
                return None, f"pdfplumber not available: {e}"

            parts = []
            with pdfplumber.open(path) as pdf:
                for page in pdf.pages:
                    text_page = page.extract_text() or ""
                    if text_page.strip():
                        parts.append(text_page)
            return ("\n".join(parts) if parts else None), None

        if ext == ".docx":
            try:
                from docx import Document  # python-docx
            except Exception as e:
                return None, f"python-docx not available: {e}"

            doc = Document(path)
            lines = [p.text for p in doc.paragraphs]
            content = "\n".join(lines).strip()
            return (content if content else None), None

        return None, f"Unsupported extension: {ext}"

    except Exception as e:
        return None, f"Extraction error for {path}: {e}"


def ensure_table():
    with app.app_context():
        db.session.execute(
            text(
                """
        CREATE TABLE IF NOT EXISTS questions (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            course TEXT,
            q_type TEXT,
            content TEXT,
            file_path TEXT UNIQUE, -- prevent dup inserts of same file
            ext TEXT,
            tags TEXT,
            difficulty TEXT,
            times_used INTEGER,
            last_used TIMESTAMP,
            created_by TEXT
        );
        """
            )
        )
        db.session.commit()


def upsert_question(rec: Dict) -> bool:
    """
    Insert new row; if row exists (by file_path) and content is NULL, update content.
    Returns True if a new row was inserted, False otherwise.
    """
    with app.app_context():
        row = (
            db.session.execute(
                text("SELECT id, content FROM questions WHERE file_path = :p"),
                {"p": rec["file_path"]},
            )
            .mappings()
            .first()
        )

        if row:
            # Update only if previously had no content and now we extracted some
            if (not row["content"]) and rec.get("content"):
                db.session.execute(
                    text(
                        (
                            "UPDATE questions SET content = :content, ext = :ext, title = :title, "
                            "course = :course WHERE id = :id"
                        )
                    ),
                    {
                        "content": rec["content"],
                        "ext": rec["ext"],
                        "title": rec["title"],
                        "course": rec["course"],
                        "id": row["id"],
                    },
                )
                db.session.commit()
            return False

        # Insert new
        db.session.execute(
            text(
                (
                    "INSERT INTO questions (id, title, course, q_type, content, file_path, ext, tags, difficulty, "
                    "times_used, last_used, created_by) "
                    "VALUES (:id, :title, :course, :q_type, :content, :file_path, :ext, :tags, :difficulty, "
                    ":times_used, :last_used, :created_by)"
                )
            ),
            rec,
        )
        db.session.commit()
        return True


def main():
    ensure_table()
    added = 0
    seen = 0
    skipped = 0
    updated = 0
    errors = 0
    by_ext = {e: 0 for e in ALLOWED_EXTS}

    with app.app_context():
        if not os.path.isdir(MOUNT):
            print("❌ Mount path not found in container: {}".format(MOUNT))
            return

        for root, _, files in os.walk(MOUNT):
            for fname in files:
                seen += 1
                if any(fname.startswith(p) for p in IGNORE_PREFIXES):
                    skipped += 1
                    continue

                ext = os.path.splitext(fname)[1].lower()
                if ext not in ALLOWED_EXTS:
                    skipped += 1
                    continue

                file_path = os.path.join(root, fname)
                title = os.path.splitext(fname)[0]
                course = guess_course_from_path(file_path)

                content, err = extract_text_any(file_path)
                if err:
                    print("⚠️  {}".format(err))
                    errors += 1

                rec = {
                    "id": str(uuid.uuid4()),
                    "title": title,
                    "course": course,
                    "q_type": None,
                    "content": content,
                    "file_path": file_path,
                    "ext": ext,
                    "tags": None,
                    "difficulty": None,
                    "times_used": 0,
                    "last_used": None,
                    "created_by": None,
                }

                existed_before = db.session.execute(
                    text("SELECT 1 FROM questions WHERE file_path = :p"),
                    {"p": file_path},
                ).first()

                inserted = upsert_question(rec)
                if inserted:
                    added += 1
                    by_ext[ext] = by_ext.get(ext, 0) + 1
                else:
                    # If existed and we were able to fill previously-missing content, count that
                    if existed_before and content:
                        updated += 1

    print("✅ Ingest complete.")
    print("   Total files seen: {}".format(seen))
    print("   Added new rows  : {}".format(added))
    print("   Updated content : {}".format(updated))
    print("   Skipped         : {}".format(skipped))
    print("   Errors          : {}".format(errors))
    if added or updated:
        print("   By extension    : {}".format({k: v for k, v in by_ext.items() if v}))


if __name__ == "__main__":
    main()
