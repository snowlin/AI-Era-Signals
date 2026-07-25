from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import re
from typing import Protocol
from urllib import request

from app.config import settings
from app.services.ollama_debug import log_ollama_failure, log_ollama_request, log_ollama_success, raise_if_ollama_strict
from app.services.observability import trace_ollama
from app.prompts import INSIGHT_AGENT_INSTRUCTIONS


GENERIC_CAREER_TEMPLATE = "该信号来自原始来源文本，适合先进入人工复核后再用于职业判断。"
GENERIC_GROWTH_TEMPLATE = "可结合原文判断其对学习主题、工具使用或技能变化的启发。"


@dataclass(frozen=True)
class InsightInput:
    person_name: str
    organization: str
    role_title: str
    title: str
    source_url: str
    viewpoint: str
    evidence_excerpt: str
    raw_text: str
    quote_type: str


@dataclass(frozen=True)
class InsightResult:
    career_implication_zh: str
    growth_implication_zh: str
    confidence_reason: str
    needs_review: bool
    generation_meta: dict[str, object] = field(default_factory=dict)


class InsightAgent(Protocol):
    def analyze(self, insight_input: InsightInput) -> InsightResult:
        ...


class LocalInsightAgent:
    def analyze(self, insight_input: InsightInput) -> InsightResult:
        evidence = _compact(
            " ".join(
                [
                    insight_input.title,
                    insight_input.viewpoint,
                    insight_input.evidence_excerpt,
                    insight_input.raw_text[:700],
                ]
            )
        )
        lowered = evidence.lower()
        thin_evidence = _word_count(evidence) < 12 or len(insight_input.evidence_excerpt.strip()) < 40

        career = self._career_implication(insight_input, lowered)
        growth = self._growth_implication(insight_input, lowered)
        reason = (
            "证据较短或缺少可核验上下文，需要人工复核。"
            if thin_evidence
            else "证据包含人物、组织、来源标题以及 AI 对工作或学习的影响线索。"
        )
        return InsightResult(
            career_implication_zh=career,
            growth_implication_zh=growth,
            confidence_reason=reason,
            needs_review=thin_evidence,
            generation_meta={
                "provider": "local",
                "model": "",
                "fallback_used": False,
                "reason": "local insight rules",
            },
        )

    def _career_implication(self, insight_input: InsightInput, lowered: str) -> str:
        actor = f"{insight_input.person_name}（{insight_input.organization} {insight_input.role_title}）"
        title_anchor = _title_anchor(insight_input.title)
        if any(term in lowered for term in ["entry-level", "junior", "graduate", "intern"]):
            return (
                f"{actor} 在「{title_anchor}」中的信号指向入门岗位被 AI 工具重塑，职业判断应重点看基础执行任务、"
                "代码/内容产出与人工监督职责如何重新分配。"
            )
        if any(term in lowered for term in ["job", "jobs", "worker", "workers", "labor", "workforce"]):
            return (
                f"{actor} 在「{title_anchor}」中的信号直接涉及岗位与劳动力变化，应跟踪相关角色是否从单纯执行转向 "
                "AI 协作、质量把关和流程设计。"
            )
        if any(term in lowered for term in ["productivity", "workplace", "employee", "employees"]):
            return (
                f"{actor} 在「{title_anchor}」中的信号更偏向组织生产率和工作方式变化，适合评估团队流程、绩效指标"
                "和岗位能力模型是否会被 AI 重新定义。"
            )
        return (
            f"{actor} 在「{title_anchor}」中的信号来自可核验来源，但职业含义仍需结合原文判断具体岗位、行业"
            "和技能责任的变化。"
        )

    def _growth_implication(self, insight_input: InsightInput, lowered: str) -> str:
        title_anchor = _title_anchor(insight_input.title)
        if any(term in lowered for term in ["coding", "code", "developer", "software"]):
            return f"成长侧可围绕「{title_anchor}」优先训练 AI 编程工具使用、结果校验、需求拆解和代码审查能力。"
        if any(term in lowered for term in ["tool", "tools", "supervision", "supervise"]):
            return f"成长侧可围绕「{title_anchor}」练习 AI 工具使用、监督输出质量和把任务拆成可验证步骤。"
        if any(term in lowered for term in ["learn", "learning", "skill", "skills", "education", "training"]):
            return f"成长侧可围绕「{title_anchor}」关注学习路径和技能组合变化，把 AI 素养、领域判断和持续复盘纳入日常训练。"
        return f"成长侧可以先围绕「{title_anchor}」建立观察清单，再决定是否转化为具体学习主题或工具练习。"


