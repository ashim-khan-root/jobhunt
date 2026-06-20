"""SQLite database operations for JobHunt AI Agent System."""

import sqlite3
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE.parent / "data" / "jobhunt.db"


CANONICAL_STATES = [
    "evaluated", "applied", "responded", "interview", "offer", "rejected", "discarded", "skip"
]


def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS profile (
        id TEXT PRIMARY KEY,
        name TEXT,
        email TEXT,
        phone TEXT,
        location TEXT,
        headline TEXT,
        summary TEXT,
        skills TEXT,
        experience TEXT,
        education TEXT,
        certifications TEXT,
        preferences TEXT,
        resume_path TEXT,
        updated_at TEXT
    );

    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        company TEXT NOT NULL,
        location TEXT,
        remote INTEGER DEFAULT 0,
        salary_min REAL,
        salary_max REAL,
        url TEXT,
        source TEXT,
        posted_date TEXT,
        description TEXT,
        requirements TEXT,
        scraped_at TEXT,
        evaluated INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS evaluations (
        id TEXT PRIMARY KEY,
        job_id TEXT NOT NULL,
        role_fit REAL,
        skills_match REAL,
        compensation REAL,
        company_stability REAL,
        growth_potential REAL,
        location_score REAL,
        culture_fit REAL,
        urgency REAL,
        composite_score REAL,
        reasoning TEXT,
        recommendation TEXT,
        auto_rejected INTEGER DEFAULT 0,
        created_at TEXT,
        FOREIGN KEY (job_id) REFERENCES jobs(id)
    );

    CREATE TABLE IF NOT EXISTS applications (
        id TEXT PRIMARY KEY,
        job_id TEXT NOT NULL,
        resume_version TEXT,
        cover_letter_path TEXT,
        status TEXT DEFAULT 'draft',
        answers TEXT,
        submitted_at TEXT,
        followup_date TEXT,
        notes TEXT,
        created_at TEXT,
        FOREIGN KEY (job_id) REFERENCES jobs(id)
    );

    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        date TEXT,
        agent TEXT,
        duration_min INTEGER,
        rating INTEGER,
        notes TEXT,
        tags TEXT,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS messages (
        id TEXT PRIMARY KEY,
        type TEXT,
        to_name TEXT,
        to_company TEXT,
        content TEXT,
        status TEXT DEFAULT 'draft',
        sent_at TEXT,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS interviews (
        id TEXT PRIMARY KEY,
        job_id TEXT,
        company TEXT,
        role TEXT,
        date TEXT,
        type TEXT,
        questions TEXT,
        feedback TEXT,
        score INTEGER,
        created_at TEXT,
        FOREIGN KEY (job_id) REFERENCES jobs(id)
    );

    CREATE TABLE IF NOT EXISTS daily_log (
        id TEXT PRIMARY KEY,
        date TEXT UNIQUE,
        tasks TEXT,
        summary TEXT,
        wins TEXT,
        created_at TEXT
    );
    """)
    conn.commit()
    conn.close()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _uuid():
    return str(uuid.uuid4())[:8]


# --- Profile ---
def save_profile(data: dict):
    conn = get_conn()
    conn.execute("""
        INSERT OR REPLACE INTO profile (id, name, email, phone, location, headline,
            summary, skills, experience, education, certifications, preferences,
            resume_path, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("id", _uuid()), data.get("name"), data.get("email"),
        data.get("phone"), data.get("location"), data.get("headline"),
        data.get("summary"), json.dumps(data.get("skills", [])),
        json.dumps(data.get("experience", [])),
        json.dumps(data.get("education", [])),
        json.dumps(data.get("certifications", [])),
        json.dumps(data.get("preferences", {})),
        data.get("resume_path"), _now()
    ))
    conn.commit()
    conn.close()


def get_profile():
    conn = get_conn()
    row = conn.execute("SELECT * FROM profile ORDER BY updated_at DESC LIMIT 1").fetchone()
    conn.close()
    if row:
        d = dict(row)
        for k in ("skills", "experience", "education", "certifications", "preferences"):
            if d.get(k):
                d[k] = json.loads(d[k])
        return d
    return None


# --- Jobs ---
def save_job(data: dict):
    conn = get_conn()
    conn.execute("""
        INSERT OR REPLACE INTO jobs (id, title, company, location, remote,
            salary_min, salary_max, url, source, posted_date, description,
            requirements, scraped_at, evaluated)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("id", _uuid()), data.get("title"), data.get("company"),
        data.get("location"), 1 if data.get("remote") else 0,
        data.get("salary_min"), data.get("salary_max"),
        data.get("url"), data.get("source"), data.get("posted_date"),
        data.get("description"), json.dumps(data.get("requirements", [])),
        data.get("scraped_at", _now()), 0
    ))
    conn.commit()
    conn.close()


def save_jobs(jobs: list):
    for j in jobs:
        save_job(j)


def get_jobs(limit=50, evaluated=False):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM jobs WHERE evaluated = ? ORDER BY scraped_at DESC LIMIT ?",
        (1 if evaluated else 0, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_job_by_id(job_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def mark_job_evaluated(job_id):
    conn = get_conn()
    conn.execute("UPDATE jobs SET evaluated = 1 WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()


# --- Evaluations ---
def save_evaluation(data: dict):
    conn = get_conn()
    conn.execute("""
        INSERT INTO evaluations (id, job_id, role_fit, skills_match, compensation,
            company_stability, growth_potential, location_score, culture_fit,
            urgency, composite_score, reasoning, recommendation, auto_rejected, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("id", _uuid()), data.get("job_id"),
        data.get("scores", {}).get("role_fit", 0),
        data.get("scores", {}).get("skills_match", 0),
        data.get("scores", {}).get("compensation", 0),
        data.get("scores", {}).get("company_stability", 0),
        data.get("scores", {}).get("growth", 0),
        data.get("scores", {}).get("location", 0),
        data.get("scores", {}).get("culture", 0),
        data.get("scores", {}).get("urgency", 0),
        data.get("composite_score", 0),
        data.get("reasoning", ""),
        data.get("recommendation", "maybe"),
        1 if data.get("auto_rejected") else 0,
        _now()
    ))
    conn.commit()
    conn.close()
    mark_job_evaluated(data.get("job_id"))


