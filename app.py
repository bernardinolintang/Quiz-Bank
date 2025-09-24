
# app.py
import os, uuid, datetime as dt
from functools import wraps
from typing import Optional, Dict, Any, List
from flask import Flask, jsonify, request, g, make_response
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from rapidfuzz import fuzz
import jwt
from passlib.hash import bcrypt
from lxml import etree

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
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS question_variants (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          variant_type TEXT,
          content TEXT
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS question_similarities (
          a_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          b_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          score DOUBLE PRECISION,
          PRIMARY KEY (a_id, b_id)
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS question_solutions (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          content TEXT,
          file_path TEXT,
          ext TEXT,
          uploaded_by TEXT,
          uploaded_at TIMESTAMP DEFAULT NOW()
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS performance (
          id SERIAL PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          cohort TEXT,
          course TEXT,
          avg_score DOUBLE PRECISION,
          num_attempts INT,
          date DATE
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS calibrated_difficulty (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          course TEXT,
          cohort TEXT,
          difficulty TEXT,
          method TEXT,
          computed_at TIMESTAMP DEFAULT NOW()
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS assemblies (
          id TEXT PRIMARY KEY,
          title TEXT,
          course TEXT,
          created_by TEXT,
          created_at TIMESTAMP DEFAULT NOW()
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS assembly_items (
          id TEXT PRIMARY KEY,
          assembly_id TEXT REFERENCES assemblies(id) ON DELETE CASCADE,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          points INT DEFAULT 1,
          position INT
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS question_revisions (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          editor TEXT,
          edited_at TIMESTAMP DEFAULT NOW(),
          title TEXT, course TEXT, q_type TEXT, content TEXT, tags TEXT
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS usage_log (
          id TEXT PRIMARY KEY,
          question_id TEXT REFERENCES questions(id) ON DELETE CASCADE,
          assembly_id TEXT REFERENCES assemblies(id) ON DELETE CASCADE,
          used_at TIMESTAMP DEFAULT NOW(),
          used_by TEXT
        );
        """))
        db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY,
          email TEXT UNIQUE,
          name TEXT,
          role TEXT CHECK (role IN ('instructor','student','admin')) DEFAULT 'instructor',
          password_hash TEXT
        );
        """))
        db.session.execute(text("""
        DO $$
        BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_fts') THEN
            EXECUTE 'CREATE INDEX idx_questions_fts ON questions USING GIN (to_tsvector(''english'', coalesce(title,'''')||'' ''||coalesce(content,'''')))';
          END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_course') THEN
            EXECUTE 'CREATE INDEX idx_questions_course ON questions(course)';
          END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_qtype') THEN
            EXECUTE 'CREATE INDEX idx_questions_qtype ON questions(q_type)';
          END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname='idx_questions_ext') THEN
            EXECUTE 'CREATE INDEX idx_questions_ext ON questions(ext)';
          END IF;
        END$$;
        """))
        db.session.commit()

bootstrap()

# --------------------------------------------------------------------
# Auth endpoints
# --------------------------------------------------------------------
@app.post("/auth/login")
def login():
    data = request.get_json(force=True) or {}
    email = (data.get("email") or "").strip().lower()
    pw = data.get("password") or ""
    row = db.session.execute(
        text("SELECT id, email, name, role, password_hash FROM users WHERE email=:e"),
        {"e": email}
    ).mappings().first()
    if not row or not row["password_hash"] or not bcrypt.verify(pw, row["password_hash"]):
        return jsonify({"error": "invalid_credentials"}), 401
    payload = {
        "sub": row["id"],
        "email": row["email"],
        "name": row["name"],
        "role": row["role"],
        "iat": int(dt.datetime.utcnow().timestamp())
    }
    tok = jwt.encode(payload, app.config["JWT_SECRET"], algorithm="HS256")
    return jsonify({"token": tok, "user": payload})

@app.get("/auth/whoami")
def whoami():
    return jsonify(current_user() or {"role": "anonymous"})

# --------------------------------------------------------------------
# Health
# --------------------------------------------------------------------
@app.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "details": str(e)}), 500

# --------------------------------------------------------------------
# Questions listing — findability
# --------------------------------------------------------------------
@app.get("/questions")
def get_questions():
    q        = (request.args.get("q") or "").strip()
    qs       = (request.args.get("qs") or "").strip()
    course   = (request.args.get("course") or "").strip()
    q_type   = (request.args.get("q_type") or "").strip()
    ext      = (request.args.get("ext") or "").strip()
    difficulty = (request.args.get("difficulty") or "").strip()
    tags     = (request.args.get("tags") or "").strip()
    used_after  = (request.args.get("used_after") or "").strip()
    used_before = (request.args.get("used_before") or "").strip()
    page = max(1, int(request.args.get("page", 1)))
    size = max(1, min(200, int(request.args.get("size", 50))))

    where = []
    params = {}

    if course: where.append("course = :course"); params["course"] = course
    if q_type: where.append("q_type = :q_type"); params["q_type"] = q_type
    if ext: where.append("ext = :ext"); params["ext"] = ext
    if difficulty: where.append("difficulty = :difficulty"); params["difficulty"] = difficulty
    if used_after:
        where.append("last_used >= :ua"); params["ua"] = used_after
    if used_before:
        where.append("last_used <= :ub"); params["ub"] = used_before
    if q:
        where.append("(LOWER(title) LIKE :q OR LOWER(content) LIKE :q)"); params["q"] = f"%{q.lower()}%"
    if tags:
        tag_list = [t.strip().lower() for t in tags.split(",") if t.strip()]
        if tag_list:
            ands = []
            for i, t in enumerate(tag_list):
                key = f"tag{i}"
                ands.append(f"LOWER(tags) LIKE :{key}")
                params[key] = f"%{t}%"
            where.append("(" + " AND ".join(ands) + ")")

    rank_sql = ""
    if qs:
        where.append("to_tsvector('english', coalesce(title,'')||' '||coalesce(content,'')) @@ plainto_tsquery('english', :qs)")
        params["qs"] = qs
        rank_sql = ", ts_rank(to_tsvector('english', coalesce(title,'')||' '||coalesce(content,'')), plainto_tsquery('english', :qs)) AS rank"

    where_sql = "WHERE " + " AND ".join(where) if where else ""
    order = "ORDER BY rank DESC, COALESCE(last_used, '1900-01-01') DESC" if qs else "ORDER BY COALESCE(last_used, '1900-01-01') DESC"
    offset = (page-1)*size

    rows = db.session.execute(text(f"""
      SELECT id, title, course, q_type, ext, difficulty, tags, times_used, last_used{rank_sql}
      FROM questions
      {where_sql}
      {order}
      LIMIT :lim OFFSET :off
    """), {**params, "lim": size, "off": offset}).mappings().all()

    total = db.session.execute(text(f"SELECT COUNT(*) AS c FROM questions {where_sql}"), params).scalar() or 0
    return jsonify({"items":[dict(r) for r in rows], "page": page, "size": size, "total": total})

# --------------------------------------------------------------------
# Create question (instructor/admin)
# --------------------------------------------------------------------
@app.post("/questions")
@require_role("instructor","admin")
def create_question():
    data = request.get_json(force=True)
    db.session.execute(text("""
      INSERT INTO questions (id, title, course, q_type, content, file_path, ext, tags, difficulty)
      VALUES (:id, :title, :course, :q_type, :content, :file_path, :ext, :tags, :difficulty)
    """), {
      "id": str(uuid.uuid4()),
      "title": data.get("title"),
      "course": data.get("course"),
      "q_type": data.get("q_type"),
      "content": data.get("content"),
      "file_path": data.get("file_path"),
      "ext": data.get("ext"),
      "tags": data.get("tags"),
      "difficulty": data.get("difficulty"),
    })
    db.session.commit()
    return jsonify({"message":"created"}), 201

# --------------------------------------------------------------------
# Upload a solution (instructor/admin)
# --------------------------------------------------------------------
@app.post("/questions/<qid>/solutions")
@require_role("instructor","admin")
def upload_solution(qid):
    data = request.get_json(force=True)
    sid = str(uuid.uuid4())
    db.session.execute(text("""
      INSERT INTO question_solutions (id,question_id,content,file_path,ext,uploaded_by)
      VALUES (:id,:qid,:content,:file_path,:ext,:by)
    """), {
      "id": sid, "qid": qid,
      "content": data.get("content"),
      "file_path": data.get("file_path"),
      "ext": data.get("ext"),
      "by": g.user.get("email") if getattr(g, "user", None) else None
    })
    db.session.commit()
    return jsonify({"id": sid, "message":"solution uploaded"}), 201

# --------------------------------------------------------------------
# Similar questions (fuzzy + persist)
# --------------------------------------------------------------------
@app.get("/questions/<qid>/similar")
def similar_questions(qid):
    anchor = db.session.execute(
        text("SELECT id, COALESCE(content, title) AS text FROM questions WHERE id=:id"),
        {"id":qid}
    ).mappings().first()
    if not anchor:
        return jsonify([])
    pool = db.session.execute(
        text("SELECT id, COALESCE(content, title) AS text FROM questions WHERE id <> :id LIMIT 500"),
        {"id": qid}
    ).mappings().all()

    atext = anchor["text"] or ""
    scored = []
    for r in pool:
        s = fuzz.token_set_ratio(atext, r["text"] or "")
        scored.append((r["id"], float(s)))
    scored.sort(key=lambda x: x[1], reverse=True)
    top = scored[:10]
    for b_id, score in top:
        db.session.execute(text("""
          INSERT INTO question_similarities (a_id,b_id,score)
          VALUES (:a,:b,:s)
          ON CONFLICT (a_id,b_id) DO UPDATE SET score=EXCLUDED.score
        """), {"a": qid, "b": b_id, "s": score})
    db.session.commit()
    ids = [b for b,_ in top] or ['']
    rows = db.session.execute(
        text("SELECT id, title, course, q_type, difficulty FROM questions WHERE id = ANY(:ids)"),
        {"ids": ids}
    ).mappings().all()
    return jsonify([dict(r) for r in rows])

# --------------------------------------------------------------------
# Metrics ingest + recompute calibrated difficulty
# --------------------------------------------------------------------
@app.post("/metrics/ingest")
@require_role("instructor","admin")
def ingest_metrics():
    data = request.get_json(force=True) or {}
    recs = data if isinstance(data, list) else data.get("records") or []
    for r in recs:
        db.session.execute(text("""
          INSERT INTO performance (question_id, cohort, course, avg_score, num_attempts, date)
          VALUES (:qid, :cohort, :course, :avg, :n, :date)
        """), {
          "qid": r.get("question_id"),
          "cohort": r.get("cohort"),
          "course": r.get("course"),
          "avg": float(r.get("avg_score", 0.0)),
          "n": int(r.get("num_attempts", 0)),
          "date": r.get("date") or dt.date.today().isoformat()
        })
    db.session.commit()
    return jsonify({"message":"ingested","count": len(recs)})

@app.post("/metrics/recompute_difficulty")
@require_role("instructor","admin")
def recompute_difficulty():
    rows = db.session.execute(text("""
      SELECT question_id, course, cohort,
             SUM(avg_score * num_attempts) / NULLIF(SUM(num_attempts),0) AS w_avg
      FROM performance
      GROUP BY question_id, course, cohort
    """)).mappings().all()
    now = dt.datetime.utcnow().isoformat()
    inserted = 0
    for r in rows:
        w = r["w_avg"] or 0.0
        if w >= 80: d = "easy"
        elif w >= 60: d = "medium"
        else: d = "hard"
        db.session.execute(text("""
          INSERT INTO calibrated_difficulty (id, question_id, course, cohort, difficulty, method, computed_at)
          VALUES (:id,:qid,:course,:cohort,:d,:m,:t)
          ON CONFLICT (id) DO UPDATE SET difficulty=EXCLUDED.difficulty, computed_at=EXCLUDED.computed_at
        """), {
          "id": str(uuid.uuid4()),
          "qid": r["question_id"],
          "course": r["course"],
          "cohort": r["cohort"],
          "d": d,
          "m": "weighted_avg_score",
          "t": now
        })
        inserted += 1
        db.session.execute(text("UPDATE questions SET difficulty=:d WHERE id=:qid"), {"d": d, "qid": r["question_id"]})
    db.session.commit()
    return jsonify({"updated": inserted})

# --------------------------------------------------------------------
# Auto-build assembly (balanced & recency-aware)
# --------------------------------------------------------------------
@app.post("/assemblies/auto_build")
@require_role("instructor","admin")
def auto_build():
    data = request.get_json(force=True) or {}
    course = data.get("course")
    qty = int(data.get("qty", 10))
    diff_mix = data.get("difficulty_mix") or {"easy":0.3, "medium":0.5, "hard":0.2}
    topics = [t.strip().lower() for t in (data.get("topics") or []) if t.strip()]
    not_used_since = data.get("not_used_since")

    if not course:
        return jsonify({"error":"course is required"}), 400

    asm_id = str(uuid.uuid4())
    db.session.execute(text(
        "INSERT INTO assemblies (id, title, course, created_by) VALUES (:id,:t,:c,:by)"
    ), {
        "id": asm_id,
        "t": data.get("title") or f"Auto {course} {dt.date.today().isoformat()}",
        "c": course,
        "by": (g.user or {}).get("email")
    })

    base_where = ["course = :course"]
    params = {"course": course}

    if topics:
        ors = []
        for i, t in enumerate(topics):
            key = f"t{i}"
            ors.append(f"LOWER(tags) LIKE :{key}")
            params[key] = f"%{t}%"
        base_where.append("(" + " OR ".join(ors) + ")")
    if not_used_since:
        base_where.append("(last_used IS NULL OR last_used < :cut)")
        params["cut"] = not_used_since

    position = 1
    total_added = 0
    for d, frac in diff_mix.items():
        take = max(0, round(qty * float(frac)))
        if take == 0:
            continue
        params_d = dict(params)
        params_d["difficulty"] = d
        params_d["lim"] = take
        sql = f"""
          SELECT id FROM questions
          WHERE {' AND '.join(base_where)} AND (difficulty = :difficulty)
          ORDER BY COALESCE(last_used, '1900-01-01') ASC, COALESCE(times_used, 0) ASC
          LIMIT :lim
        """
        rows = db.session.execute(text(sql), params_d).mappings().all()
        for r in rows:
            db.session.execute(text("""
              INSERT INTO assembly_items (id,assembly_id,question_id,points,position)
              VALUES (:id,:asm,:qid,:p,:pos)
            """), {"id": str(uuid.uuid4()), "asm": asm_id, "qid": r["id"], "p": 1, "pos": position})
            position += 1
            total_added += 1

    db.session.commit()
    return jsonify({"assembly_id": asm_id, "added": total_added})

# --------------------------------------------------------------------
# Export assembly (md|qti) + log usage & bump counters
# --------------------------------------------------------------------
@app.get("/assemblies/<asm_id>/export")
@require_role("instructor","admin")
def export_assembly(asm_id):
    fmt = (request.args.get("fmt") or "md").lower()
    items = db.session.execute(text("""
      SELECT ai.position, ai.points, q.id, q.title, q.content, q.times_used, q.last_used
      FROM assembly_items ai
      JOIN questions q ON q.id = ai.question_id
      WHERE ai.assembly_id = :asm
      ORDER BY ai.position ASC
    """), {"asm": asm_id}).mappings().all()

    if fmt == "md":
        lines = [f"# Assembly {asm_id}", ""]
        for i, r in enumerate(items, 1):
            lines.append(f"## Q{i} ({r['points']} pts) — {r['title']}")
            lines.append("")
            if r["last_used"]:
                lines.append(f"_times_used={r['times_used']}, last_used={r['last_used']}_")
                lines.append("")
            lines.append((r['content'] or "").strip())
            lines.append("")
        body = "\n".join(lines)

        _mark_usage(asm_id, items)
        resp = make_response(body, 200)
        resp.headers["Content-Type"] = "text/markdown; charset=utf-8"
        return resp

    elif fmt == "qti":
        nsmap = {None: "http://www.imsglobal.org/xsd/imsqti_v2p1"}
        assessment_test = etree.Element(
            "assessmentTest",
            attrib={"identifier": f"ASM_{asm_id}", "title": f"Assembly {asm_id}"},
            nsmap=nsmap
        )
        test_part = etree.SubElement(
            assessment_test, "testPart",
            attrib={"identifier":"p1","navigationMode":"linear","submissionMode":"individual"}
        )
        for i, r in enumerate(items, 1):
            item_id = f"Q_{i}"
            item = etree.Element(
                "assessmentItem",
                attrib={"identifier": item_id, "title": r["title"] or f"Question {i}", "timeDependent":"false"}
            )
            etree.SubElement(item, "responseDeclaration", attrib={"identifier":"RESPONSE","cardinality":"single","baseType":"string"})
            ibody = etree.SubElement(item, "itemBody")
            p = etree.SubElement(ibody, "p")
            p.text = (r["content"] or "").strip()
            section = etree.SubElement(test_part, "assessmentSection", attrib={"identifier": f"s{i}", "title": f"Section {i}"})
            section.append(item)

        xml_bytes = etree.tostring(assessment_test, xml_declaration=True, encoding="UTF-8", pretty_print=True)
        _mark_usage(asm_id, items)
        resp = make_response(xml_bytes, 200)
        resp.headers["Content-Type"] = "application/xml"
        resp.headers["Content-Disposition"] = f'attachment; filename="assembly_{asm_id}.qti.xml"'
        return resp

    else:
        return jsonify({"error":"unknown fmt"}), 400

def _mark_usage(asm_id: str, items: List[Dict[str,Any]]):
    qids = [r["id"] for r in items]
    if not qids:
        return
    db.session.execute(text("""
      UPDATE questions SET times_used = COALESCE(times_used,0)+1, last_used = NOW() WHERE id = ANY(:ids)
    """), {"ids": qids})
    for qid in qids:
        db.session.execute(text("""
          INSERT INTO usage_log (id, question_id, assembly_id, used_by)
          VALUES (:id,:qid,:asm,:by)
        """), {"id": str(uuid.uuid4()), "qid": qid, "asm": asm_id, "by": (g.user or {}).get("email")})
    db.session.commit()

# --------------------------------------------------------------------
# Main
# --------------------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
