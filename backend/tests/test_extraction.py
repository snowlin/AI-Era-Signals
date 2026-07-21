import json
from urllib.error import URLError

from app.services import extraction as extraction_module
from app.services.extraction import (
    LocalScoreAgent,
    MockExtractionService,
    OllamaScoreAgent,
    ScoreInput,
)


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


def test_extraction_can_use_model_generated_scores() -> None:
    class FixedScoreAgent:
        def score(self, score_input: ScoreInput):
            assert "AI tools" in score_input.raw_text
            return extraction_module.ScoreResult(
                career_relevance_score=0.73,
                growth_relevance_score=0.88,
                confidence_score=0.81,
            )

    result = MockExtractionService(score_agent=FixedScoreAgent()).extract(
        "AI tools are changing how employees learn new skills and improve work."
    )

    assert result.career_relevance_score == 0.73
    assert result.growth_relevance_score == 0.88
    assert result.confidence_score == 0.81


def test_ollama_score_agent_uses_local_model_response(monkeypatch) -> None:
    requests: list[dict[str, object]] = []

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def read(self) -> bytes:
            return json.dumps(
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "career_relevance_score": 0.67,
                                "growth_relevance_score": 0.91,
                                "confidence_score": 0.84,
                            }
                        )
                    }
                }
            ).encode("utf-8")

    def fake_urlopen(request, timeout):
        requests.append(
            {
                "full_url": request.full_url,
                "timeout": timeout,
                "payload": json.loads(request.data.decode("utf-8")),
            }
        )
        return FakeResponse()

    monkeypatch.setattr(extraction_module.request, "urlopen", fake_urlopen)

    result = OllamaScoreAgent(
        base_url="http://127.0.0.1:11434",
        model="gpt-oss:120b-cloud",
    ).score(
        ScoreInput(
            title="AI learning signal",
            raw_text="AI tools are changing how employees learn new skills and improve work.",
            evidence_excerpt="AI tools are changing how employees learn new skills and improve work.",
            viewpoint="AI tools are changing employee learning.",
            quote_type="media_summary",
        )
    )

    assert result.career_relevance_score == 0.67
    assert result.growth_relevance_score == 0.91
    assert result.confidence_score == 0.84
    assert requests[0]["full_url"] == "http://127.0.0.1:11434/api/chat"
    payload = requests[0]["payload"]
    assert payload["model"] == "gpt-oss:120b-cloud"
    assert "career_relevance_score" in payload["messages"][0]["content"]


def test_ollama_score_agent_falls_back_to_local_scores_when_unavailable(monkeypatch) -> None:
    def fake_urlopen(request, timeout):
        raise URLError("connection refused")

    monkeypatch.setattr(extraction_module.request, "urlopen", fake_urlopen)

    result = OllamaScoreAgent(
        base_url="http://127.0.0.1:11434",
        model="gpt-oss:120b-cloud",
    ).score(
        ScoreInput(
            title="AI learning signal",
            raw_text="AI tools are changing how employees learn new skills and improve work.",
            evidence_excerpt="AI tools are changing how employees learn new skills and improve work.",
            viewpoint="AI tools are changing employee learning.",
            quote_type="media_summary",
        )
    )

    assert result.career_relevance_score > 0.1
    assert result.growth_relevance_score > 0.1
    assert result.confidence_score > 0.1
