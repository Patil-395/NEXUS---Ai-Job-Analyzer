from __future__ import annotations

import os
import re

from openai import OpenAI

from resume_optimizer.job_matcher import MatchResult


class ResumeReconstructor:
    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def optimize(self, resume_text: str, job_description: str, match_result: MatchResult) -> str:
        if not os.getenv("OPENAI_API_KEY"):
            return self._offline_resume(resume_text, match_result)

        try:
            client = OpenAI()
            response = client.responses.create(
                model=self.model,
                input=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert ATS resume strategist. Rewrite resumes ethically for ATS systems. "
                            "Use clear headings, measurable bullets when supported, exact job-description keywords "
                            "when truthful, and plain Markdown. Never invent employers, dates, degrees, metrics, "
                            "certifications, tools, or responsibilities."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Resume:\n{resume_text}\n\n"
                            f"Job description:\n{job_description}\n\n"
                            f"Matched keywords: {', '.join(match_result.matched_keywords)}\n"
                            f"Missing keywords to consider only if truthful: {', '.join(match_result.missing_keywords)}\n\n"
                            "Return sections in this order: Contact, Professional Summary, Core Skills, "
                            "Professional Experience, Projects, Education/Certifications if present, "
                            "ATS Keyword Coverage, Final Review Notes."
                        ),
                    },
                ],
            )
            return response.output_text
        except Exception as exc:
            return self._offline_resume(resume_text, match_result) + f"\n\n_AI generation failed: {exc}_\n"

    @staticmethod
    def _offline_resume(resume_text: str, match_result: MatchResult) -> str:
        lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
        contact_lines = lines[:3] if lines else ["Name | Email | Phone | LinkedIn"]
        supported_keywords = _clean_keywords(match_result.matched_keywords, limit=20)
        
        tech_skills, business_skills, leadership_skills = _categorize_keywords(supported_keywords)
        summary_keywords = ", ".join(supported_keywords[:12])
        
        return (
            "# ATS Optimized Resume\n"
            "===============\n\n"
            
            "## Contact Information\n"
            "----------------\n"
            + "\n".join(contact_lines[:4])
            + "\n\n"
            
            "## Professional Summary\n"
            "-------------------\n"
            f"Strategic {summary_keywords.split(',')[0].strip() if summary_keywords else 'technology'} professional with proven expertise in delivering "
            "measurable business impact through technical excellence and cross-functional collaboration.\n\n"
            
            "## Core Competencies\n"
            "----------------\n\n"
            "**Technical Stack** | " + " | ".join(tech_skills[:8]) + "\n\n"
            "**Business Acumen** | " + " | ".join(business_skills[:6]) + "\n\n"
            "**Leadership Focus** | " + " | ".join(leadership_skills[:6]) + "\n\n"
            
            "## Professional Experience\n"
            "----------------------\n\n"
            "**Rewrite your roles using this framework:**\n\n"
            "| Bullet Type | Template | Example |\n"
            "|-------------|----------|---------|\n"
            "| Impact | Delivered [outcome] using [tech] for [stakeholders] | Delivered 40% faster API response using Python/Django for 10K active users |\n"
            "| Metrics | Improved [KPI] by [X]% over [timeframe] | Improved query performance by 60% over 3 months |\n"
            "| Leadership | Led [team size] to [goal] | Led team of 5 engineers to deliver ML pipeline |\n"
            "| Technical | Built/Designed/Managed [tech] for [benefit] | Built Kafka pipeline for real-time data processing |\n\n"
            "**Current Experience (preserve factual content):**\n\n"
            + "\n".join(f"- {line}" for line in lines[:8])
            + "\n\n"
            
            "## ATS Keyword Alignment\n"
            "--------------------\n\n"
            "**? Keywords Already Covered:**\n"
            + "\n".join(f"- **{kw.replace('-', ' ').title()}**" for kw in supported_keywords[:12])
            + "\n\n**? Recommended Additions (if truthful):**\n"
            + "\n".join(f"- {kw.replace('-', ' ').title()}" for kw in _clean_keywords(match_result.missing_keywords, 10))
            + "\n\n"
            
            "## Optimization Checklist\n"
            "---------------------\n"
            "- [ ] Job keywords incorporated truthfully\n"
            "- [ ] Quantified achievements with metrics\n"
            "- [ ] Industry-standard job titles used\n"
            "- [ ] No tables/graphics/complex formatting\n"
            "- [ ] Exact technical skills from posting included\n"
        )


def _categorize_keywords(keywords: list[str]) -> tuple[list[str], list[str], list[str]]:
    tech_indicators = {"python", "java", "sql", "aws", "cloud", "docker", "kubernetes", "api", "ml", "ai",
                       "tensorflow", "pytorch", "react", "node", "javascript", "typescript", "html", "css",
                       "devops", "ci/cd", "git", "linux", "database", "redis", "kafka", "spark", "fastapi", "django"}
    business_indicators = {"strategy", "growth", "revenue", "roi", "kpi", "metrics", "optimization",
                           "efficiency", "cost", "budget", "forecast", "analysis", "insights", "product", "user"}
    
    tech, business, leadership = [], [], []
    for kw in keywords:
        kw_lower = kw.lower()
        if any(ind in kw_lower for ind in tech_indicators):
            tech.append(kw)
        elif any(ind in kw_lower for ind in business_indicators):
            business.append(kw)
        else:
            leadership.append(kw)
    return tech, business, leadership


def _clean_keywords(keywords: list[str], limit: int) -> list[str]:
    cleaned: list[str] = []
    for keyword in keywords:
        value = re.sub(r"\s+", " ", keyword.strip())
        if len(value) < 3 or value in cleaned:
            continue
        cleaned.append(value)
        if len(cleaned) == limit:
            break
    return cleaned
