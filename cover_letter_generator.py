from __future__ import annotations

import os

from openai import OpenAI

from resume_optimizer.job_matcher import MatchResult


class CoverLetterGenerator:
    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def generate(self, resume_text: str, job_description: str, match_result: MatchResult) -> str:
        if not os.getenv("OPENAI_API_KEY"):
            return self._offline_cover_letter(match_result)

        try:
            client = OpenAI()
            response = client.responses.create(
                model=self.model,
                input=[
                    {
                        "role": "system",
                        "content": (
                            "Write concise, high-conviction cover letters for modern hiring teams. "
                            "Use specific role keywords when supported by the resume. Do not invent employers, "
                            "metrics, certifications, or skills not supported by the resume."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Resume:\n{resume_text}\n\n"
                            f"Job description:\n{job_description}\n\n"
                            f"Strong matches: {', '.join(match_result.matched_keywords)}"
                        ),
                    },
                ],
            )
            return response.output_text
        except Exception as exc:
            return self._offline_cover_letter(match_result) + f"\n\n_AI generation failed: {exc}_\n"

    @staticmethod
    def _offline_cover_letter(match_result: MatchResult) -> str:
        matches = ", ".join(match_result.matched_keywords[:8]) or "the role requirements"
        return (
            "# Cover Letter Draft\n\n"
            "Dear Hiring Team,\n\n"
            f"I am interested in this opportunity because my background aligns with {matches}. "
            "I would welcome the chance to discuss how my experience can support your team.\n\n"
            "Sincerely,\n"
        )
