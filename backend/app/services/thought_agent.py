from __future__ import annotations

from dataclasses import asdict, dataclass, field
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
from app.services.essence_analysis_skill import EssenceInput, build_local_essence_analysis, sanitize_essence_analysis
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
        evidence = _compact(
            " ".join(
                [
                    source_evidence,
                    thought_input.summary_zh,
                    thought_input.career_implication_zh,
                    thought_input.growth_implication_zh,
                ]
            )
        )
        if _has_thin_evidence(thought_input, source_evidence, force=force):
            return not_generated_result("证据太薄或置信度不足，AI-ROS thought layer 未生成。")

        lowered = source_evidence.lower()
        title_anchor = _title_anchor(thought_input.title)
        actor = f"{thought_input.person_name}（{thought_input.organization} {thought_input.role_title}）"
        pattern_tags = infer_pattern_tags(lowered)
        five_dimension_judgment = build_local_five_dimension_judgment(thought_input, title_anchor, source_evidence)
        essence_analysis = build_local_essence_analysis(
            EssenceInput(
                actor=actor,
                title_anchor=title_anchor,
                source_evidence=evidence,
                pattern_tags=pattern_tags,
            )
        )
        knowledge_deposit_value = {
            "value_level": "high" if {"agent_pattern", "workflow_pattern"} & set(pattern_tags) else "medium",
            "value_reason_zh": "这条信号能转化为职业观察、学习主题或 AI-ROS 决策素材。",
            "reusable_principle_zh": "先把可核验信号放入共鸣筛选，再决定是否进入模式库、决策库或阅读收件箱。",
            "suggested_library": "pattern_library" if pattern_tags else "reading_inbox",
            "pattern_tags": pattern_tags,
        }

        return ThoughtResult(
            resonance_reason_zh=(
                f"这条信号与个人 AI-ROS 有共鸣，因为 {actor} 在「{title_anchor}」中把 AI、工作方式、"
                "学习成长或团队流程连接到可复用判断。"
            ),
            five_dimension_judgment=five_dimension_judgment,
            next_actions=[
                {
                    "action_type": "verify_source",
                    "priority": "high",
                    "action_zh": "先核对原始来源、证据摘录和人物归因，再决定是否发布或沉淀。",
                },
                {
                    "action_type": "technical_experiment" if "agent_pattern" in pattern_tags else "learning",
                    "priority": "medium",
                    "action_zh": "把这条信号转成一个小实验或学习主题，验证它是否能复用到自己的 AI-ROS 工作流。",
                },
            ],
            essence_analysis=essence_analysis,
            knowledge_deposit_value=knowledge_deposit_value,
            product_implication_zh=(
                f"产品启发：{actor} 在「{title_anchor}」中的信号提示，产品应把 AI 能力设计成可复核、"
                "可解释、能嵌入真实工作流的能力，而不是只展示模型输出。"
            ),
            technical_implication_zh=_technical_implication(title_anchor, pattern_tags),
            startup_implication_zh=(
                f"创业启发：可从「{title_anchor}」观察高频、重复、需要人工复核的团队流程，优先寻找能降低"
                "协作成本和判断成本的垂直 AI 工具机会。"
            ),
            pattern_tags=pattern_tags,
            decision_notes=(
                "进入长期知识库前，需要人工确认原始链接、证据摘录和人物归因；如果原文只是媒体转述，"
                "应标记为 media_summary 而不是 direct_quote。"
            ),
            reusable_principle="先把 AI 用在证据清晰、结果可复核的重复流程，再扩展到高风险判断。",
            confidence_reason="来源包含人物、组织、AI 主题、工作/学习影响以及可复用流程线索。",
            needs_review=False,
            generation_meta={
                "provider": "local",
                "model": "",
                "fallback_used": False,
                "reason": "local thought rules",
            },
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
            return not_generated_result("证据太薄或置信度不足，AI-ROS thought layer 未生成。")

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
        fallback = self.fallback_agent.analyze(thought_input)
        if _thought_result_has_generated_content(fallback):
            return ThoughtResult(
                resonance_reason_zh=fallback.resonance_reason_zh,
                five_dimension_judgment=fallback.five_dimension_judgment,
                next_actions=fallback.next_actions,
                essence_analysis=fallback.essence_analysis,
                knowledge_deposit_value=fallback.knowledge_deposit_value,
                product_implication_zh=fallback.product_implication_zh,
                technical_implication_zh=fallback.technical_implication_zh,
                startup_implication_zh=fallback.startup_implication_zh,
                pattern_tags=fallback.pattern_tags,
                decision_notes=fallback.decision_notes,
                reusable_principle=fallback.reusable_principle,
                confidence_reason=(
                    "Ollama Thought Agent 不可用或返回无效 JSON，已使用本地规则生成待复核 AI-ROS 草稿。"
                    f"原因：{last_exception}. {fallback.confidence_reason}"
                ),
                needs_review=True,
                generation_meta={
                    "provider": "local",
                    "model": "",
                    "fallback_used": True,
                    "requested_provider": "ollama",
                    "requested_model": self.model,
                    "reason": str(last_exception),
                },
            )
        return not_generated_result(f"Ollama Thought Agent 不可用或返回无效 JSON。原因：{last_exception}")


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


def _thought_result_has_generated_content(result: ThoughtResult) -> bool:
    return bool(
        result.resonance_reason_zh
        or result.five_dimension_judgment
        or result.next_actions
        or result.essence_analysis
        or result.knowledge_deposit_value
        or result.product_implication_zh
        or result.technical_implication_zh
        or result.startup_implication_zh
        or result.pattern_tags
        or result.decision_notes
        or result.reusable_principle
    )


def infer_pattern_tags(lowered_text: str) -> list[str]:
    tags: list[str] = []
    if any(term in lowered_text for term in ["agent", "agents", "autonomous"]):
        tags.append("agent_pattern")
    if any(term in lowered_text for term in ["workflow", "process", "review", "复核", "流程"]):
        tags.append("workflow_pattern")
    if any(term in lowered_text for term in ["prompt", "prompts", "提示词"]):
        tags.append("prompt_pattern")
    if any(term in lowered_text for term in ["architecture", "system", "infrastructure", "架构"]):
        tags.append("architecture_pattern")
    if any(term in lowered_text for term in ["memory", "knowledge", "知识", "复盘"]):
        tags.append("memory_pattern")
    if any(term in lowered_text for term in ["tool", "tools", "mcp", "工具"]):
        tags.append("tool_calling_pattern")
    if any(term in lowered_text for term in ["product", "user", "用户", "产品"]):
        tags.append("product_pattern")
    return tags[:4]


def build_local_five_dimension_judgment(
    thought_input: ThoughtInput,
    title_anchor: str,
    source_evidence: str,
) -> dict[str, dict[str, object]]:
    evidence_anchor = _title_anchor(source_evidence)
    return {
        "career": {
            "score": round(max(0.1, min(thought_input.confidence_score - 0.04, 0.95)), 2),
            "judgment_zh": "职业侧有参考价值。",
            "reason_zh": "它提示 AI 会改变岗位职责、协作方式或人工复核责任，需要进入职业观察清单。",
            "evidence_anchor": evidence_anchor,
        },
        "learning": {
            "score": round(max(0.1, min(thought_input.confidence_score, 0.95)), 2),
            "judgment_zh": "学习侧有参考价值。",
            "reason_zh": "它可以转化为工具使用、判断训练、复盘方法或 agent workflow 的学习主题。",
            "evidence_anchor": evidence_anchor,
        },
        "product": {
            "score": round(max(0.1, min(thought_input.confidence_score + 0.02, 0.95)), 2),
            "judgment_zh": "产品侧有较高参考价值。",
            "reason_zh": f"围绕「{title_anchor}」可以观察 AI 能力如何嵌入用户真实工作流和信任机制。",
            "evidence_anchor": evidence_anchor,
        },
        "technical": {
            "score": round(max(0.1, min(thought_input.confidence_score + 0.01, 0.95)), 2),
            "judgment_zh": "技术侧有较高参考价值。",
            "reason_zh": "它提示需要关注 agent 边界、workflow、工具调用、日志、评估和失败状态设计。",
            "evidence_anchor": evidence_anchor,
        },
        "startup": {
            "score": round(max(0.1, min(thought_input.confidence_score - 0.1, 0.95)), 2),
            "judgment_zh": "创业侧有观察价值。",
            "reason_zh": "它可能指向垂直团队中的重复复核流程、协作成本或判断成本下降机会。",
            "evidence_anchor": evidence_anchor,
        },
    }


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


def _technical_implication(title_anchor: str, pattern_tags: list[str]) -> str:
    if "agent_pattern" in pattern_tags:
        return (
            f"技术启发：围绕「{title_anchor}」应优先设计 agent 的输入证据、执行边界、人工复核点和失败状态，"
            "避免把不可验证判断隐藏在自动化流程里。"
        )
    if "workflow_pattern" in pattern_tags:
        return f"技术启发：围绕「{title_anchor}」应把流程拆成可观测步骤，记录输入、输出、审核和回滚路径。"
    return f"技术启发：围绕「{title_anchor}」应先抽取稳定模式，再决定是否进入架构、工具或知识库沉淀。"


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
