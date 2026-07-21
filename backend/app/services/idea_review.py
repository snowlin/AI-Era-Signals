from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import json
import re
from typing import Literal
from urllib import request

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import ViewpointCard


PreliminaryJudgment = Literal[
    "insufficient_evidence",
    "partially_supported",
    "partially_challenged",
    "worth_tracking",
    "not_relevant",
]


@dataclass(frozen=True)
class IdeaReviewInput:
    idea: str


@dataclass(frozen=True)
class FiveDimensionJudgment:
    score: int
    judgment_zh: str


@dataclass(frozen=True)
class MatchedSignal:
    viewpoint_card_id: int
    person_name: str
    organization: str
    viewpoint: str
    summary_zh: str
    evidence_excerpt: str
    source_url: str
    relevance_reason_zh: str


@dataclass(frozen=True)
class IdeaReviewResult:
    idea: str
    preliminary_judgment: PreliminaryJudgment
    summary_en: str
    summary_zh: str
    resonance_reason_zh: str
    five_dimension_judgment: dict[str, FiveDimensionJudgment]
    matched_signals: list[MatchedSignal]
    evidence_gaps_zh: list[str]
    next_actions_zh: list[str]
    knowledge_deposit_value_zh: str
    generation_meta: dict[str, object]


@dataclass(frozen=True)
class IdeaThoughtInput:
    idea: str
    matched_signals: list[MatchedSignal]


@dataclass(frozen=True)
class IdeaThoughtResult:
    preliminary_judgment: PreliminaryJudgment
    summary_en: str
    summary_zh: str
    resonance_reason_zh: str
    five_dimension_judgment: dict[str, FiveDimensionJudgment]
    evidence_gaps_zh: list[str]
    next_actions_zh: list[str]
    knowledge_deposit_value_zh: str
    generation_meta: dict[str, object]


def review_idea(db: Session, review_input: IdeaReviewInput, max_matches: int = 5) -> IdeaReviewResult:
    idea = _compact(review_input.idea)
    matches = _rank_matching_cards(db, idea, max_matches=max_matches)
    matched_signals = [_to_matched_signal(card, idea) for card in matches]
    if matched_signals:
        thought = get_idea_thought_agent().analyze(IdeaThoughtInput(idea=idea, matched_signals=matched_signals))
        generation_meta = thought.generation_meta
    else:
        thought = LocalIdeaThoughtAgent().analyze(IdeaThoughtInput(idea=idea, matched_signals=[]))
        generation_meta = {**thought.generation_meta, "skip_reason": "no_matched_signals"}
    return IdeaReviewResult(
        idea=idea,
        preliminary_judgment=thought.preliminary_judgment,
        summary_en=thought.summary_en,
        summary_zh=thought.summary_zh,
        resonance_reason_zh=thought.resonance_reason_zh,
        five_dimension_judgment=thought.five_dimension_judgment,
        matched_signals=matched_signals,
        evidence_gaps_zh=thought.evidence_gaps_zh,
        next_actions_zh=thought.next_actions_zh,
        knowledge_deposit_value_zh=thought.knowledge_deposit_value_zh,
        generation_meta={**generation_meta, "matched_count": len(matched_signals), "persisted": False},
    )


