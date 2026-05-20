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
class NaukriSearchCriteria:
    keywords: str
    location: str = ""
    max_applications: int = 10


@dataclass
class NaukriApplicationResult:
    job_title: str
    company: str
    success: bool
    error: str = ""


class NaukriAutomation:
    def __init__(self, email: str, password: str, headless: bool = True):
        self.email = email
        self.password = password
        self.headless = headless
        self._browser = None
        self._page = None

    async def __aenter__(self):
        if not PLAYWRIGHT_AVAILABLE:
            raise RuntimeError("Install playwright to use Naukri automation")
        playwright = await async_playwright().start()
        self._browser = await playwright.chromium.launch(headless=self.headless)
        self._page = await self._browser.new_page()
        await self._login()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._browser:
            await self._browser.close()

    async def _login(self) -> None:
        LOGGER.info("Navigating to Naukri login page")
        await self._page.goto("https://www.naukri.com/login")
        await self._page.wait_for_selector("input[name='username']", timeout=10000)
        await self._page.fill("input[name='username']", self.email)
        await self._page.fill("input[name='password']", self.password)
        await self._page.click("button[type='submit']")
        await self._page.wait_for_selector("div[name='name']", timeout=10000)
        LOGGER.info("Naukri login successful")

    async def search_jobs(self, criteria: NaukriSearchCriteria) -> list[dict[str, Any]]:
        base_url = "https://www.naukri.com/jobs-in-" + (criteria.location or "india")
        url = base_url + "?k=" + criteria.keywords.replace(" ", "-")
        await self._page.goto(url)
        await self._page.wait_for_selector(".jobs-search__results-list, .list", timeout=10000)

        job_cards = await self._page.query_selector_all(".job-tuple, .job-card, article")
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
            await self._page.wait_for_load_state("networkidle")

            title = await self._page.text_content("h1.job-title, .JobTitle, h1")
            company = await self._page.text_content(".job-company, .company-name, [data-testid='company-name']")
            location = await self._page.text_content(".job-location, .location, [data-testid='location']")

            apply_btn = await self._page.query_selector("button:has-text('Apply'), button.apply-button")
            has_apply = apply_btn is not None

            return {
                "title": title.strip() if title else "",
                "company": company.strip() if company else "",
                "location": location.strip() if location else "",
                "url": job_url,
                "has_apply": has_apply,
            }
        except Exception as e:
            LOGGER.warning("Failed to extract job data: %s", e)
            return None

    async def apply_to_jobs(self, criteria: NaukriSearchCriteria) -> list[NaukriApplicationResult]:
        results = []
        jobs = await self.search_jobs(criteria)
        LOGGER.info("Found %d jobs, processing applications", len(jobs))

        for job in jobs:
            result = await self._apply_to_job(job)
            results.append(result)
            await asyncio.sleep(2)

        return results

    async def _apply_to_job(self, job: dict[str, Any]) -> NaukriApplicationResult:
        LOGGER.info("Processing application to: %s at %s", job["title"], job["company"])
        try:
            await self._page.goto(job["url"])
            await self._page.wait_for_load_state("networkidle")

            easy_btn = await self._page.query_selector("button:has-text('Easy Apply'), button:has-text('Quick Apply')")
            if easy_btn:
                await easy_btn.click()
                await asyncio.sleep(2)

                while True:
                    next_btn = await self._page.query_selector("button:has-text('Next'), button:has-text('Continue')")
                    if not next_btn:
                        break
                    await next_btn.click()
                    await asyncio.sleep(1)

                submit_btn = await self._page.query_selector("button:has-text('Submit'), button:has-text('Apply')")
                if submit_btn:
                    await submit_btn.click()
                    await asyncio.sleep(2)
                    LOGGER.info("Successfully applied to %s", job["title"])
                    return NaukriApplicationResult(job_title=job["title"], company=job["company"], success=True)

            LOGGER.info("Application ready for manual review: %s", job["title"])
            return NaukriApplicationResult(job_title=job["title"], company=job["company"], success=False)
        except Exception as e:
            LOGGER.error("Failed to apply to %s: %s", job["title"], e)
            return NaukriApplicationResult(job_title=job["title"], company=job["company"], success=False, error=str(e))
