from dataclasses import dataclass
import re
from urllib.parse import urlparse

from app.models import Person


@dataclass(frozen=True)
class QualityDecision:
    is_useful: bool
    quality_score: float
    source_reliability: str
    reason: str
    needs_review: bool


HIGH_RELIABILITY_MARKERS = [
    "openai.com",
    "anthropic.com",
    "nvidia.com",
    "google.com",
    "deepmind.google",
    "microsoft.com",
    "mit.edu",
    "stanford.edu",
    "cnbc.com",
    "wsj.com",
    "fortune.com",
    "techcrunch.com",
    "time.com",
    "businessinsider.com",
    "github.com",
]

LOW_RELIABILITY_MARKERS = [
    "cryptonews",
    "meme",
    "celebrity",
    "gossip",
]

PROFILE_PATTERNS = [
    " - encyclopedia",
    " - american academy",
    " - britannica",
    " profile",
    " biography",
    " bio",
    " wikipedia",
    " who is ",
]

ENTERTAINMENT_PATTERNS = [
    "mean girls",
    "characters",
    "meme",
    "shocking bitcoin price prediction",
    "celebrity",
]

AI_TERMS = [
    "ai",
    "a.i.",
    "artificial intelligence",
    "agi",
    "machine learning",
    "llm",
    "gpt",
    "agent",
    "agents",
    "rag",
    "webgpu",
    "wasm",
    "copilot",
]
UTILITY_TERMS = [
    "career",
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
    "employee",
    "employees",
    "startup",
    "agent",
    "workflow",
    "architecture",
    "prompt",
    "tool",
    "product",
    "guide",
    "pattern",
    "engineering",
    "framework",
    "sdk",
    "github",
    "eval",
    "evals",
    "guardrails",
]


INSPIRATIONAL_TERMS = [
    "show hn",
    "how to",
    "tutorial",
    "guide",
    "step by step",
    "best practice",
    "best practices",
    "lessons learned",
    "design pattern",
    "architecture",
    "workflow",
    "implementation",
    "boilerplate",
    "template",
    "frontend",
    "typescript",
    "ui",
]


def assess_item_quality(
    person: Person,
    title: str,
    source_url: str,
    raw_text: str,
) -> QualityDecision:
    text = _normalize(f"{title} {raw_text}")
    reliability = source_reliability(source_url, title)

    is_community = person.slug in {"ai-community", "community"} or person.tier == "community"

    if not is_community and not _contains_person_name(text, person.name):
        return QualityDecision(False, 0.0, reliability, "未出现人物姓名，避免错误归因。", False)

    low_value_reason = low_value_reason_for(title, raw_text)
    if low_value_reason:
        return QualityDecision(False, 0.12, "low", low_value_reason, False)

    has_ai = any(term in text for term in AI_TERMS)
    has_utility = any(term in text for term in UTILITY_TERMS)
    if not has_ai:
        return QualityDecision(False, 0.2, reliability, "缺少明确 AI 信号。", False)
    if not has_utility:
        return QualityDecision(False, 0.36, reliability, "缺少工作/学习/职业成长相关信号。", False)

    score = 0.45
    reasons = ["包含人物姓名", "包含 AI 信号", "包含工作/学习/职业成长信号"]

    has_inspiration = any(term in text for term in INSPIRATIONAL_TERMS)
    if has_inspiration:
        score += 0.15
        reasons.append("包含创意点子或实践步骤信号")

    if reliability == "high":
        score += 0.32
        reasons.append("来源可靠性高")
    elif reliability == "medium":
        score += 0.12
        reasons.append("来源可靠性中等")
    else:
        score -= 0.08
        reasons.append("来源可靠性低")

    if _contains_phrase(text, person.organization):
        score += 0.08
        reasons.append("包含组织上下文")

    score = max(0.0, min(score, 0.95))
    is_useful = score >= 0.5
    needs_review = is_useful and score < 0.72
    return QualityDecision(
        is_useful=is_useful,
        quality_score=score,
        source_reliability=reliability,
        reason="；".join(reasons),
        needs_review=needs_review,
    )


def source_reliability(source_url: str, title: str) -> str:
    haystack = _normalize(f"{urlparse(source_url).netloc} {source_url} {title}")
    if any(marker in haystack for marker in LOW_RELIABILITY_MARKERS):
        return "low"
    if any(marker in haystack for marker in HIGH_RELIABILITY_MARKERS):
        return "high"
    if "news.google.com" in haystack and _title_source_label(title):
        return "medium"
    return "medium"


def low_value_reason_for(title: str, raw_text: str) -> str:
    text = _normalize(f"{title} {raw_text}")
    if re.search(r"(^|\s)[\"']?who is\b", _normalize(title)):
        return "人物资料页或百科信息，不是可操作的职业/成长信号。"
    if any(pattern in text for pattern in PROFILE_PATTERNS):
        return "人物资料页或百科信息，不是可操作的职业/成长信号。"
    if any(pattern in text for pattern in ENTERTAINMENT_PATTERNS):
        return "娱乐化、标题党或蹭热点内容，不进入信号库。"
    return ""


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _contains_person_name(text: str, name: str) -> bool:
    return _contains_phrase(text, name)


def _contains_phrase(text: str, phrase: str) -> bool:
    normalized_phrase = " ".join(re.escape(part.lower()) for part in phrase.split())
    pattern = rf"(?<![a-z0-9]){normalized_phrase}(?![a-z0-9])"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def _title_source_label(title: str) -> str:
    if " - " not in title:
        return ""
    return title.rsplit(" - ", 1)[-1].strip()
