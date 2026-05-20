from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import sqlite3


@dataclass
class TrackedJob:
    job_id: str
    title: str
    company: str
    url: str
    status: str = "found"
    match_score: float = 0.0
    applied_at: str = ""
    updated_resume: str = ""
    cover_letter: str = ""
    notes: str = ""


class JobTracker:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS tracked_jobs (
                job_id TEXT PRIMARY KEY,
                title TEXT,
                company TEXT,
                url TEXT,
                status TEXT,
                match_score REAL,
                applied_at TEXT,
                updated_resume TEXT,
                cover_letter TEXT,
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS application_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT,
                action TEXT,
                timestamp TEXT
            );
        """)
        conn.commit()
        conn.close()

    def add_job(self, job: TrackedJob) -> None:
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            """INSERT OR REPLACE INTO tracked_jobs VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (job.job_id, job.title, job.company, job.url, job.status,
             job.match_score, job.applied_at, job.updated_resume, job.cover_letter, job.notes)
        )
        conn.commit()
        conn.close()

    def get_all_jobs(self, status: str | None = None) -> list[TrackedJob]:
        conn = sqlite3.connect(self.db_path)
        if status:
            rows = conn.execute("SELECT * FROM tracked_jobs WHERE status = ?", (status,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM tracked_jobs").fetchall()
        conn.close()
        return [TrackedJob(*row) for row in rows]

    def update_status(self, job_id: str, status: str) -> None:
        conn = sqlite3.connect(self.db_path)
        conn.execute("UPDATE tracked_jobs SET status = ? WHERE job_id = ?", (status, job_id))
        conn.execute("INSERT INTO application_history (job_id, action, timestamp) VALUES (?,?,?)",
                     (job_id, status, datetime.now().isoformat()))
        conn.commit()
        conn.close()

    def get_stats(self) -> dict[str, int]:
        conn = sqlite3.connect(self.db_path)
        stats = {
            "total": conn.execute("SELECT COUNT(*) FROM tracked_jobs").fetchone()[0],
            "applied": conn.execute("SELECT COUNT(*) FROM tracked_jobs WHERE status = 'applied'").fetchone()[0],
            "interview": conn.execute("SELECT COUNT(*) FROM tracked_jobs WHERE status = 'interview'").fetchone()[0],
            "rejected": conn.execute("SELECT COUNT(*) FROM tracked_jobs WHERE status = 'rejected'").fetchone()[0],
            "pending": conn.execute("SELECT COUNT(*) FROM tracked_jobs WHERE status = 'pending'").fetchone()[0],
        }
        conn.close()
        return stats