def get_top_evaluations(limit=10):
    conn = get_conn()
    rows = conn.execute("""
        SELECT e.*, j.title, j.company, j.location, j.url, j.salary_min, j.salary_max
        FROM evaluations e JOIN jobs j ON e.job_id = j.id
        WHERE e.auto_rejected = 0
        ORDER BY e.composite_score DESC LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- Applications ---
def save_application(data: dict):
    conn = get_conn()
    conn.execute("""
        INSERT OR REPLACE INTO applications (id, job_id, resume_version,
            cover_letter_path, status, answers, submitted_at, followup_date,
            notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("id", _uuid()), data.get("job_id"),
        data.get("resume_version"), data.get("cover_letter_path"),
        data.get("status", "draft"),
        json.dumps(data.get("answers", {})),
        data.get("submitted_at"), data.get("followup_date"),
        data.get("notes"), _now()
    ))
    conn.commit()
    conn.close()


def get_applications(status=None, limit=50):
    conn = get_conn()
    if status:
        rows = conn.execute(
            "SELECT * FROM applications WHERE status = ? ORDER BY created_at DESC LIMIT ?",
            (status, limit)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM applications ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_application_status(app_id, status):
    conn = get_conn()
    conn.execute("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))
    conn.commit()
    conn.close()


# --- Sessions ---
def save_session(data: dict):
    conn = get_conn()
    conn.execute("""
        INSERT INTO sessions (id, date, agent, duration_min, rating, notes, tags, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("id", _uuid()), data.get("date", _now()),
        data.get("agent", ""), data.get("duration_min", 0),
        data.get("rating", 0), data.get("notes", ""),
        json.dumps(data.get("tags", [])), _now()
    ))
    conn.commit()
    conn.close()


def get_sessions(limit=10):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM sessions ORDER BY created_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- Messages ---
def save_message(data: dict):
    conn = get_conn()
    conn.execute("""
        INSERT INTO messages (id, type, to_name, to_company, content, status,
            sent_at, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("id", _uuid()), data.get("type", "linkedin"),
        data.get("to_name"), data.get("to_company"),
        data.get("content"), data.get("status", "draft"),
        data.get("sent_at"), _now()
    ))
    conn.commit()
    conn.close()


# --- Interviews ---
def save_interview(data: dict):
    conn = get_conn()
    conn.execute("""
        INSERT INTO interviews (id, job_id, company, role, date, type,
            questions, feedback, score, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("id", _uuid()), data.get("job_id"),
        data.get("company"), data.get("role"),
        data.get("date"), data.get("type", "behavioral"),
        json.dumps(data.get("questions", [])),
        data.get("feedback", ""), data.get("score", 0), _now()
    ))
    conn.commit()
    conn.close()


# --- Daily Log ---
def save_daily_log(date_str, tasks=None, summary="", wins=""):
    conn = get_conn()
    conn.execute("""
        INSERT OR REPLACE INTO daily_log (id, date, tasks, summary, wins, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (_uuid(), date_str, json.dumps(tasks or []), summary, wins, _now()))
    conn.commit()
    conn.close()


def get_daily_log(date_str):
    conn = get_conn()
    row = conn.execute("SELECT * FROM daily_log WHERE date = ?", (date_str,)).fetchone()
    conn.close()
    return dict(row) if row else None


# --- Stats ---
def get_stats():
    conn = get_conn()
    stats = {}
    stats["total_jobs"] = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    stats["evaluated_jobs"] = conn.execute("SELECT COUNT(*) FROM jobs WHERE evaluated=1").fetchone()[0]
    stats["applications"] = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
    stats["submitted"] = conn.execute("SELECT COUNT(*) FROM applications WHERE status='submitted'").fetchone()[0]
    stats["interviews"] = conn.execute("SELECT COUNT(*) FROM applications WHERE status='interview'").fetchone()[0]
    stats["offers"] = conn.execute("SELECT COUNT(*) FROM applications WHERE status='offer'").fetchone()[0]
    stats["rejected"] = conn.execute("SELECT COUNT(*) FROM applications WHERE status='rejected'").fetchone()[0]
    stats["avg_score"] = conn.execute("SELECT COALESCE(AVG(composite_score),0) FROM evaluations").fetchone()[0]
    conn.close()
    return stats


init_db()
