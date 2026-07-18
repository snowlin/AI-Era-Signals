from dataclasses import dataclass
import html
import re


@dataclass(frozen=True)
class ExtractionResult:
    is_relevant: bool
    quote_type: str
    viewpoint: str
    summary_zh: str
    career_implication_zh: str
    growth_implication_zh: str
    career_relevance_score: float
    growth_relevance_score: float
    confidence_score: float
    evidence_excerpt: str


class MockExtractionService:
    def extract(self, raw_text: str) -> ExtractionResult:
        clean_text = clean_source_text(raw_text)
        normalized_text = normalize_abbreviations(clean_text)
        lowered = normalized_text.lower()
        has_ai_signal = bool(
            re.search(r"\bai\b", lowered.replace("a.i.", "ai"))
            or "artificial intelligence" in lowered
            or "agi" in lowered
            or "machine learning" in lowered
            or "llm" in lowered
            or "gpt" in lowered
        )
        has_work_signal = any(
            term in lowered
            for term in [
                "career",
                "employee",
                "employees",
                "job",
                "jobs",
                "labor",
                "learn",
                "learning",
                "productivity",
                "skill",
                "skills",
                "work",
                "worker",
                "workers",
                "workplace",
                "growth",
            ]
        )
        is_relevant = has_ai_signal and has_work_signal
        if not is_relevant:
            return ExtractionResult(
                is_relevant=False,
                quote_type="uncertain",
                viewpoint="",
                summary_zh="该内容未同时满足 AI 与职业/成长相关性。",
                career_implication_zh="无明确职业启示。",
                growth_implication_zh="无明确成长启示。",
                career_relevance_score=0.1,
                growth_relevance_score=0.1,
                confidence_score=0.9,
                evidence_excerpt=clean_text[:360],
            )

        evidence_excerpt = clean_text[:360]
        viewpoint = first_sentence(normalize_abbreviations(evidence_excerpt))
        career_score, growth_score, confidence_score = estimate_scores(normalized_text)
        return ExtractionResult(
            is_relevant=True,
            quote_type="media_summary",
            viewpoint=viewpoint,
            summary_zh=f"来源内容提到：{viewpoint}",
            career_implication_zh="该信号来自原始来源文本，适合先进入人工复核后再用于职业判断。",
            growth_implication_zh="可结合原文判断其对学习主题、工具使用或技能变化的启发。",
            career_relevance_score=career_score,
            growth_relevance_score=growth_score,
            confidence_score=confidence_score,
            evidence_excerpt=evidence_excerpt,
        )


def clean_source_text(raw_text: str) -> str:
    without_tags = re.sub(r"<[^>]+>", " ", raw_text)
    unescaped = html.unescape(without_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def normalize_abbreviations(text: str) -> str:
    normalized = re.sub(r"\bC\.E\.O\.", "CEO", text, flags=re.IGNORECASE)
    return re.sub(r"\bA\.I\.", "AI", normalized, flags=re.IGNORECASE)


def estimate_scores(text: str) -> tuple[float, float, float]:
    lowered = text.lower()
    career_terms = {
        "career": 0.06,
        "careers": 0.06,
        "employee": 0.04,
        "employees": 0.04,
        "job": 0.08,
        "jobs": 0.08,
        "labor": 0.07,
        "replace": 0.08,
        "worker": 0.06,
        "workers": 0.06,
        "workforce": 0.07,
        "workplace": 0.05,
    }
    growth_terms = {
        "ability": 0.04,
        "change": 0.03,
        "changing": 0.03,
        "development": 0.04,
        "future": 0.04,
        "gain": 0.03,
        "improve": 0.04,
        "improved": 0.04,
        "learn": 0.08,
        "learning": 0.08,
        "productivity": 0.06,
        "skill": 0.08,
        "skills": 0.08,
        "technology": 0.03,
        "tool": 0.05,
        "tools": 0.05,
        "training": 0.07,
        "growth": 0.06,
    }
    ai_terms = ["ai", "artificial intelligence", "agi", "machine learning", "llm", "gpt"]

    career_score = 0.52 + weighted_term_score(lowered, career_terms)
    growth_score = 0.52 + weighted_term_score(lowered, growth_terms)
    ai_strength = min(0.12, 0.04 * sum(1 for term in ai_terms if term in lowered.replace("a.i.", "ai")))
    evidence_strength = min(0.1, len(text) / 2000)
    specificity = min(0.1, 0.02 * len(set(re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b", text))))
    confidence_score = 0.66 + ai_strength + evidence_strength + specificity

    return clamp_score(career_score), clamp_score(growth_score), clamp_score(confidence_score)


def weighted_term_score(text: str, terms: dict[str, float]) -> float:
    score = 0.0
    for term, weight in terms.items():
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text):
            score += weight
    return min(score, 0.4)


def clamp_score(score: float) -> float:
    return round(max(0.1, min(score, 0.95)), 2)


def first_sentence(text: str) -> str:
    sentence = text
    for match in re.finditer(r"(.+?[.!?])(?:\s|$)", text):
        candidate = match.group(1)
        if len(candidate) >= 80 or match.end() >= len(text):
            sentence = candidate
            break
    if len(sentence) <= 220:
        return sentence
    return f"{sentence[:217].rstrip()}..."
