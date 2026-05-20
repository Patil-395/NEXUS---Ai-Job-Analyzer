from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

from utils.logger import get_logger

LOGGER = get_logger(__name__)


@dataclass(frozen=True)
class LinkedInSearchCriteria:
    keywords: str
    location: str = ""
    easy_apply_only: bool = True
    max_applications: int = 10


@dataclass
class LinkedInApplicationResult:
    job_title: str
    company: str
    success: bool
    error: str = ""


class LinkedInAutomation:
    def __init__(self, email: str, password: str, headless: bool = True):
        self.email = email
        self.password = password
        self.headless = headless
        self._browser = None
        self._page = None

    async def __aenter__(self):
        if not PLAYWRIGHT_AVAILABLE:
            raise RuntimeError("Install playwright to use LinkedIn automation")
        playwright = await async_playwright().start()
        self._browser = await playwright.chromium.launch(headless=self.headless)
        self._page = await self._browser.new_page()
        await self._login()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._browser:
            await self._browser.close()

    async def _login(self) -> None:
        LOGGER.info("Navigating to LinkedIn login page")
        await self._page.goto("https://www.linkedin.com/login")
        await self._page.fill("input[name='session_key']", self.email)
        await self._page.fill("input[name='session_password']", self.password)
        await self._page.click("button[type='submit']")
        await self._page.wait_for_selector("nav[aria-label='Main navigation']", timeout=10000)
        LOGGER.info("LinkedIn login successful")

    async def search_jobs(self, criteria: LinkedInSearchCriteria) -> list[dict[str, Any]]:
        params = {"keywords": criteria.keywords, "location": criteria.location}
        if criteria.easy_apply_only:
            params["f_AL"] = "true"
        sep = "&"
        url = "https://www.linkedin.com/jobs/search/?" + sep.join([f"{k}={v}" for k, v in params.items()])
        await self._page.goto(url)
        await self._page.wait_for_selector(".jobs-search__results-list", timeout=10000)

        job_cards = await self._page.query_selector_all(".jobs-search__results-list li")
        jobs = []
        for card in job_cards[:criteria.max_applications]:
            job_data = await self._extract_job_data(card)
            if job_data:
                jobs.append(job_data)
        return jobs

    async def _extract_job_data(self, card) -> dict[str, Any] | None:
        try:
            link = await card.query_selector("a")
            if not link:
                return None
            job_url = await link.get_attribute("href")
            await link.click()
            await asyncio.sleep(1)

            title = await self._page.text_content(".jobs-unified-top-card__job-title")
            company = await self._page.text_content(".jobs-unified-top-card__company-name")
            location = await self._page.text_content(".jobs-unified-top-card__job-location")

            easy_apply_btn = await self._page.query_selector("button[data-control-name='jobdetails_topcard_inapply']")
            has_easy_apply = easy_apply_btn is not None

            return {
                "title": title.strip() if title else "",
                "company": company.strip() if company else "",
                "location": location.strip() if location else "",
                "url": job_url,
                "has_easy_apply": has_easy_apply,
            }
        except Exception as e:
            LOGGER.warning("Failed to extract job data: %s", e)
            return None

    async def apply_to_jobs(self, criteria: LinkedInSearchCriteria) -> list[LinkedInApplicationResult]:
        results = []
        jobs = await self.search_jobs(criteria)
        LOGGER.info("Found %d jobs, applying to those with Easy Apply", len(jobs))

        for job in jobs:
            if criteria.easy_apply_only and not job.get("has_easy_apply"):
                continue
            result = await self._apply_to_job(job)
            results.append(result)
            await asyncio.sleep(2)

        return results

    async def _apply_to_job(self, job: dict[str, Any]) -> LinkedInApplicationResult:
        LOGGER.info("Applying to: %s at %s", job["title"], job["company"])
        try:
            await self._page.goto(job["url"])
            await self._page.wait_for_selector("button[data-control-name='jobdetails_topcard_inapply']", timeout=5000)
            await self._page.click("button[data-control-name='jobdetails_topcard_inapply']")
            await asyncio.sleep(2)

            next_btn = await self._page.query_selector("button:has-text('Next'), button[aria-label*='Next']")
            while next_btn:
                await next_btn.click()
                await asyncio.sleep(1)
                next_btn = await self._page.query_selector("button:has-text('Next'), button[aria-label*='Next']")

            submit_btn = await self._page.query_selector("button:has-text('Submit application'), button[aria-label*='Submit application']")
            if submit_btn:
                await submit_btn.click()
                await asyncio.sleep(2)
                LOGGER.info("Successfully applied to %s", job["title"])
                return LinkedInApplicationResult(job_title=job["title"], company=job["company"], success=True)
            else:
                LOGGER.info("Application review ready for %s", job["title"])
                return LinkedInApplicationResult(job_title=job["title"], company=job["company"], success=False)
        except Exception as e:
            LOGGER.error("Failed to apply to %s: %s", job["title"], e)
            return LinkedInApplicationResult(job_title=job["title"], company=job["company"], success=False, error=str(e))
