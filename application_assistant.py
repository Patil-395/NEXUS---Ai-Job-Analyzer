from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote_plus, urlencode


@dataclass(frozen=True)
class AutomationDraft:
    platform: str
    keywords: str
    location: str
    search_url: str
    note: str
    steps: tuple[str, ...]


class ApplicationAssistant:
    def build(self, platform: str, keywords: str, location: str) -> AutomationDraft:
        platform = platform.lower().strip()
        keywords = keywords.strip()
        location = location.strip()
        search_url = self._search_url(platform, keywords, location)
        return AutomationDraft(
            platform=platform,
            keywords=keywords,
            location=location,
            search_url=search_url,
            note=(
                "Human-confirmed automation prepared. Review each job, confirm fit, "
                "then submit from the job board."
            ),
            steps=(
                "Open the prepared job search.",
                "Filter for Easy Apply or quick apply roles when available.",
                "Review the role requirements before submitting.",
                "Use the optimized resume and cover letter generated in the workspace.",
                "Track each submitted role in the app history.",
            ),
        )

    @staticmethod
    def _search_url(platform: str, keywords: str, location: str) -> str:
        if platform == "linkedin":
            params = {"keywords": keywords, "location": location, "f_AL": "true"}
            return "https://www.linkedin.com/jobs/search/?" + urlencode(params)
        if platform == "naukri":
            loc = quote_plus(location or "india")
            params = {"k": keywords}
            return f"https://www.naukri.com/jobs-in-{loc}?" + urlencode(params)
        if platform == "indeed":
            return "https://www.indeed.com/jobs?" + urlencode({"q": keywords, "l": location})
        return "https://www.google.com/search?" + urlencode({"q": f"{keywords} jobs {location}"})

    def build_search_configs(self, keywords: str, location: str) -> dict[str, AutomationDraft]:
        configs = {}
        for platform in ["linkedin", "naukri", "indeed"]:
            configs[platform] = self.build(platform, keywords, location)
        return configs
