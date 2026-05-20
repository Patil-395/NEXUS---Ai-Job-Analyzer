from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
except ImportError:
    TfidfVectorizer = None
    cosine_similarity = None


@dataclass(frozen=True)
class MatchResult:
    score: float
    missing_keywords: list[str]
    matched_keywords: list[str]


class JobMatcher:
    def match(self, resume_text: str, job_description: str) -> MatchResult:
        if not resume_text.strip() or not job_description.strip():
            return MatchResult(score=0.0, missing_keywords=[], matched_keywords=[])

        if TfidfVectorizer is None or cosine_similarity is None:
            return self._fallback_match(resume_text, job_description)

        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=250)
        try:
            matrix = vectorizer.fit_transform([resume_text, job_description])
        except ValueError:
            return self._fallback_match(resume_text, job_description)

        score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])

        feature_names = vectorizer.get_feature_names_out()
        resume_terms = self._top_terms(vectorizer, matrix[0], feature_names)
        jd_terms = self._top_terms(vectorizer, matrix[1], feature_names)

        matched = _quality_terms(sorted(resume_terms & jd_terms))
        missing = _quality_terms(sorted(jd_terms - resume_terms))
        return MatchResult(
            score=score,
            missing_keywords=_quality_terms(missing)[:25],
            matched_keywords=_quality_terms(matched)[:25],
        )

    @staticmethod
    def _top_terms(vectorizer: TfidfVectorizer, row, feature_names) -> set[str]:
        del vectorizer
        dense = row.toarray()[0]
        ranked_indexes = dense.argsort()[::-1][:50]
        return {feature_names[index] for index in ranked_indexes if dense[index] > 0}

    @staticmethod
    def _fallback_match(resume_text: str, job_description: str) -> MatchResult:
        resume_terms = _important_terms(resume_text)
        jd_terms = _important_terms(job_description)
        if not jd_terms:
            return MatchResult(score=0.0, missing_keywords=[], matched_keywords=[])

        matched = sorted(set(resume_terms) & set(jd_terms))
        missing = sorted(set(jd_terms) - set(resume_terms))
        score = len(matched) / max(len(set(jd_terms)), 1)
        return MatchResult(score=score, missing_keywords=missing[:25], matched_keywords=matched[:25])


def _important_terms(text: str) -> list[str]:
    stop_words = {
        "ability",
        "about",
        "and",
        "any",
        "are",
        "based",
        "can",
        "candidate",
        "company",
        "degree",
        "etc",
        "excellent",
        "good",
        "for",
        "from",
        "have",
        "including",
        "hiring",
        "job",
        "must",
        "need",
        "needed",
        "plus",
        "preferred",
        "required",
        "requirements",
        "responsibilities",
        "role",
        "seeking",
        "should",
        "strong",
        "that",
        "the",
        "this",
        "using",
        "will",
        "with",
        "work",
        "working",
        "you",
        "your",
    }
    words = re.findall(r"[a-zA-Z][a-zA-Z+#.-]{2,}", text.lower())
    counts = Counter(word for word in words if word not in stop_words)
    return [word for word, _ in counts.most_common(50)]


def _quality_terms(terms: list[str]) -> list[str]:
    filler = {
        "ability",
        "candidate",
        "company",
        "excellent",
        "good",
        "hiring",
        "job",
        "must",
        "need",
        "needed",
        "preferred",
        "required",
        "requirements",
        "responsibilities",
        "role",
        "seeking",
        "should",
        "strong",
        "using",
        "will",
        "work",
        "working",
    }
    cleaned: list[str] = []
    for term in terms:
        words = term.lower().split()
        if any(word in filler for word in words):
            continue
        if len(term) < 3 or term in cleaned:
            continue
        cleaned.append(term)
    return cleaned