class LocalIdeaThoughtAgent:
    def __init__(
        self,
        *,
        fallback_used: bool = False,
        attempted_provider: str | None = None,
        error: str | None = None,
    ) -> None:
        self.fallback_used = fallback_used
        self.attempted_provider = attempted_provider
        self.error = error

    def analyze(self, thought_input: IdeaThoughtInput) -> IdeaThoughtResult:
        matched_count = len(thought_input.matched_signals)
        generated_at = datetime.now(UTC).isoformat()
        if matched_count == 0:
            result = IdeaThoughtResult(
                preliminary_judgment="insufficient_evidence",
                summary_en="Evidence insufficient. No approved signal card currently supports this idea.",
                summary_zh="证据不足。当前已审核信号中没有足够材料支持这个想法。",
                resonance_reason_zh="暂时没有足够证据判断这个想法是否与个人 AI-ROS 有共鸣。",
                five_dimension_judgment=_local_dimensions(matched_count),
                evidence_gaps_zh=[
                    "需要补充更直接的来源，例如人物原文、访谈、论文、产品发布或可信媒体报道。",
                    "需要确认这个想法是否真的属于 AI、工作、学习或个人研发体系相关问题。",
                ],
                next_actions_zh=[
                    "需要补充至少 1-3 条可核验来源，再重新评审。",
                    "先把想法拆成可验证假设：谁说过、在哪个场景、对什么人有影响。",
                ],
                knowledge_deposit_value_zh="暂不适合沉淀到 AI-ROS。先停留在待验证想法区。",
                generation_meta=_generation_meta(
                    generated_at,
                    provider="local_rules",
                    model="idea_review_local_rules_v1",
                    fallback_used=self.fallback_used,
                    attempted_provider=self.attempted_provider,
                    error=self.error,
                ),
            )
            return result

        judgment: PreliminaryJudgment = "partially_supported" if matched_count >= 2 else "worth_tracking"
        first_signal = thought_input.matched_signals[0]
        return IdeaThoughtResult(
            preliminary_judgment=judgment,
            summary_en="Existing approved signal cards provide partial evidence. Treat this as a review prompt, not a final truth claim.",
            summary_zh="已有审核信号提供了部分证据，但仍需要继续核对来源后再形成稳定判断。",
            resonance_reason_zh=(
                f"这个想法与 {first_signal.person_name} 的已审核信号产生共鸣，因为它触及 AI、工作方式、学习路径"
                "或个人研发判断之间的连接。"
            ),
            five_dimension_judgment=_local_dimensions(matched_count),
            evidence_gaps_zh=[
                "目前匹配来自已有信号卡，尚未针对这个想法做新的外部检索。",
                "需要补充反方证据，避免只看到支持这个想法的材料。",
            ],
            next_actions_zh=[
                "打开匹配来源，确认原文是否真的支持这个想法。",
                "把想法改写成 1 个可验证问题，再决定是否保存到 AI-ROS。",
            ],
            knowledge_deposit_value_zh="适合先沉淀为 AI-ROS 的候选观察卡，待来源核对后再进入知识库。",
            generation_meta=_generation_meta(
                generated_at,
                provider="local_rules",
                model="idea_review_local_rules_v1",
                fallback_used=self.fallback_used,
                attempted_provider=self.attempted_provider,
                error=self.error,
            ),
        )


class OllamaIdeaThoughtAgent:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float = 45.0,
        num_predict: int = 700,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.num_predict = num_predict

    def analyze(self, thought_input: IdeaThoughtInput) -> IdeaThoughtResult:
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": IDEA_THOUGHT_AGENT_INSTRUCTIONS},
                {"role": "user", "content": json.dumps(_thought_payload(thought_input), ensure_ascii=False)},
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
            parsed = _parse_json_object(_extract_ollama_content(response_payload))
            return IdeaThoughtResult(
                preliminary_judgment=_judgment(parsed.get("preliminary_judgment")),
                summary_en=_required_string(parsed, "summary_en"),
                summary_zh=_required_string(parsed, "summary_zh"),
                resonance_reason_zh=_required_string(parsed, "resonance_reason_zh"),
                five_dimension_judgment=_dimensions(parsed.get("five_dimension_judgment")),
                evidence_gaps_zh=_string_list(parsed.get("evidence_gaps_zh"), fallback=["需要补充更多可核验来源。"]),
                next_actions_zh=_string_list(parsed.get("next_actions_zh"), fallback=["先核对来源，再决定是否保存到 AI-ROS。"]),
                knowledge_deposit_value_zh=_required_string(parsed, "knowledge_deposit_value_zh"),
                generation_meta=_generation_meta(
                    datetime.now(UTC).isoformat(),
                    provider="ollama",
                    model=self.model,
                    fallback_used=False,
                    run_id=f"idea-{datetime.now(UTC).strftime('%Y%m%d%H%M%S%f')}",
                ),
            )
        except Exception as exc:
            return LocalIdeaThoughtAgent(
                fallback_used=True,
                attempted_provider="ollama",
                error=str(exc),
            ).analyze(thought_input)


