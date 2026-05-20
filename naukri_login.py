from __future__ import annotations

import os


class NaukriLogin:
    def credentials(self) -> tuple[str, str]:
        email = os.getenv("NAUKRI_EMAIL")
        password = os.getenv("NAUKRI_PASSWORD")
        if not email or not password:
            raise RuntimeError("Set NAUKRI_EMAIL and NAUKRI_PASSWORD in config/.env")
        return email, password
