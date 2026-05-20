from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from linkedin_bot.linkedin_login import LinkedInLogin
from linkedin_bot.linkedin_automation import LinkedInAutomation, LinkedInSearchCriteria
from naukri_bot.naukri_login import NaukriLogin
from naukri_bot.naukri_automation import NaukriAutomation, NaukriSearchCriteria
from resume_optimizer.cover_letter_generator import CoverLetterGenerator
from resume_optimizer.job_matcher import JobMatcher
from resume_optimizer.resume_parser import ResumeParser
from resume_optimizer.resume_reconstructor import ResumeReconstructor
from utils.helpers import ensure_data_dirs, load_project_env, load_text_file
from utils.logger import get_logger


LOGGER = get_logger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parent


def optimize_resume(resume_path: Path, job_description_path: Path) -> None:
    ensure_data_dirs(PROJECT_ROOT)

    parser = ResumeParser()
    matcher = JobMatcher()
    reconstructor = ResumeReconstructor()
    cover_letter_generator = CoverLetterGenerator()

    resume_text = parser.parse(resume_path)
    job_description = load_text_file(job_description_path)

    match_result = matcher.match(resume_text, job_description)
    optimized_resume = reconstructor.optimize(
        resume_text=resume_text,
        job_description=job_description,
        match_result=match_result,
    )
    cover_letter = cover_letter_generator.generate(
        resume_text=resume_text,
        job_description=job_description,
        match_result=match_result,
    )

    output_dir = PROJECT_ROOT / "data" / "output"
    resume_output = output_dir / f"{resume_path.stem}_optimized.md"
    cover_letter_output = output_dir / f"{resume_path.stem}_cover_letter.md"

    resume_output.write_text(optimized_resume, encoding="utf-8")
    cover_letter_output.write_text(cover_letter, encoding="utf-8")

    LOGGER.info("Match score: %.2f%%", match_result.score * 100)
    LOGGER.info("Optimized resume saved to %s", resume_output)
    LOGGER.info("Cover letter saved to %s", cover_letter_output)


async def run_linkedin(keywords: str, location: str, max_apps: int, visible: bool) -> None:
    login = LinkedInLogin()
    email, password = login.credentials()
    criteria = LinkedInSearchCriteria(keywords=keywords, location=location, max_applications=max_apps)
    async with LinkedInAutomation(email, password, headless=not visible) as bot:
        results = await bot.apply_to_jobs(criteria)
        for r in results:
            status = "SUCCESS" if r.success else "MANUAL"
            LOGGER.info("%s: %s at %s", status, r.job_title, r.company)


async def run_naukri(keywords: str, location: str, max_apps: int, visible: bool) -> None:
    login = NaukriLogin()
    email, password = login.credentials()
    criteria = NaukriSearchCriteria(keywords=keywords, location=location, max_applications=max_apps)
    async with NaukriAutomation(email, password, headless=not visible) as bot:
        results = await bot.apply_to_jobs(criteria)
        for r in results:
            status = "SUCCESS" if r.success else "MANUAL"
            LOGGER.info("%s: %s at %s", status, r.job_title, r.company)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Job Analyzer automation toolkit")
    subparsers = parser.add_subparsers(dest="command", required=True)

    optimize = subparsers.add_parser("optimize", help="Optimize a resume for a job description")
    optimize.add_argument("--resume", required=True, type=Path, help="Path to resume PDF, DOCX, or TXT")
    optimize.add_argument("--jd", required=True, type=Path, help="Path to job description TXT/MD file")

    web = subparsers.add_parser("web", help="Run the local SaaS web app")
    web.add_argument("--host", default="127.0.0.1", help="Host to bind")
    web.add_argument("--port", default=5000, type=int, help="Port to bind")
    web.add_argument("--debug", action="store_true", help="Enable Flask debug mode")

    linkedin = subparsers.add_parser("linkedin", help="Run LinkedIn automation")
    linkedin.add_argument("--keywords", required=True, help="Job keywords to search")
    linkedin.add_argument("--location", default="", help="Job location")
    linkedin.add_argument("--max", default=10, type=int, help="Max applications")
    linkedin.add_argument("--visible", action="store_true", help="Show browser window")

    naukri = subparsers.add_parser("naukri", help="Run Naukri automation")
    naukri.add_argument("--keywords", required=True, help="Job keywords to search")
    naukri.add_argument("--location", default="", help="Job location")
    naukri.add_argument("--max", default=10, type=int, help="Max applications")
    naukri.add_argument("--visible", action="store_true", help="Show browser window")

    return parser


def main() -> None:
    load_project_env(PROJECT_ROOT)
    args = build_parser().parse_args()

    if args.command == "optimize":
        optimize_resume(args.resume, args.jd)
    elif args.command == "web":
        from app import app as web_app

        web_app.run(host=args.host, port=args.port, debug=args.debug)
    elif args.command == "linkedin":
        asyncio.run(run_linkedin(args.keywords, args.location, args.max, args.visible))
    elif args.command == "naukri":
        asyncio.run(run_naukri(args.keywords, args.location, args.max, args.visible))


if __name__ == "__main__":
    main()
