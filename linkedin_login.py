from __future__ import annotations

import os


class LinkedInLogin:
    def credentials(self) -> tuple[str, str]:
        email = os.getenv("LINKEDIN_EMAIL")
        password = os.getenv("LINKEDIN_PASSWORD")
        if not email or not password:
            raise RuntimeError("Set LINKEDIN_EMAIL and LINKEDIN_PASSWORD in config/.env")
        return email, password