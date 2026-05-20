from __future__ import annotations

from dataclasses import dataclass

from resume_optimizer.job_matcher import MatchResult


@dataclass(frozen=True)
class ATSAdvice:
    label: str
    priority: str
    recommendations: tuple[str, ...]


def build_ats_advice(match_result: MatchResult) -> ATSAdvice:
    score = match_result.score
    if score >= 0.72:
        label = "Strong ATS alignment"
        priority = "Ready for recruiter review"
    elif score >= 0.45:
        label = "Moderate ATS alignment"
        priority = "Improve missing keyword coverage"
    else:
        label = "Low ATS alignment"
        priority = "Rewrite summary, skills, and bullets around the JD"

    missing = match_result.missing_keywords[:8]
    matched = match_result.matched_keywords[:8]
    recommendations = [
        "Mirror the exact job title and core tools from the JD when truthful.",
        "Use one simple column with standard headings: Summary, Skills, Experience, Projects, Education.",
        "Start bullets with action verbs and connect each bullet to a skill or business outcome.",
    ]
    if matched:
        recommendations.append("Keep visible matched keywords: " + ", ".join(matched) + ".")
    if missing:
        recommendations.append("Validate before adding these missing terms: " + ", ".join(missing) + ".")
    return ATSAdvice(label=label, priority=priority, recommendations=tuple(recommendations))
