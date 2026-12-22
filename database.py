import json
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        url = URL.create(
            "mysql+mysqlconnector",
            username=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT")),
            database=os.getenv("DB_NAME"),
        )
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine


def test_connection():
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Connected to MySQL successfully."
    except Exception as e:
        return False, str(e)


def init_db():
    """Create all tables from sql/schema.sql."""
    with open(os.path.join("sql", "schema.sql"), encoding="utf-8") as f:
        statements = [s.strip() for s in f.read().split(";") if s.strip()]
    with get_engine().begin() as conn:
        for s in statements:
            conn.execute(text(s))


def _user_id(conn) -> int:
    row = conn.execute(text("SELECT id FROM users ORDER BY id LIMIT 1")).first()
    if row:
        return row[0]
    return conn.execute(text("INSERT INTO users (name) VALUES ('default')")).lastrowid


# ---------- resumes ----------
def save_resume(filename, file_path, resume_text, skills) -> int:
    data = {"f": filename, "p": file_path, "t": resume_text,
            "s": json.dumps(skills, default=str)}
    with get_engine().begin() as conn:
        data["u"] = _user_id(conn)
        row = conn.execute(
            text("SELECT id FROM resumes WHERE user_id=:u AND filename=:f "
                 "ORDER BY id DESC LIMIT 1"), data).first()
        if row:
            data["id"] = row[0]
            conn.execute(
                text("UPDATE resumes SET file_path=:p, resume_text=:t, "
                     "skills_json=:s WHERE id=:id"), data)
            return row[0]
        return conn.execute(
            text("INSERT INTO resumes (user_id, filename, file_path, resume_text, skills_json) "
                 "VALUES (:u, :f, :p, :t, :s)"), data).lastrowid


def list_resumes() -> list[dict]:
    with get_engine().connect() as conn:
        rows = conn.execute(
            text("SELECT id, filename, created_at FROM resumes ORDER BY id DESC")
        ).mappings().all()
    return [dict(r) for r in rows]


def get_resume(resume_id: int):
    with get_engine().connect() as conn:
        r = conn.execute(
            text("SELECT id, filename, resume_text, skills_json FROM resumes WHERE id=:i"),
            {"i": resume_id}).mappings().first()
    if not r:
        return None
    return {"id": r["id"], "filename": r["filename"], "text": r["resume_text"],
            "skills": json.loads(r["skills_json"] or "[]")}


def latest_resume_id():
    with get_engine().connect() as conn:
        row = conn.execute(text("SELECT id FROM resumes ORDER BY id DESC LIMIT 1")).first()
    return row[0] if row else None


# ---------- jobs ----------
def save_job(title, jd_text, skills) -> int:
    data = {"title": title, "t": jd_text, "s": json.dumps(skills, default=str)}
    with get_engine().begin() as conn:
        data["u"] = _user_id(conn)
        row = conn.execute(
            text("SELECT id FROM jobs WHERE user_id=:u AND jd_text=:t "
                 "ORDER BY id DESC LIMIT 1"), data).first()
        if row:
            data["id"] = row[0]
            conn.execute(
                text("UPDATE jobs SET title=:title, skills_json=:s WHERE id=:id"), data)
            return row[0]
        return conn.execute(
            text("INSERT INTO jobs (user_id, title, jd_text, skills_json) "
                 "VALUES (:u, :title, :t, :s)"), data).lastrowid


def list_jobs() -> list[dict]:
    with get_engine().connect() as conn:
        rows = conn.execute(
            text("SELECT id, title, created_at FROM jobs ORDER BY id DESC")
        ).mappings().all()
    return [dict(r) for r in rows]


def get_job(job_id: int):
    with get_engine().connect() as conn:
        r = conn.execute(
            text("SELECT id, title, jd_text, skills_json FROM jobs WHERE id=:i"),
            {"i": job_id}).mappings().first()
    if not r:
        return None
    return {"id": r["id"], "title": r["title"] or "", "jd_text": r["jd_text"],
            "skills": json.loads(r["skills_json"] or "[]")}


def latest_job_id():
    with get_engine().connect() as conn:
        row = conn.execute(text("SELECT id FROM jobs ORDER BY id DESC LIMIT 1")).first()
    return row[0] if row else None


# ---------- roadmaps ----------
def save_roadmap(job_id, resume_id, hours, roadmap: dict) -> int:
    with get_engine().begin() as conn:
        uid = _user_id(conn)
        return conn.execute(
            text("INSERT INTO roadmaps (user_id, job_id, resume_id, hours_per_week, roadmap_json) "
                 "VALUES (:u, :j, :r, :h, :rm)"),
            {"u": uid, "j": job_id, "r": resume_id, "h": hours,
             "rm": json.dumps(roadmap)}).lastrowid


def get_latest_roadmap(job_id):
    if not job_id:
        return None
    with get_engine().connect() as conn:
        row = conn.execute(
            text("SELECT roadmap_json FROM roadmaps WHERE job_id=:j ORDER BY id DESC LIMIT 1"),
            {"j": job_id}).first()
    return json.loads(row[0]) if row else None

# ---------- interviews ----------
def create_session(job_id, resume_id) -> int:
    with get_engine().begin() as conn:
        uid = _user_id(conn)
        return conn.execute(
            text("INSERT INTO interview_sessions (user_id, job_id, resume_id) "
                 "VALUES (:u, :j, :r)"),
            {"u": uid, "j": job_id, "r": resume_id}).lastrowid


def save_answer(session_id, q_index, q: dict, audio_path=None, transcript=None):
    data = {
        "s": session_id, "i": q_index, "skill": q.get("skill"),
        "d": q.get("difficulty"), "t": q.get("type"), "q": q.get("question"),
        "k": q.get("key_points", ""), "a": audio_path, "tr": transcript or None,
    }
    with get_engine().begin() as conn:
        row = conn.execute(
            text("SELECT id FROM interview_answers WHERE session_id=:s AND q_index=:i"),
            data).first()
        if row:
            data["id"] = row[0]
            conn.execute(
                text("UPDATE interview_answers SET "
                     "audio_path=COALESCE(:a, audio_path), "
                     "transcript=COALESCE(:tr, transcript) WHERE id=:id"), data)
        else:
            conn.execute(
                text("INSERT INTO interview_answers "
                     "(session_id, q_index, skill, difficulty, q_type, question, "
                     "key_points, audio_path, transcript) "
                     "VALUES (:s, :i, :skill, :d, :t, :q, :k, :a, :tr)"), data)


def get_answers(session_id) -> dict:
    with get_engine().connect() as conn:
        rows = conn.execute(
            text("SELECT q_index, audio_path, transcript, score, feedback_json "
                 "FROM interview_answers WHERE session_id=:s"),
            {"s": session_id}).mappings().all()
    return {r["q_index"]: dict(r) for r in rows}


def save_evaluation(session_id, q_index, score, feedback: dict):
    with get_engine().begin() as conn:
        conn.execute(
            text("UPDATE interview_answers SET score=:sc, feedback_json=:fb "
                 "WHERE session_id=:s AND q_index=:i"),
            {"sc": score, "fb": json.dumps(feedback), "s": session_id, "i": q_index})