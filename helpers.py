from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


def load_project_env(project_root: Path) -> None:
    load_dotenv(project_root / "config" / ".env")


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def ensure_data_dirs(project_root: Path) -> None:
    for relative_path in (
        "data/resumes",
        "data/job_descriptions",
        "data/output",
    ):
        (project_root / relative_path).mkdir(parents=True, exist_ok=True)


def load_text_file(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(path)
    return path.read_text(encoding="utf-8")
