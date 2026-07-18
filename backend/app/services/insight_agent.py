from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import re
from typing import Protocol
from urllib import request

from app.config import settings


GENERIC_CAREER_TEMPLATE = "该信号来自原始来源文本，适合先进入人工复核后再用于职业判断。"
GENERIC_GROWTH_TEMPLATE = "可结合原文判断其对学习主题、工具使用或技能变化的启发。"
OLLAMA_UNAVAILABLE_CAREER = "Ollama 未生成有效职业影响。请先在 Review 中核对来源证据，再决定是否发布。"
OLLAMA_UNAVAILABLE_GROWTH = "Ollama 未生成有效成长影响。请先在 Review 中核对来源证据，再补充学习或能力建议。"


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
            )
        except Exception:
            fallback = self.fallback_agent.analyze(insight_input)
            return InsightResult(
                career_implication_zh=fallback.career_implication_zh,
                growth_implication_zh=fallback.growth_implication_zh,
                confidence_reason=f"OpenAI 智能体不可用，已使用本地智能体。{fallback.confidence_reason}",
                needs_review=True,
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
                    "content": json.dumps(asdict(insight_input), ensure_ascii=False),
                },
            ],
            "options": {
                "temperature": 0.2,
                "num_predict": self.num_predict,
            },
        }
        try:
            req = request.Request(
                f"{self.base_url}/api/chat",
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
            content = _extract_ollama_content(response_payload)
            parsed = _parse_json_object(content)
            return InsightResult(
                career_implication_zh=_required_string(parsed, "career_implication_zh"),
                growth_implication_zh=_required_string(parsed, "growth_implication_zh"),
                confidence_reason=_required_string(parsed, "confidence_reason"),
                needs_review=bool(parsed["needs_review"]),
            )
        except Exception as exc:
            fallback = self.fallback_agent.analyze(insight_input)
            return InsightResult(
                career_implication_zh=OLLAMA_UNAVAILABLE_CAREER,
                growth_implication_zh=OLLAMA_UNAVAILABLE_GROWTH,
                confidence_reason=f"Ollama 智能体不可用，已使用本地规则回退。原因：{exc}. {fallback.confidence_reason}",
                needs_review=True,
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


INSIGHT_AGENT_INSTRUCTIONS = """
你是 AI Era Signals 的职业与成长洞察智能体。你的任务是把已抽取的真实来源证据，转化为中文的职业启示和成长启示。

规则：
1. 只能基于输入中的 title、viewpoint、evidence_excerpt、raw_text、person_name、organization、role_title 推断。
2. 不要编造事件、数字、职位变化、公司政策或未出现在证据中的结论。
3. career_implication_zh 聚焦职业判断：岗位、技能、行业、组织流程、风险或机会。
4. growth_implication_zh 聚焦个人成长：学习主题、工具练习、判断力、复盘方式或能力组合。
5. 如果证据太薄、来源只是一句泛泛标题，needs_review 必须为 true。
6. 两条启示都要具体、可执行，不能输出模板话术。
""".strip()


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
