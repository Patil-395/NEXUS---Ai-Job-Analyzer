from __future__ import annotations

import asyncio
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import aiohttp


@dataclass
class JobListing:
    id: str
    title: str
    company: str
    location: str
    url: str
    description: str = ""
    salary: str = ""
    job_type: str = ""
    remote: bool = False
    posted_at: str = ""
    source: str = ""
    match_score: float = 0.0
    matched_keywords: list[str] = field(default_factory=list)


@dataclass
class ScraperResult:
    jobs: list[JobListing]
    total_found: int
    sources_checked: list[str]
    duration_ms: int
    errors: list[str] = field(default_factory=list)


AMERICAN_REMOTE_COMPANIES = {
    "Tech Giants": ["Google", "Meta", "Apple", "Amazon", "Microsoft", "Netflix", "Tesla", "Adobe", "Salesforce", "Oracle", "IBM", "Intel"],
    "Remote-First": ["GitLab", "Automattic", "Buffer", "Zapier", "Notion", "Figma", "Slack", "Stripe", "Shopify", "Twilio"],
    "Startups": ["Airbnb", "Uber", "Lyft", "Coinbase", "Robinhood", "Datadog", "Elastic", "MongoDB", "HashiCorp"],
}


class JobScraper:
    def __init__(self, cache_dir: Path | None = None):
        self.cache_dir = cache_dir
        self.session: aiohttp.ClientSession | None = None
        self._keyword_cache: dict[str, set[str]] = {}

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30), headers={"User-Agent": "Mozilla/5.0"})
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    def _extract_keywords(self, text: str) -> set[str]:
        text = text.lower()
        tokens = re.findall(r"\b[a-z]{2,}\b", text)
        stop_words = {"the", "and", "for", "with", "that", "this", "are", "you", "not", "but", "have", "has", "will", "from", "your", "all"}
        return set(t for t in tokens if t not in stop_words)

    def _calculate_match_score(self, job: JobListing, keywords: set[str]) -> float:
        job_text = (job.title + " " + job.company + " " + job.description).lower()
        job_words = self._extract_keywords(job_text)
        if not keywords:
            return 0.0
        overlap = len(keywords & job_words)
        score = min(1.0, overlap / max(1, len(keywords) * 0.5))
        job.match_score = score
        job.matched_keywords = list(keywords & job_words)
        return score

    async def search_all_sources(self, keywords: str, location: str = "remote", limit: int = 50) -> ScraperResult:
        start_time = time.time()
        all_jobs = []
        errors = []
        sources_checked = []

        keyword_set = self._extract_keywords(keywords)

        tasks = [self._search_linkedin(keywords, location, limit, keyword_set), self._search_indeed(keywords, location, limit, keyword_set)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(results):
            sources = ["LinkedIn", "Indeed"]
            if isinstance(result, Exception):
                errors.append(f"{sources[i]}: {str(result)}")
            elif isinstance(result, list):
                sources_checked.append(sources[i])
                all_jobs.extend(result)

        seen_ids = set()
        unique_jobs = []
        for job in all_jobs:
            if job.id not in seen_ids:
                seen_ids.add(job.id)
                unique_jobs.append(job)

        unique_jobs.sort(key=lambda j: (j.remote, j.match_score), reverse=True)
        return ScraperResult(jobs=unique_jobs[:limit], total_found=len(all_jobs), sources_checked=sources_checked, duration_ms=int((time.time() - start_time) * 1000), errors=errors)

    async def _search_linkedin(self, keywords: str, location: str, limit: int, keyword_set: set[str] | None = None) -> list[JobListing]:
        if not self.session:
            return []
        jobs = []
        url = f"https://www.linkedin.com/jobs/search/?keywords={keywords}&location={location}&f_AL=true"
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    for match in re.finditer(r'"title":"([^"]+)".*?"company":"([^"]+)".*?"location":"([^"]+)"', html):
                        title, company, loc = match.groups()
                        job = JobListing(id=f"ln_{title[:20]}", title=title, company=company, location=loc, url="", remote="remote" in loc.lower(), source="LinkedIn")
                        if keyword_set:
                            self._calculate_match_score(job, keyword_set)
                        jobs.append(job)
        except: pass
        return jobs[:limit]

    async def _search_indeed(self, keywords: str, location: str, limit: int, keyword_set: set[str] | None = None) -> list[JobListing]:
        if not self.session:
            return []
        jobs = []
        url = f"https://www.indeed.com/jobs?q={keywords}&l={location}"
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    for match in re.finditer(r'"jobTitle":"([^"]+)".*?"company":"([^"]+)".*?"jobLocation":"([^"]+)"', html):
                        title, company, loc = match.groups()
                        job = JobListing(id=f"in_{title[:20]}", title=title, company=company, location=loc, url="", remote="remote" in loc.lower(), source="Indeed")
                        if keyword_set:
                            self._calculate_match_score(job, keyword_set)
                        jobs.append(job)
        except: pass
        return jobs[:limit]

    def get_american_remote_companies(self) -> list[str]:
        companies = []
        for cat in AMERICAN_REMOTE_COMPANIES.values():
            companies.extend(cat)
        return list(set(companies))

    def filter_remote_american(self, jobs: list[JobListing]) -> list[JobListing]:
        american = set(self.get_american_remote_companies())
        return [j for j in jobs if j.remote or j.company in american]
