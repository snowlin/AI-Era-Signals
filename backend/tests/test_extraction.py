from app.services.extraction import MockExtractionService


def test_extraction_uses_source_text_instead_of_placeholder_viewpoint() -> None:
    raw_text = (
        "Microsoft C.E.O. Satya Nadella says everyone is a stakeholder in A.I. "
        "as workers learn to use new tools."
    )

    result = MockExtractionService().extract(raw_text)

    assert result.is_relevant is True
    assert result.quote_type == "media_summary"
    assert result.viewpoint != "AI is changing how people work, learn, and plan career growth."
    assert "Satya Nadella" in result.viewpoint
    assert result.evidence_excerpt == raw_text


def test_extraction_treats_agi_as_ai_signal() -> None:
    raw_text = "Sam Altman shares five principles that guide our work on AGI."

    result = MockExtractionService().extract(raw_text)

    assert result.is_relevant is True
    assert result.viewpoint == raw_text


def test_extraction_scores_vary_with_signal_content() -> None:
    job_loss_text = (
        "Geoffrey Hinton said AI could replace many jobs and change how workers "
        "plan careers in the labor market."
    )
    learning_text = (
        "Satya Nadella said AI tools are changing how employees learn new skills "
        "and improve productivity at work."
    )

    job_loss = MockExtractionService().extract(job_loss_text)
    learning = MockExtractionService().extract(learning_text)

    assert job_loss.is_relevant is True
    assert learning.is_relevant is True
    assert (
        job_loss.career_relevance_score,
        job_loss.growth_relevance_score,
        job_loss.confidence_score,
    ) != (
        learning.career_relevance_score,
        learning.growth_relevance_score,
        learning.confidence_score,
    )
    assert job_loss.career_relevance_score > learning.career_relevance_score
    assert learning.growth_relevance_score > job_loss.growth_relevance_score
