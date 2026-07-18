from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import ViewpointCard


def build_daily_markdown_report(
    db: Session,
    report_date: datetime | None = None,
    limit: int = 10,
) -> str:
    generated_at = report_date or datetime.now(UTC)
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .options(joinedload(ViewpointCard.person))
            .where(ViewpointCard.review_status == "approved")
            .order_by(
                ViewpointCard.career_relevance_score.desc(),
                ViewpointCard.growth_relevance_score.desc(),
                ViewpointCard.created_at.desc(),
            )
            .limit(limit)
        )
    )

    lines = [
        f"# AI Era Signals Daily Report - {generated_at.date().isoformat()}",
        "",
        "Only approved viewpoint cards are included. Scores are AI estimates, not facts.",
        "",
    ]
    if not cards:
        lines.append("No approved viewpoint cards are available for this report.")
        return "\n".join(lines).rstrip() + "\n"

    for index, card in enumerate(cards, start=1):
        person_name = card.person.name if card.person else f"Person #{card.person_id}"
        lines.extend(
            [
                f"## {index}. {person_name}",
                "",
                card.viewpoint,
                "",
                f"- summary_zh: {card.summary_zh}",
                f"- career_implication_zh: {card.career_implication_zh}",
                f"- growth_implication_zh: {card.growth_implication_zh}",
                f"- quote_type: {card.quote_type}",
                f"- career_relevance_score: {card.career_relevance_score:.2f}",
                f"- growth_relevance_score: {card.growth_relevance_score:.2f}",
                f"- confidence_score: {card.confidence_score:.2f}",
                f"- source: {card.source_url}",
                "",
                f"> {card.evidence_excerpt}",
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"
