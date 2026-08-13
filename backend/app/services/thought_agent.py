from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
from typing import Protocol
from urllib import request

from app.config import settings
from app.services.ollama_debug import (
    log_ollama_failure,
    log_ollama_request,
    log_ollama_skip,
    log_ollama_success,
    raise_if_ollama_strict,
)
from app.services import essence_analysis_skill
from app.services.essence_analysis_skill import sanitize_essence_analysis
from app.services.observability import trace_ollama
from app.prompts import THOUGHT_AGENT_INSTRUCTIONS


ALLOWED_PATTERN_TAGS = {
    "agent_pattern",
    "workflow_pattern",
    "prompt_pattern",
    "architecture_pattern",
    "memory_pattern",
    "tool_calling_pattern",
    "product_pattern",
}
DIMENSION_KEYS = ["career", "learning", "product", "technical", "startup"]
ALLOWED_ACTION_TYPES = {
    "verify_source",
    "track_person",
    "learning",
    "product_experiment",
    "technical_experiment",
    "startup_watch",
    "archive",
}
ALLOWED_ACTION_PRIORITIES = {"low", "medium", "high"}
ALLOWED_VALUE_LEVELS = {"none", "low", "medium", "high"}
ALLOWED_SUGGESTED_LIBRARIES = {
    "none",
    "reading_inbox",
    "pattern_library",
    "decision_library",
    "product_library",
    "technical_library",
    "startup_library",
}


@dataclass(frozen=True)
class ThoughtInput:
    person_name: str
    organization: str
    role_title: str
    title: str
    source_url: str
    viewpoint: str
    summary_zh: str
    career_implication_zh: str
    growth_implication_zh: str
    evidence_excerpt: str
    raw_text: str
    quote_type: str
    confidence_score: float
    user_analysis_prompt: str = ""


@dataclass(frozen=True)
class ThoughtResult:
    resonance_reason_zh: str
    five_dimension_judgment: dict[str, dict[str, object]]
    next_actions: list[dict[str, str]]
    essence_analysis: dict[str, object]
    knowledge_deposit_value: dict[str, object]
    product_implication_zh: str
    technical_implication_zh: str
    startup_implication_zh: str
    pattern_tags: list[str]
    decision_notes: str
    reusable_principle: str
    confidence_reason: str
    needs_review: bool
    generation_meta: dict[str, object] = field(default_factory=dict)


class ThoughtAgent(Protocol):
    def analyze(self, thought_input: ThoughtInput, force: bool = False) -> ThoughtResult:
        ...


class LocalThoughtAgent:
    def analyze(self, thought_input: ThoughtInput, force: bool = False) -> ThoughtResult:
        source_evidence = _compact(
            " ".join(
                [
                    thought_input.title,
                    thought_input.viewpoint,
                    thought_input.evidence_excerpt,
                    thought_input.raw_text[:900],
                ]
            )
        )
        if _has_thin_evidence(thought_input, source_evidence, force=force):
            return not_generated_result("证据太薄或置信度不足，五维判断未生成。")
        return not_generated_result(
            "大模型判断尚未生成：当前只启用了本地规则，不能生成共鸣原因、五维判断或下一步行动。"
        )


