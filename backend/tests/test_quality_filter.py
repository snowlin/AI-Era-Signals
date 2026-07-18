from app.models import Person
from app.services.quality_filter import assess_item_quality


def make_person(name: str = "Sam Altman", organization: str = "OpenAI") -> Person:
    return Person(
        id=1,
        name=name,
        slug=name.lower().replace(" ", "-"),
        organization=organization,
        role_title="CEO",
        role_source_url="https://example.test/source",
        last_verified_at="2026-07-17T00:00:00Z",
        tracking_keywords=[name, organization, f"{name} AI career"],
        tier="tier_1",
    )


def test_quality_filter_accepts_reliable_useful_work_signal() -> None:
    decision = assess_item_quality(
        make_person("Satya Nadella", "Microsoft"),
        title="Microsoft CEO Satya Nadella says AI is changing how workers learn",
        source_url="https://www.cnbc.com/2026/07/17/satya-nadella-ai-workers.html",
        raw_text="Satya Nadella said AI tools are changing work, learning, productivity, and employee skills.",
    )

    assert decision.is_useful is True
    assert decision.source_reliability == "high"
    assert decision.needs_review is False
    assert decision.quality_score >= 0.72
    assert "工作/学习" in decision.reason


def test_quality_filter_rejects_profile_pages_without_actionable_signal() -> None:
    decision = assess_item_quality(
        make_person("Fei-Fei Li", "Stanford University"),
        title="Fei-Fei Li - Encyclopedia Britannica",
        source_url="https://news.google.com/rss/articles/example",
        raw_text="Fei-Fei Li is a professor and computer scientist.",
    )

    assert decision.is_useful is False
    assert decision.source_reliability == "low"
    assert "人物资料" in decision.reason


def test_quality_filter_rejects_who_is_profile_titles() -> None:
    decision = assess_item_quality(
        make_person("Geoffrey Hinton", "University of Toronto"),
        title="Who Is Geoffrey Hinton? The Scientist Behind Deep Learning and the AI Revolution - Open Magazine",
        source_url="https://openmagazine.com/example/geoffrey-hinton",
        raw_text="The article introduces Geoffrey Hinton and his background in deep learning.",
    )

    assert decision.is_useful is False
    assert "人物资料" in decision.reason


def test_quality_filter_rejects_entertainment_or_meme_items() -> None:
    decision = assess_item_quality(
        make_person("Dario Amodei", "Anthropic"),
        title="Elon Musk, Sam Altman, Dario Amodei, and other AI leaders as Mean Girls characters",
        source_url="https://www.businessinsider.com/ai-leaders-mean-girls-characters",
        raw_text="A playful social media post imagines AI leaders as film characters.",
    )

    assert decision.is_useful is False
    assert "娱乐化" in decision.reason


def test_quality_filter_sends_medium_quality_items_to_review() -> None:
    decision = assess_item_quality(
        make_person("Reid Hoffman", "LinkedIn"),
        title="Reid Hoffman discusses AI and jobs in a podcast clip",
        source_url="https://example-news.test/reid-hoffman-ai-jobs",
        raw_text="Reid Hoffman discusses AI, jobs, work, and career changes in a podcast clip.",
    )

    assert decision.is_useful is True
    assert decision.source_reliability == "medium"
    assert decision.needs_review is True
    assert 0.5 <= decision.quality_score < 0.72