class OpenAIInsightAgent:
    def __init__(
        self,
        api_key: str,
        model: str,
        fallback_agent: InsightAgent | None = None,
    ) -> None:
        self.model = model
        self.fallback_agent = fallback_agent or LocalInsightAgent()
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key)

    def analyze(self, insight_input: InsightInput) -> InsightResult:
        try:
            response = self.client.responses.create(
                model=self.model,
                instructions=INSIGHT_AGENT_INSTRUCTIONS,
                input=[
                    {
                        "role": "user",
                        "content": json.dumps(asdict(insight_input), ensure_ascii=False),
                    }
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "ai_era_signal_insight",
                        "strict": True,
                        "schema": INSIGHT_SCHEMA,
                    }
                },
            )
            payload = json.loads(response.output_text)
            return InsightResult(
                career_implication_zh=payload["career_implication_zh"],
                growth_implication_zh=payload["growth_implication_zh"],
                confidence_reason=payload["confidence_reason"],
                needs_review=payload["needs_review"],
                generation_meta={
                    "provider": "openai",
                    "model": self.model,
                    "fallback_used": False,
                    "reason": "openai insight agent",
                },
            )
        except Exception as exc:
            fallback = self.fallback_agent.analyze(insight_input)
            return InsightResult(
                career_implication_zh=fallback.career_implication_zh,
                growth_implication_zh=fallback.growth_implication_zh,
                confidence_reason=f"OpenAI 智能体不可用，已使用本地智能体。{fallback.confidence_reason}",
                needs_review=True,
                generation_meta={
                    "provider": "local",
                    "model": "",
                    "fallback_used": True,
                    "requested_provider": "openai",
                    "requested_model": self.model,
                    "reason": str(exc),
                },
            )


class OllamaInsightAgent:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float = 45.0,
        num_predict: int = 360,
        fallback_agent: InsightAgent | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.num_predict = num_predict
        self.fallback_agent = fallback_agent or LocalInsightAgent()

    def analyze(self, insight_input: InsightInput) -> InsightResult:
        user_content = (
            "请仔细分析以下输入的信号事实，严格按照 System Prompt 中的核心规则与输出格式生成 JSON：\n\n"
            f"### 1. 来源基本信息\n"
            f"- 人物与机构: {insight_input.person_name} ({insight_input.organization} {insight_input.role_title})\n"
            f"- 标题: {insight_input.title}\n"
            f"- 来源 URL: {insight_input.source_url}\n\n"
            f"### 2. 观点与证据文本\n"
            f"- 核心观点 (viewpoint): {insight_input.viewpoint}\n"
            f"- 证据摘录 (evidence_excerpt): {insight_input.evidence_excerpt}\n"
            f"- 原始文本 (raw_text): {insight_input.raw_text[:800]}\n\n"
            "注意：若原文未提及职业或个人成长，请客观写明未提及，绝对禁止脑补虚构细节！"
        )
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "messages": [
                {
                    "role": "system",
                    "content": INSIGHT_AGENT_INSTRUCTIONS,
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
            "insight",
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
                with trace_ollama("insight", self.model, payload["messages"], payload["options"]) as trace_ctx:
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
                log_ollama_success("insight", response_chars=len(content))
                parsed = _parse_json_object(content)
                return InsightResult(
                    career_implication_zh=_required_string(parsed, "career_implication_zh"),
                    growth_implication_zh=_required_string(parsed, "growth_implication_zh"),
                    confidence_reason=_required_string(parsed, "confidence_reason"),
                    needs_review=bool(parsed["needs_review"]),
                    generation_meta={
                        "provider": "ollama",
                        "model": self.model,
                        "fallback_used": False,
                        "reason": "ollama insight agent",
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

        log_ollama_failure("insight", error=last_exception or Exception("Ollama insight agent failed"))
        raise_if_ollama_strict("insight", last_exception or Exception("Ollama insight agent failed"))
        fallback = self.fallback_agent.analyze(insight_input)
        return InsightResult(
            career_implication_zh=fallback.career_implication_zh,
            growth_implication_zh=fallback.growth_implication_zh,
            confidence_reason=f"Ollama 智能体不可用，已使用本地规则回退。原因：{last_exception}. {fallback.confidence_reason}",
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


def get_insight_agent() -> InsightAgent:
    provider = settings.insight_agent_provider.lower().strip()
    if provider == "local":
        return LocalInsightAgent()
    if provider == "openai" or (provider == "auto" and settings.openai_api_key):
        try:
            return OpenAIInsightAgent(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
            )
        except Exception:
            return LocalInsightAgent()
    if provider in {"ollama", "auto"}:
        return OllamaInsightAgent(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout_seconds=settings.ollama_timeout_seconds,
            num_predict=settings.ollama_num_predict,
        )
    return LocalInsightAgent()


def _compact(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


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
        raise ValueError("Agent response must be a JSON object")
    return payload


def _required_string(payload: dict[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Agent response missing non-empty string field: {key}")
    return value.strip()



INSIGHT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "career_implication_zh": {"type": "string"},
        "growth_implication_zh": {"type": "string"},
        "confidence_reason": {"type": "string"},
        "needs_review": {"type": "boolean"},
    },
    "required": [
        "career_implication_zh",
        "growth_implication_zh",
        "confidence_reason",
        "needs_review",
    ],
}
