import sqlite3
from pathlib import Path
from .config import settings

def connect():
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(settings.database_path, timeout=20)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS domains (
            chat_id INTEGER NOT NULL, domain TEXT NOT NULL, token TEXT NOT NULL,
            verified INTEGER NOT NULL DEFAULT 0, updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(chat_id, domain))""")
        db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, chat_id INTEGER NOT NULL, domain TEXT NOT NULL,
            status TEXT NOT NULL, report TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")

def save_challenge(chat_id: int, domain: str, token: str):
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO domains(chat_id,domain,token,verified) VALUES(?,?,?,0)",
                   (chat_id, domain, token))

def get_domain(chat_id: int, domain: str):
    with connect() as db:
        row = db.execute("SELECT * FROM domains WHERE chat_id=? AND domain=?", (chat_id, domain)).fetchone()
        return dict(row) if row else None

def mark_verified(chat_id: int, domain: str):
    with connect() as db:
        db.execute("UPDATE domains SET verified=1, updated_at=CURRENT_TIMESTAMP WHERE chat_id=? AND domain=?",
                   (chat_id, domain))

def create_job(job_id: str, chat_id: int, domain: str):
    with connect() as db:
        db.execute("INSERT INTO jobs(id,chat_id,domain,status) VALUES(?,?,?,'running')", (job_id, chat_id, domain))

def finish_job(job_id: str, status: str, report: str):
    with connect() as db:
        db.execute("UPDATE jobs SET status=?, report=? WHERE id=?", (status, report[:3500], job_id))

def latest_job(chat_id: int):
    with connect() as db:
        row = db.execute("SELECT * FROM jobs WHERE chat_id=? ORDER BY created_at DESC LIMIT 1", (chat_id,)).fetchone()
        return dict(row) if row else None

def active_jobs():
    with connect() as db:
        return db.execute("SELECT COUNT(*) FROM jobs WHERE status='running'").fetchone()[0]


def mark_interrupted_jobs():
    """Close jobs left running by a stopped or crashed bot process."""
    with connect() as db:
        db.execute(
            "UPDATE jobs SET status='interrupted', "
            "report='توقف البوت قبل تسجيل نتيجة المهمة؛ لم يكتمل الاختبار.' "
            "WHERE status='running'"
        )
