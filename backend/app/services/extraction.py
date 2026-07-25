from dataclasses import dataclass, field, replace
import html
import json
import re
from typing import Protocol
from urllib import request

from app.config import settings
from app.services.ollama_debug import log_ollama_failure, log_ollama_request, log_ollama_success, raise_if_ollama_strict
from app.services.observability import trace_ollama
from app.prompts import SCORE_AGENT_INSTRUCTIONS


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
    score_generation_meta: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ScoreInput:
    title: str
    raw_text: str
    evidence_excerpt: str
    viewpoint: str
    quote_type: str


@dataclass(frozen=True)
class ScoreResult:
    career_relevance_score: float
    growth_relevance_score: float
    confidence_score: float
    generation_meta: dict[str, object] = field(default_factory=dict)


class ScoreAgent(Protocol):
    def score(self, score_input: ScoreInput) -> ScoreResult:
        ...


class LocalScoreAgent:
    def score(self, score_input: ScoreInput) -> ScoreResult:
        career_score, growth_score, confidence_score = estimate_scores(score_input.raw_text)
        return ScoreResult(
            career_relevance_score=career_score,
            growth_relevance_score=growth_score,
            confidence_score=confidence_score,
            generation_meta={
                "provider": "local",
                "model": "",
                "fallback_used": False,
                "reason": "local score rules",
            },
        )


class OllamaScoreAgent:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float = 45.0,
        num_predict: int = 240,
        fallback_agent: ScoreAgent | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.num_predict = num_predict
        self.fallback_agent = fallback_agent or LocalScoreAgent()

    def score(self, score_input: ScoreInput) -> ScoreResult:
        user_content = (
            "请仔细评分以下输入的信号事实，只基于事实数据打分：\n\n"
            f"- 标题: {score_input.title}\n"
            f"- 引用类型: {score_input.quote_type}\n"
            f"- 观点 (viewpoint): {score_input.viewpoint}\n"
            f"- 证据摘录: {score_input.evidence_excerpt}\n"
            f"- 原始文本: {score_input.raw_text[:800]}\n\n"
            "注意：若原文未明确涉及职业/岗位或个人学习路线，对应维度必须打低分 (0.10-0.30)！"
        )
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "messages": [
                {
                    "role": "system",
                    "content": SCORE_AGENT_INSTRUCTIONS,
                },
                {
                    "role": "user",
                    "content": user_content,
                },
            ],
            "options": {
                "temperature": 0.1,
                "num_predict": self.num_predict,
            },
        }
        url = f"{self.base_url}/api/chat"
        log_ollama_request(
            "score",
            model=self.model,
            url=url,
            num_predict=self.num_predict,
            timeout_seconds=self.timeout_seconds,
        )
        import time
        from urllib.error import HTTPError

        last_exception = None
        for attempt in range(3):
            try:
                with trace_ollama("score", self.model, payload["messages"], payload["options"]) as trace_ctx:
                    req = request.Request(
                        url,
                        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with request.urlopen(req, timeout=self.timeout_seconds) as response:
                        response_payload = json.loads(response.read().decode("utf-8"))
                    content = _extract_ollama_content(response_payload)
                    if trace_ctx:
                        trace_ctx.output = content
                        trace_ctx.metadata = {"response_chars": len(content)}
                log_ollama_success("score", response_chars=len(content))
                parsed = _parse_json_object(content)
                return ScoreResult(
                    career_relevance_score=_required_score(parsed, "career_relevance_score"),
                    growth_relevance_score=_required_score(parsed, "growth_relevance_score"),
                    confidence_score=_required_score(parsed, "confidence_score"),
                    generation_meta={
                        "provider": "ollama",
                        "model": self.model,
                        "fallback_used": False,
                        "reason": "ollama score agent",
                    },
                )
            except HTTPError as err:
                last_exception = err
                if err.code == 429 and attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue
                break
            except Exception as exc:
                last_exception = exc
                break

        log_ollama_failure("score", error=last_exception or Exception("Ollama score agent failed"))
        raise_if_ollama_strict("score", last_exception or Exception("Ollama score agent failed"))
        fallback = self.fallback_agent.score(score_input)
        return replace(
            fallback,
            generation_meta={
                "provider": "local",
                "model": "",
                "fallback_used": True,
                "requested_provider": "ollama",
                "requested_model": self.model,
                "reason": str(last_exception),
            },
        )


class MockExtractionService:
    def __init__(self, score_agent: ScoreAgent | None = None) -> None:
        self.score_agent = score_agent or LocalScoreAgent()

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
                score_generation_meta={
                    "provider": "local",
                    "model": "",
                    "fallback_used": False,
                    "reason": "not relevant local screening",
                },
            )

        evidence_excerpt = clean_text[:360]
        viewpoint = first_sentence(normalize_abbreviations(evidence_excerpt))
        score = self.score_agent.score(
            ScoreInput(
                title="",
                raw_text=normalized_text,
                evidence_excerpt=evidence_excerpt,
                viewpoint=viewpoint,
                quote_type="media_summary",
            )
        )
        return ExtractionResult(
            is_relevant=True,
            quote_type="media_summary",
            viewpoint=viewpoint,
            summary_zh=f"来源内容提到：{viewpoint}",
            career_implication_zh="该信号来自原始来源文本，适合先进入人工复核后再用于职业判断。",
            growth_implication_zh="可结合原文判断其对学习主题、工具使用或技能变化的启发。",
            career_relevance_score=score.career_relevance_score,
            growth_relevance_score=score.growth_relevance_score,
            confidence_score=score.confidence_score,
            evidence_excerpt=evidence_excerpt,
            score_generation_meta=score.generation_meta,
        )


def create_extraction_service() -> MockExtractionService:
    return MockExtractionService(score_agent=get_score_agent())


def get_score_agent() -> ScoreAgent:
    provider = settings.score_agent_provider.lower().strip()
    if provider == "local":
        return LocalScoreAgent()
    if provider in {"ollama", "auto"}:
        return OllamaScoreAgent(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout_seconds=settings.ollama_timeout_seconds,
            num_predict=settings.score_ollama_num_predict,
        )
    return LocalScoreAgent()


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


def _extract_ollama_content(response_payload: dict[str, object]) -> str:
    message = response_payload.get("message")
    if isinstance(message, dict) and isinstance(message.get("content"), str):
        return message["content"]
    response_text = response_payload.get("response")
    if isinstance(response_text, str):
        return response_text
    raise ValueError("Ollama response did not include message.content")


def _parse_json_object(text: str) -> dict[str, object]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise
        payload = json.loads(match.group(0))
    if not isinstance(payload, dict):
        raise ValueError("Score Agent response must be a JSON object")
    return payload


def _required_score(payload: dict[str, object], key: str) -> float:
    value = payload.get(key)
    if not isinstance(value, (int, float)):
        raise ValueError(f"Score Agent response missing numeric field: {key}")
    return round(max(0.0, min(float(value), 1.0)), 2)