def get_idea_thought_agent() -> LocalIdeaThoughtAgent | OllamaIdeaThoughtAgent:
    provider = settings.insight_agent_provider.lower().strip()
    if provider == "ollama" or provider == "auto":
        return OllamaIdeaThoughtAgent(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout_seconds=settings.ollama_timeout_seconds,
            num_predict=max(settings.ollama_num_predict, 700),
        )
    return LocalIdeaThoughtAgent()


def _rank_matching_cards(db: Session, idea: str, max_matches: int) -> list[ViewpointCard]:
    tokens = _tokens(idea)
    if not tokens:
        return []
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .options(joinedload(ViewpointCard.person), joinedload(ViewpointCard.raw_item))
            .where(ViewpointCard.review_status == "approved")
            .order_by(ViewpointCard.confidence_score.desc(), ViewpointCard.created_at.desc())
        )
    )
    scored = []
    for card in cards:
        haystack = _compact(
            " ".join(
                [
                    card.viewpoint,
                    card.summary_zh,
                    card.career_implication_zh,
                    card.growth_implication_zh,
                    card.evidence_excerpt,
                    card.raw_item.title if card.raw_item else "",
                    card.raw_item.raw_text if card.raw_item else "",
                ]
            )
        ).lower()
        score = sum(1 for token in tokens if token in haystack)
        if score > 0:
            scored.append((score, card.confidence_score, card))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [card for _, _, card in scored[:max_matches]]


def _to_matched_signal(card: ViewpointCard, idea: str) -> MatchedSignal:
    shared_terms = sorted(set(_tokens(idea)).intersection(_tokens(card.viewpoint)))
    reason = "这条信号与想法共享关键词，适合作为初步证据入口。"
    if shared_terms:
        reason = f"这条信号与想法共享关键词：{', '.join(shared_terms[:4])}。"
    return MatchedSignal(
        viewpoint_card_id=card.id,
        person_name=card.person.name,
        organization=card.person.organization,
        viewpoint=card.viewpoint,
        summary_zh=card.summary_zh,
        evidence_excerpt=card.evidence_excerpt,
        source_url=card.source_url,
        relevance_reason_zh=reason,
    )


def _tokens(text: str) -> list[str]:
    return [
        token
        for token in re.findall(r"[a-zA-Z][a-zA-Z0-9-]{2,}", text.lower())
        if token not in {"the", "and", "for", "with", "will", "can", "this", "that"}
    ]