class OllamaThoughtAgent:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float = 45.0,
        num_predict: int = 640,
        fallback_agent: ThoughtAgent | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.num_predict = num_predict
        self.fallback_agent = fallback_agent or LocalThoughtAgent()

    def analyze(self, thought_input: ThoughtInput, force: bool = False) -> ThoughtResult:
        evidence = _compact(f"{thought_input.title} {thought_input.evidence_excerpt} {thought_input.raw_text[:900]}")
        if _has_thin_evidence(thought_input, evidence, force=force):
            log_ollama_skip("thought", reason="thin_evidence_or_low_confidence")
            return not_generated_result("证据太薄或置信度不足，模型判断未生成。")

        user_content = (
            "请仔细分析以下输入的信号事实，严格按照 System Prompt 中的核心约束与输出 JSON 格式蓝图生成 JSON：\n\n"
            f"### 1. 来源基本信息\n"
            f"- 人物与机构: {thought_input.person_name} ({thought_input.organization} {thought_input.role_title})\n"
            f"- 标题: {thought_input.title}\n"
            f"- 来源 URL: {thought_input.source_url}\n\n"
            f"### 2. 观点与证据事实\n"
            f"- 核心观点 (viewpoint): {thought_input.viewpoint}\n"
            f"- 中文摘要 (summary_zh): {thought_input.summary_zh}\n"
            f"- 证据摘录 (evidence_excerpt): {thought_input.evidence_excerpt}\n"
            f"- 职业启示 (career_implication_zh): {thought_input.career_implication_zh}\n"
            f"- 增长启示 (growth_implication_zh): {thought_input.growth_implication_zh}\n"
            f"- 原始文本 (raw_text): {thought_input.raw_text[:1000]}\n\n"
            f"### 3. 用户希望重点分析的角度\n"
            f"{thought_input.user_analysis_prompt or '无。请按默认 AI-ROS 五维结构分析。'}\n\n"
            "注意：所有推导必须 100% 绑定上述事实。如果原文未提及创业或职业规划，该维度必须打低分 (0.10-0.49) 并写明“原文未提及”，严禁编造虚构细节！"
        )
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "messages": [
                {
                    "role": "system",
                    "content": THOUGHT_AGENT_INSTRUCTIONS,
                },
                {
                    "role": "user",
                    "content": user_content,
                },
            ],
            "options": {
                "temperature": 0.2,
                "num_predict": self.num_predict,
            },
        }
        url = f"{self.base_url}/api/chat"
        log_ollama_request(
            "thought",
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
                with trace_ollama("thought", self.model, payload["messages"], payload["options"]) as trace_ctx:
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
                log_ollama_success("thought", response_chars=len(content))
                parsed = _parse_json_object(content)
                knowledge_deposit_value = sanitize_knowledge_deposit_value(parsed.get("knowledge_deposit_value"))
                return ThoughtResult(
                    resonance_reason_zh=_optional_string(parsed, "resonance_reason_zh"),
                    five_dimension_judgment=sanitize_five_dimension_judgment(parsed.get("five_dimension_judgment")),
                    next_actions=sanitize_next_actions(parsed.get("next_actions")),
                    essence_analysis=sanitize_essence_analysis(parsed.get("essence_analysis")),
                    knowledge_deposit_value=knowledge_deposit_value,
                    product_implication_zh=_optional_string(parsed, "product_implication_zh"),
                    technical_implication_zh=_optional_string(parsed, "technical_implication_zh"),
                    startup_implication_zh=_optional_string(parsed, "startup_implication_zh"),
                    pattern_tags=sanitize_pattern_tags(parsed.get("pattern_tags"))
                    or sanitize_pattern_tags(knowledge_deposit_value.get("pattern_tags")),
                    decision_notes=_optional_string(parsed, "decision_notes"),
                    reusable_principle=_optional_string(parsed, "reusable_principle")
                    or str(knowledge_deposit_value.get("reusable_principle_zh") or ""),
                    confidence_reason=_optional_string(parsed, "confidence_reason")
                    or "Thought Agent returned valid structured content.",
                    needs_review=bool(parsed.get("needs_review", False)),
                    generation_meta={
                        "provider": "ollama",
                        "model": self.model,
                        "fallback_used": False,
                        "reason": "ollama thought agent",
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

        log_ollama_failure("thought", error=last_exception or Exception("Ollama thought agent failed"))
        raise_if_ollama_strict("thought", last_exception or Exception("Ollama thought agent failed"))
        return not_generated_result(f"大模型判断尚未生成：Ollama Thought Agent 不可用或返回无效 JSON。原因：{last_exception}")


def get_thought_agent() -> ThoughtAgent:
    provider = settings.thought_agent_provider.lower().strip()
    if provider == "local":
        return LocalThoughtAgent()
    if provider in {"ollama", "auto"}:
        return OllamaThoughtAgent(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout_seconds=settings.ollama_timeout_seconds,
            num_predict=settings.thought_ollama_num_predict,
        )
    return LocalThoughtAgent()


def not_generated_result(reason: str) -> ThoughtResult:
    return ThoughtResult(
        resonance_reason_zh="",
        five_dimension_judgment={},
        next_actions=[],
        essence_analysis={},
        knowledge_deposit_value={},
        product_implication_zh="",
        technical_implication_zh="",
        startup_implication_zh="",
        pattern_tags=[],
        decision_notes="",
        reusable_principle="",
        confidence_reason=reason,
        needs_review=True,
        generation_meta={
            "provider": "none",
            "model": "",
            "fallback_used": False,
            "reason": reason,
        },
    )


def _score_from_dimension_judgment(judgment_zh: str) -> float | None:
    if not judgment_zh:
        return None
    if any(keyword in judgment_zh for keyword in ["低", "证据不足", "暂不"]):
        return 0.35
    if "观察价值" in judgment_zh:
        return 0.55
    if "中等" in judgment_zh:
        return 0.62
    if any(keyword in judgment_zh for keyword in ["中高", "较高"]):
        return 0.78
    if any(keyword in judgment_zh for keyword in ["高相关", "高价值", "高参考"]):
        return 0.9
    return None


def _calibrate_dimension_score(score: float, judgment_zh: str) -> float:
    if score >= 0.99:
        semantic_score = _score_from_dimension_judgment(judgment_zh)
        if semantic_score is not None:
            return semantic_score
    return round(max(0.0, min(score, 0.95)), 2)


def sanitize_five_dimension_judgment(value: object) -> dict[str, dict[str, object]]:
    if not isinstance(value, dict):
        return {}
    dimensions: dict[str, dict[str, object]] = {}
    for key in DIMENSION_KEYS:
        raw_dimension = value.get(key)
        if not isinstance(raw_dimension, dict):
            return {}
        score = raw_dimension.get("score")
        if not isinstance(score, (int, float)):
            return {}
        judgment_zh = _string_or_empty(raw_dimension.get("judgment_zh"))
        dimensions[key] = {
            "score": _calibrate_dimension_score(float(score), judgment_zh),
            "judgment_zh": judgment_zh,
            "reason_zh": _string_or_empty(raw_dimension.get("reason_zh")),
            "evidence_anchor": _string_or_empty(raw_dimension.get("evidence_anchor")),
        }
        if not all(
            [
                dimensions[key]["judgment_zh"],
                dimensions[key]["reason_zh"],
                dimensions[key]["evidence_anchor"],
            ]
        ):
            return {}
    return dimensions


def sanitize_next_actions(value: object) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    actions: list[dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        action_type = _string_or_empty(item.get("action_type"))
        priority = _string_or_empty(item.get("priority"))
        action_zh = _string_or_empty(item.get("action_zh"))
        if action_type in ALLOWED_ACTION_TYPES and priority in ALLOWED_ACTION_PRIORITIES and action_zh:
            actions.append(
                {
                    "action_type": action_type,
                    "priority": priority,
                    "action_zh": action_zh,
                }
            )
    return actions[:5]


def sanitize_knowledge_deposit_value(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        return {}
    value_level = _string_or_empty(value.get("value_level"))
    suggested_library = _string_or_empty(value.get("suggested_library"))
    if value_level not in ALLOWED_VALUE_LEVELS or suggested_library not in ALLOWED_SUGGESTED_LIBRARIES:
        return {}
    return {
        "value_level": value_level,
        "value_reason_zh": _string_or_empty(value.get("value_reason_zh")),
        "reusable_principle_zh": _string_or_empty(value.get("reusable_principle_zh")),
        "suggested_library": suggested_library,
        "pattern_tags": sanitize_pattern_tags(value.get("pattern_tags")),
    }


def sanitize_pattern_tags(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    tags: list[str] = []
    for item in value:
        if isinstance(item, str) and item in ALLOWED_PATTERN_TAGS and item not in tags:
            tags.append(item)
    return tags[:4]


def _string_or_empty(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _has_thin_evidence(thought_input: ThoughtInput, evidence: str, force: bool = False) -> bool:
    if force:
        return False
    return (
        _word_count(evidence) < 28
        or len(thought_input.evidence_excerpt.strip()) < 60
        or thought_input.confidence_score < 0.62
    )


def _compact(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _word_count(text: str) -> int:
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin_words = len(re.findall(r"\b[a-zA-Z0-9'-]+\b", text))
    return latin_words + cjk_count


def _title_anchor(title: str) -> str:
    compacted = _compact(title)
    if len(compacted) <= 72:
        return compacted
    return f"{compacted[:69].rstrip()}..."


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
        raise ValueError("Thought Agent response must be a JSON object")
    return payload


def _optional_string(payload: dict[str, object], key: str) -> str:
    value = payload.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"Thought Agent response field must be a string: {key}")
    return value.strip()


def _required_string(payload: dict[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Thought Agent response missing non-empty string field: {key}")
    return value.strip()
