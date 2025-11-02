# backend/scripts/ingest_files.py
import os
import uuid
import importlib.util
from typing import Optional, Tuple, Dict
from sqlalchemy import text
import json
import csv
import io
import re
from zipfile import ZipFile

# --- Load /app/backend/app.py explicitly so we can access app & db ---
spec = importlib.util.spec_from_file_location("app_module", "/app/backend/app.py")
app_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_module)
app = app_module.app
db  = app_module.db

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
        db.session.execute(text("""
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
        """))
        db.session.commit()

def upsert_question(rec: Dict) -> bool:
    """
    Insert new row; if row exists (by file_path) and content is NULL, update content.
    Returns True if a new row was inserted, False otherwise.
    """
    with app.app_context():
        row = db.session.execute(
            text("SELECT id, content FROM questions WHERE file_path = :p"),
            {"p": rec["file_path"]}
        ).mappings().first()

        if row:
            # Update only if previously had no content and now we extracted some
            if (not row["content"]) and rec.get("content"):
                db.session.execute(
                    text("UPDATE questions SET content = :content, ext = :ext, title = :title, course = :course WHERE id = :id"),
                    {
                        "content": rec["content"],
                        "ext": rec["ext"],
                        "title": rec["title"],
                        "course": rec["course"],
                        "id": row["id"]
                    }
                )
                db.session.commit()
            return False

        # Insert new
        db.session.execute(text("""
            INSERT INTO questions (id, title, course, q_type, content, file_path, ext, tags, difficulty, times_used, last_used, created_by)
            VALUES (:id, :title, :course, :q_type, :content, :file_path, :ext, :tags, :difficulty, :times_used, :last_used, :created_by)
        """), rec)
        db.session.commit()
        return True

def parse_metadata_from_zip(zipf: ZipFile):
    """
    Read metadata.json or metadata.csv from a ZipFile and return a mapping:
      basename -> { "difficulty": float, "tags": [...], "course": str, "concepts": [...] }
    This must be a pure util (no dynamic imports of app).
    """
    meta = {}
    try:
        names = set(zipf.namelist())
    except Exception:
        return meta

    if "metadata.json" in names:
        try:
            data = zipf.read("metadata.json")
            j = json.loads(data.decode("utf8"))
            if isinstance(j, dict):
                for k, v in j.items():
                    if not isinstance(v, dict):
                        continue
                    entry = {}
                    if "difficulty" in v:
                        try:
                            entry["difficulty"] = float(v["difficulty"])
                        except Exception:
                            pass
                    if "tags" in v and v["tags"]:
                        if isinstance(v["tags"], (list, tuple)):
                            entry["tags"] = [t.strip() for t in v["tags"] if str(t).strip()]
                        else:
                            entry["tags"] = [t.strip() for t in re.split("[,;]", str(v["tags"])) if t.strip()]
                    if "course" in v and v["course"]:
                        entry["course"] = str(v["course"]).strip()
                    if "concepts" in v and v["concepts"]:
                        if isinstance(v["concepts"], (list, tuple)):
                            entry["concepts"] = [c.strip() for c in v["concepts"] if str(c).strip()]
                        else:
                            entry["concepts"] = [c.strip() for c in re.split("[,;]", str(v["concepts"])) if c.strip()]
                    meta[os.path.basename(k)] = entry
        except Exception:
            pass

    if "metadata.csv" in names:
        try:
            data = zipf.read("metadata.csv").decode("utf8")
            rdr = csv.DictReader(io.StringIO(data))
            for row in rdr:
                fname = (row.get("filename") or row.get("file") or "").strip()
                if not fname:
                    continue
                entry = {}
                if row.get("difficulty"):
                    try:
                        entry["difficulty"] = float(row.get("difficulty"))
                    except Exception:
                        pass
                tags = row.get("tags") or row.get("tag") or ""
                if tags:
                    entry["tags"] = [t.strip() for t in re.split("[,;]", tags) if t.strip()]
                course = row.get("course") or ""
                if course:
                    entry["course"] = course.strip()
                concepts = row.get("concepts") or row.get("concept") or ""
                if concepts:
                    entry["concepts"] = [c.strip() for c in re.split("[,;]", concepts) if c.strip()]
                meta[os.path.basename(fname)] = entry
        except Exception:
            pass

    return meta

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
            print(f"❌ Mount path not found in container: {MOUNT}")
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
                    print(f"⚠️  {err}")
                    errors += 1

                # For PDFs, try to generate a LaTeX representation and save as a sidecar file.
                latex_text = None
                try:
                    if os.path.splitext(fname)[1].lower() == '.pdf':
                        try:
                            from scripts.pdf_to_latex import convert_pdf_to_latex
                            latex_text = convert_pdf_to_latex(file_path)
                            if latex_text:
                                sidecar = file_path + '.latex.txt'
                                try:
                                    with open(sidecar, 'w', encoding='utf8') as sf:
                                        sf.write(latex_text)
                                except Exception:
                                    pass
                                # if we didn't extract text content, use latex as content; otherwise append
                                if not content:
                                    content = latex_text
                                else:
                                    content = content + '\n\n[LaTeX]\n' + latex_text
                        except Exception:
                            # best-effort only, don't fail the whole ingest
                            pass
                except Exception:
                    pass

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
                    {"p": file_path}
                ).first()

                inserted = upsert_question(rec)
                if inserted:
                    added += 1
                    by_ext[ext] = by_ext.get(ext, 0) + 1
                else:
                    # If existed and we were able to fill previously-missing content, count that
                    if existed_before and content:
                        updated += 1

    print(f"✅ Ingest complete.")
    print(f"   Total files seen: {seen}")
    print(f"   Added new rows  : {added}")
    print(f"   Updated content : {updated}")
    print(f"   Skipped         : {skipped}")
    print(f"   Errors          : {errors}")
    if added or updated:
        print("   By extension    :", {k: v for k, v in by_ext.items() if v})

if __name__ == "__main__":
    main()