def _compact(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _local_dimensions(matched_count: int) -> dict[str, FiveDimensionJudgment]:
    base_score = 35 if matched_count == 0 else min(88, 54 + matched_count * 10)
    return {
        "career": FiveDimensionJudgment(
            score=base_score,
            judgment_zh="职业侧有参考价值。" if matched_count else "职业侧证据不足。",
        ),
        "learning": FiveDimensionJudgment(
            score=min(92, base_score + 8),
            judgment_zh="学习侧适合继续拆成练习主题。" if matched_count else "学习侧需要更多材料。",
        ),
        "product": FiveDimensionJudgment(
            score=max(30, base_score - 8),
            judgment_zh="产品侧可作为需求观察。" if matched_count else "产品侧暂不沉淀。",
        ),
        "technical": FiveDimensionJudgment(
            score=max(30, base_score - 4),
            judgment_zh="技术侧可观察是否形成 agent workflow。" if matched_count else "技术侧缺少证据。",
        ),
        "startup": FiveDimensionJudgment(
            score=max(25, base_score - 14),
            judgment_zh="创业侧需要额外市场证据。" if matched_count else "创业侧暂不判断。",
        ),
    }


def _thought_payload(thought_input: IdeaThoughtInput) -> dict[str, object]:
    return {
        "idea": thought_input.idea,
        "allowed_preliminary_judgments": [
            "insufficient_evidence",
            "partially_supported",
            "partially_challenged",
            "worth_tracking",
            "not_relevant",
        ],
        "dimensions": ["career", "learning", "product", "technical", "startup"],
        "matched_signals": [asdict(signal) for signal in thought_input.matched_signals],
    }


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


def _string_list(value: object, *, fallback: list[str]) -> list[str]:
    if not isinstance(value, list):
        return fallback
    strings = [item.strip() for item in value if isinstance(item, str) and item.strip()]
    return strings or fallback


def _judgment(value: object) -> PreliminaryJudgment:
    allowed = {
        "insufficient_evidence",
        "partially_supported",
        "partially_challenged",
        "worth_tracking",
        "not_relevant",
    }
    if isinstance(value, str) and value in allowed:
        return value  # type: ignore[return-value]
    return "insufficient_evidence"


def _dimensions(value: object) -> dict[str, FiveDimensionJudgment]:
    if not isinstance(value, dict):
        return _local_dimensions(0)
    dimensions: dict[str, FiveDimensionJudgment] = {}
    for key in ["career", "learning", "product", "technical", "startup"]:
        raw_dimension = value.get(key)
        if isinstance(raw_dimension, dict):
            raw_score = raw_dimension.get("score")
            score = int(raw_score) if isinstance(raw_score, int | float) else 0
            dimensions[key] = FiveDimensionJudgment(
                score=max(0, min(100, score)),
                judgment_zh=_required_string(raw_dimension, "judgment_zh"),
            )
        else:
            dimensions[key] = FiveDimensionJudgment(score=0, judgment_zh="模型未生成该维度判断。")
    return dimensions


def _generation_meta(
    generated_at: str,
    *,
    provider: str,
    model: str,
    fallback_used: bool,
    run_id: str | None = None,
    attempted_provider: str | None = None,
    error: str | None = None,
) -> dict[str, object]:
    meta: dict[str, object] = {
        "provider": provider,
        "model": model,
        "generated_at": generated_at,
        "fallback_used": fallback_used,
        "run_id": run_id or f"idea-{datetime.now(UTC).strftime('%Y%m%d%H%M%S%f')}",
    }
    if attempted_provider:
        meta["attempted_provider"] = attempted_provider
    if error:
        meta["error"] = error
    return meta


IDEA_THOUGHT_AGENT_INSTRUCTIONS = """
你是 AI-ROS 的 Review Idea Thought Agent。你的任务不是判断一个想法绝对真假，而是基于已审核信号卡，帮助用户判断这个想法是否值得继续研究和沉淀。

硬性规则：
1. 只能使用输入中的 idea 和 matched_signals，不要编造外部事实、人物观点、来源或数字。
2. 如果 matched_signals 为空，preliminary_judgment 必须是 insufficient_evidence，并明确写“证据不足”。
3. preliminary_judgment 只能是 insufficient_evidence、partially_supported、partially_challenged、worth_tracking、not_relevant 之一。
4. five_dimension_judgment 必须包含 career、learning、product、technical、startup 五个维度。
5. 每个维度输出 score 0-100 和 judgment_zh。score 是 AI 判断强度，不是客观事实。
6. 输出必须是 JSON，不要 Markdown，不要额外解释。

输出字段：
- preliminary_judgment
- summary_en
- summary_zh
- resonance_reason_zh
- five_dimension_judgment
- evidence_gaps_zh
- next_actions_zh
- knowledge_deposit_value_zh
""".strip()
