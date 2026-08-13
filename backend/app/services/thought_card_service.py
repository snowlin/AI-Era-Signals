from dataclasses import dataclass

from app.models import RawItem
from app.services.extraction import ExtractionResult
from app.services.thought_agent import ThoughtAgent, ThoughtInput, ThoughtResult, get_thought_agent


DEFAULT_KNOWLEDGE_EXPORT_STATUS = "needs_review"


@dataclass(frozen=True)
class ThoughtCardFields:
    product_implication_zh: str
    technical_implication_zh: str
    startup_implication_zh: str
    resonance_reason_zh: str
    five_dimension_judgment: dict[str, object]
    next_actions: list[dict[str, str]]
    essence_analysis: dict[str, object]
    knowledge_deposit_value: dict[str, object]
    pattern_tags: list[str]
    decision_notes: str
    reusable_principle: str
    generation_meta: dict[str, object]
    knowledge_export_status: str = DEFAULT_KNOWLEDGE_EXPORT_STATUS


def build_default_thought_card_fields(raw_item: RawItem, result: ExtractionResult) -> ThoughtCardFields:
    return ThoughtCardFields(
        product_implication_zh="",
        technical_implication_zh="",
        startup_implication_zh="",
        resonance_reason_zh="",
        five_dimension_judgment={},
        next_actions=[],
        essence_analysis={},
        knowledge_deposit_value={},
        pattern_tags=[],
        decision_notes="",
        reusable_principle="",
        generation_meta={
            "provider": "none",
            "model": "",
            "fallback_used": False,
            "reason": "thought fields not generated",
        },
    )


def build_thought_card_fields(
    raw_item: RawItem,
    result: ExtractionResult,
    *,
    person_name: str,
    organization: str,
    role_title: str,
    career_implication_zh: str,
    growth_implication_zh: str,
    thought_agent: ThoughtAgent | None = None,
    force: bool = False,
    user_analysis_prompt: str = "",
) -> ThoughtCardFields:
    agent = thought_agent or get_thought_agent()
    thought_input = ThoughtInput(
        person_name=person_name,
        organization=organization,
        role_title=role_title,
        title=raw_item.title,
        source_url=raw_item.source_url,
        viewpoint=result.viewpoint,
        summary_zh=result.summary_zh,
        career_implication_zh=career_implication_zh,
        growth_implication_zh=growth_implication_zh,
        evidence_excerpt=result.evidence_excerpt,
        raw_text=raw_item.raw_text,
        quote_type=result.quote_type,
        confidence_score=result.confidence_score,
        user_analysis_prompt=user_analysis_prompt.strip(),
    )
    try:
        thought = agent.analyze(thought_input, force=force)
    except TypeError:
        thought = agent.analyze(thought_input)
    has_no_reviewable_content = thought.needs_review and not _thought_result_has_generated_content(thought)
    if not _is_model_generated_thought(thought) or has_no_reviewable_content:
        return build_default_thought_card_fields(raw_item, result)
    return ThoughtCardFields(
        product_implication_zh=thought.product_implication_zh,
        technical_implication_zh=thought.technical_implication_zh,
        startup_implication_zh=thought.startup_implication_zh,
        resonance_reason_zh=thought.resonance_reason_zh,
        five_dimension_judgment=thought.five_dimension_judgment,
        next_actions=thought.next_actions,
        essence_analysis=thought.essence_analysis,
        knowledge_deposit_value=thought.knowledge_deposit_value,
        pattern_tags=thought.pattern_tags,
        decision_notes=thought.decision_notes,
        reusable_principle=thought.reusable_principle,
        generation_meta=thought.generation_meta,
    )


def _thought_result_has_generated_content(thought: ThoughtResult) -> bool:
    return bool(
        thought.resonance_reason_zh
        or thought.five_dimension_judgment
        or thought.next_actions
        or thought.essence_analysis
        or thought.knowledge_deposit_value
        or thought.product_implication_zh
        or thought.technical_implication_zh
        or thought.startup_implication_zh
        or thought.pattern_tags
        or thought.decision_notes
        or thought.reusable_principle
    )


def _is_model_generated_thought(thought: ThoughtResult) -> bool:
    meta = thought.generation_meta if isinstance(thought.generation_meta, dict) else {}
    provider = str(meta.get("provider") or "").lower().strip()
    fallback_used = bool(meta.get("fallback_used", False))
    return provider in {"ollama", "openai"} and not fallback_used
