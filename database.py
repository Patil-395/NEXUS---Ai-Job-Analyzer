from __future__ import annotations

import json
import sqlite3
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from business.plans import Plan, get_plan


PROFILE_ID = "demo_user"


@dataclass(frozen=True)
class Usage:
    month: str
    optimizations: int
    automations: int


@dataclass(frozen=True)
class DashboardAnalytics:
    total_packets: int
    average_match_score: float
    best_match_score: float
    automation_runs: int
    strongest_role: str
    company_breakdown: tuple[tuple[str, int], ...]


def current_month() -> str:
    return datetime.now().strftime("%Y-%m")


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(db_path: Path) -> None:
    with connect(db_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                plan_id TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS usage (
                profile_id TEXT NOT NULL,
                month TEXT NOT NULL,
                optimizations INTEGER NOT NULL DEFAULT 0,
                automations INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (profile_id, month)
            );

            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                role_title TEXT NOT NULL,
                target_company TEXT NOT NULL DEFAULT 'general',
                match_score REAL NOT NULL,
                resume_path TEXT NOT NULL,
                jd_path TEXT NOT NULL,
                optimized_resume_path TEXT NOT NULL,
                cover_letter_path TEXT NOT NULL,
                matched_keywords TEXT NOT NULL,
                missing_keywords TEXT NOT NULL,
                plan_id TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS automation_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                platform TEXT NOT NULL,
                keywords TEXT NOT NULL,
                location TEXT NOT NULL,
                plan_id TEXT NOT NULL,
                search_url TEXT NOT NULL,
                status TEXT NOT NULL,
                note TEXT NOT NULL
            );
            """
        )
        _ensure_column(connection, "analyses", "target_company", "TEXT NOT NULL DEFAULT 'general'")
        connection.execute(
            """
            INSERT OR IGNORE INTO profile (id, name, email, plan_id, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (PROFILE_ID, "Founder Demo", "founder@example.com", "free", datetime.now().isoformat(timespec="seconds")),
        )


def get_profile(db_path: Path) -> sqlite3.Row:
    with connect(db_path) as connection:
        row = connection.execute("SELECT * FROM profile WHERE id = ?", (PROFILE_ID,)).fetchone()
        if row is None:
            init_db(db_path)
            row = connection.execute("SELECT * FROM profile WHERE id = ?", (PROFILE_ID,)).fetchone()
        return row


def set_plan(db_path: Path, plan_id: str) -> None:
    plan = get_plan(plan_id)
    with connect(db_path) as connection:
        connection.execute("UPDATE profile SET plan_id = ? WHERE id = ?", (plan.id, PROFILE_ID))


def get_usage(db_path: Path, month: str | None = None) -> Usage:
    month = month or current_month()
    with connect(db_path) as connection:
        row = connection.execute(
            "SELECT * FROM usage WHERE profile_id = ? AND month = ?",
            (PROFILE_ID, month),
        ).fetchone()
        if row is None:
            connection.execute(
                "INSERT INTO usage (profile_id, month, optimizations, automations) VALUES (?, ?, 0, 0)",
                (PROFILE_ID, month),
            )
            return Usage(month=month, optimizations=0, automations=0)
        return Usage(month=row["month"], optimizations=row["optimizations"], automations=row["automations"])


def can_use_optimization(db_path: Path, plan: Plan) -> bool:
    usage = get_usage(db_path)
    return usage.optimizations < plan.optimizations_per_month


def can_use_automation(db_path: Path, plan: Plan) -> bool:
    usage = get_usage(db_path)
    return usage.automations < plan.automations_per_month


def increment_usage(db_path: Path, field: str) -> None:
    if field not in {"optimizations", "automations"}:
        raise ValueError(f"Unsupported usage field: {field}")
    month = current_month()
    with connect(db_path) as connection:
        connection.execute(
            "INSERT OR IGNORE INTO usage (profile_id, month, optimizations, automations) VALUES (?, ?, 0, 0)",
            (PROFILE_ID, month),
        )
        connection.execute(
            f"UPDATE usage SET {field} = {field} + 1 WHERE profile_id = ? AND month = ?",
            (PROFILE_ID, month),
        )


def save_analysis(db_path: Path, payload: dict[str, Any]) -> int:
    with connect(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO analyses (
                created_at, role_title, target_company, match_score, resume_path, jd_path,
                optimized_resume_path, cover_letter_path, matched_keywords,
                missing_keywords, plan_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                payload["role_title"],
                payload.get("target_company", "general"),
                payload["match_score"],
                payload["resume_path"],
                payload["jd_path"],
                payload["optimized_resume_path"],
                payload["cover_letter_path"],
                json.dumps(payload["matched_keywords"]),
                json.dumps(payload["missing_keywords"]),
                payload["plan_id"],
            ),
        )
        return int(cursor.lastrowid)


def get_recent_analyses(db_path: Path, limit: int = 6) -> list[sqlite3.Row]:
    with connect(db_path) as connection:
        return list(
            connection.execute(
                "SELECT * FROM analyses ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        )


def get_analysis(db_path: Path, analysis_id: int) -> sqlite3.Row | None:
    with connect(db_path) as connection:
        return connection.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()


def decode_keywords(row: sqlite3.Row, field: str) -> list[str]:
    return list(json.loads(row[field]))


def save_automation_run(db_path: Path, payload: dict[str, Any]) -> int:
    with connect(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO automation_runs (
                created_at, platform, keywords, location, plan_id, search_url, status, note
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                payload["platform"],
                payload["keywords"],
                payload["location"],
                payload["plan_id"],
                payload["search_url"],
                payload["status"],
                payload["note"],
            ),
        )
        return int(cursor.lastrowid)


def get_recent_automation_runs(db_path: Path, limit: int = 8) -> list[sqlite3.Row]:
    with connect(db_path) as connection:
        return list(
            connection.execute(
                "SELECT * FROM automation_runs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        )


def get_dashboard_analytics(db_path: Path) -> DashboardAnalytics:
    with connect(db_path) as connection:
        analysis_rows = connection.execute(
            "SELECT role_title, target_company, match_score FROM analyses ORDER BY id DESC"
        ).fetchall()
        automation_count = connection.execute("SELECT COUNT(*) AS count FROM automation_runs").fetchone()["count"]

    if not analysis_rows:
        return DashboardAnalytics(
            total_packets=0,
            average_match_score=0.0,
            best_match_score=0.0,
            automation_runs=automation_count,
            strongest_role="No packets yet",
            company_breakdown=(),
        )

    total = len(analysis_rows)
    scores = [float(row["match_score"]) for row in analysis_rows]
    best_row = max(analysis_rows, key=lambda row: float(row["match_score"]))
    companies = Counter(row["target_company"] or "general" for row in analysis_rows)
    return DashboardAnalytics(
        total_packets=total,
        average_match_score=sum(scores) / total,
        best_match_score=max(scores),
        automation_runs=automation_count,
        strongest_role=best_row["role_title"],
        company_breakdown=tuple(companies.most_common(6)),
    )


def _ensure_column(connection: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    existing_columns = {
        row["name"]
        for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
    }
    if column not in existing_columns:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
