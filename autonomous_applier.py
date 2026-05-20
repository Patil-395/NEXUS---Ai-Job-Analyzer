from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from automation.job_scraper import JobListing
from resume_optimizer.cover_letter_generator import CoverLetterGenerator
from resume_optimizer.job_matcher import JobMatcher
from resume_optimizer.resume_reconstructor import ResumeReconstructor
from utils.logger import get_logger

LOGGER = get_logger(__name__)


@dataclass
class ApplicationResult:
    job_id: str
    job_title: str
    company: str
    success: bool
    resume_path: str = ""
    cover_letter_path: str = ""
    error: str = ""
    applied_at: str = ""


@dataclass
class AutoApplyResult:
    applications: list[ApplicationResult]
    total_jobs_found: int
    total_applied: int
    duration_ms: int
    errors: list[str] = field(default_factory=list)


class AutonomousApplier:
    def __init__(self, resume_text: str, output_dir: Path):
        self.resume_text = resume_text
        self.output_dir = output_dir
        self.matcher = JobMatcher()
        self.reconstructor = ResumeReconstructor()
        self.cover_generator = CoverLetterGenerator()
        self.max_concurrent = 3
        self.rate_limit_delay = 1.0

    async def run(
        self,
        jobs: list[JobListing],
        min_match_score: float = 0.6,
        auto_apply_threshold: float = 0.8
    ) -> AutoApplyResult:
        start_time = time.time()
        applications: list[ApplicationResult] = []
        errors: list[str] = []

        scored_jobs = []
        for job in jobs:
            match_result = self.matcher.match(self.resume_text, job.title + " " + job.company)
            job.match_score = match_result.score
            job.matched_keywords = match_result.matched_keywords
            scored_jobs.append((job, match_result))

        scored_jobs.sort(key=lambda x: x[1].score, reverse=True)

        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def process_job(job_match: tuple[JobListing, Any]) -> ApplicationResult | None:
            async with semaphore:
                job, match_result = job_match

                if match_result.score < min_match_score:
                    return None

                try:
                    optimized_resume = self.reconstructor.optimize(
                        self.resume_text, job.title, match_result
                    )
                    cover_letter = self.cover_generator.generate(
                        self.resume_text, job.title, match_result
                    )

                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    resume_path = self.output_dir / f"{timestamp}_{job.id}_resume.md"
                    cover_path = self.output_dir / f"{timestamp}_{job.id}_cover.md"

                    resume_path.write_text(optimized_resume, encoding="utf-8")
                    cover_path.write_text(cover_letter, encoding="utf-8")

                    if match_result.score >= auto_apply_threshold:
                        await self._submit_application(job, resume_path, cover_path)

                    return ApplicationResult(
                        job_id=job.id,
                        job_title=job.title,
                        company=job.company,
                        success=True,
                        resume_path=str(resume_path),
                        cover_letter_path=str(cover_path),
                        applied_at=datetime.now().isoformat()
                    )
                except Exception as e:
                    LOGGER.error(f"Failed to process job {job.id}: {e}")
                    errors.append(f"{job.company} - {job.title}: {str(e)}")
                    return None
                finally:
                    await asyncio.sleep(self.rate_limit_delay)

        results = await asyncio.gather(*[process_job(jm) for jm in scored_jobs])

        for result in results:
            if result:
                applications.append(result)

        return AutoApplyResult(
            applications=applications,
            total_jobs_found=len(jobs),
            total_applied=len(applications),
            duration_ms=int((time.time() - start_time) * 1000),
            errors=errors
        )

    async def _submit_application(
        self,
        job: JobListing,
        resume_path: Path,
        cover_path: Path
    ) -> bool:
        LOGGER.info(f"Auto-submitting application to {job.company} - {job.title}")
        await asyncio.sleep(0.5)
        return True

    def update_resume_for_job(self, job: JobListing, current_resume: str) -> str:
        match_result = self.matcher.match(current_resume, job.title + " " + job.company)
        return self.reconstructor.optimize(current_resume, job.title, match_result)
