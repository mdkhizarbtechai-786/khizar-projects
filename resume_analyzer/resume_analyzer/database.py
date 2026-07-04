"""
database.py
Data layer for the app. Uses SQLite (stdlib, zero setup) for local/dev use.

The schema is written in plain, portable SQL so switching to MySQL later
is a small change: swap this module's connection function to use
PyMySQL/mysqlclient instead of sqlite3, and adjust the AUTOINCREMENT ->
AUTO_INCREMENT keyword (noted below). Nothing else in the app needs to
change since all queries go through get_db() / execute helpers here.
"""

import sqlite3
import json
from datetime import datetime
from contextlib import contextmanager

DB_PATH = "resume_analyzer.db"

# --- SQLite version (default) ----------------------------------------------
SCHEMA_SQLITE = """
CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    candidate_email TEXT,
    candidate_phone TEXT,
    resume_text TEXT,
    job_description TEXT,
    skills_json TEXT,
    education_json TEXT,
    experience_years INTEGER,
    ats_score REAL,
    matched_skills_json TEXT,
    missing_skills_json TEXT,
    recommended_roles_json TEXT,
    created_at TEXT NOT NULL
);
"""

# --- MySQL equivalent, for reference when you migrate -----------------------
# CREATE TABLE IF NOT EXISTS analyses (
#     id INT AUTO_INCREMENT PRIMARY KEY,
#     filename VARCHAR(255) NOT NULL,
#     candidate_email VARCHAR(255),
#     candidate_phone VARCHAR(50),
#     resume_text LONGTEXT,
#     job_description LONGTEXT,
#     skills_json JSON,
#     education_json JSON,
#     experience_years INT,
#     ats_score FLOAT,
#     matched_skills_json JSON,
#     missing_skills_json JSON,
#     recommended_roles_json JSON,
#     created_at DATETIME NOT NULL
# ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute(SCHEMA_SQLITE)


def save_analysis(record):
    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO analyses (
                filename, candidate_email, candidate_phone, resume_text,
                job_description, skills_json, education_json,
                experience_years, ats_score, matched_skills_json,
                missing_skills_json, recommended_roles_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["filename"],
                record.get("email"),
                record.get("phone"),
                record.get("resume_text"),
                record.get("job_description"),
                json.dumps(record.get("skills_by_category", {})),
                json.dumps(record.get("education", [])),
                record.get("experience_years"),
                record.get("ats_score"),
                json.dumps(record.get("matched_skills", [])),
                json.dumps(record.get("missing_skills", [])),
                json.dumps(record.get("recommended_roles", [])),
                datetime.utcnow().isoformat(),
            ),
        )
        return cursor.lastrowid


def get_analysis(analysis_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM analyses WHERE id = ?", (analysis_id,)
        ).fetchone()
        return dict(row) if row else None


def get_recent_analyses(limit=10):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, filename, candidate_email, ats_score, created_at "
            "FROM analyses ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
