from pathlib import Path
from datetime import UTC, datetime
import importlib.util

from app.models import Person
from app.services.quality_filter import QualityDecision


SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "rss_ingest.py"
SPEC = importlib.util.spec_from_file_location("rss_ingest", SCRIPT_PATH)
assert SPEC is not None
rss_ingest = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(rss_ingest)


def make_person(name: str, organization: str) -> Person:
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


def test_rss_matching_requires_person_name_not_organization_only() -> None:
    person = make_person("Sam Altman", "OpenAI")

    assert rss_ingest.matches_person(person, "OpenAI launches a new model") is False
    assert rss_ingest.matches_person(person, "Sam Altman returns as CEO") is True


def test_rss_matching_does_not_match_short_organization_substrings() -> None:
    person = make_person("David Autor", "MIT")

    assert rss_ingest.matches_person(person, "Extensions and limitations of the neural GPU") is False
    assert rss_ingest.matches_person(person, "David Autor discusses AI and labor") is True


def test_parse_feed_items_supports_rss_and_atom() -> None:
    rss_xml = b"""
    <rss><channel><item><title>Sam Altman update</title><link>https://example.test/rss</link><description>RSS body</description><pubDate>Mon, 20 Jul 2026 08:37:00 GMT</pubDate></item></channel></rss>
    """
    atom_xml = b"""
    <feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Satya Nadella update</title><link href="https://example.test/atom" /><summary>Atom body</summary><published>2026-07-19T12:15:00Z</published></entry></feed>
    """

    assert rss_ingest.parse_feed_items(rss_xml) == [
        rss_ingest.FeedItem(
            "Sam Altman update",
            "https://example.test/rss",
            "RSS body",
            datetime(2026, 7, 20, 8, 37, tzinfo=UTC),
        )
    ]
    assert rss_ingest.parse_feed_items(atom_xml) == [
        rss_ingest.FeedItem(
            "Satya Nadella update",
            "https://example.test/atom",
            "Atom body",
            datetime(2026, 7, 19, 12, 15, tzinfo=UTC),
        )
    ]


def test_collect_feed_urls_accepts_curated_and_explicit_urls() -> None:
    args = type("Args", (), {"url": ["https://example.test/custom.xml"], "curated": True, "person_news": False})()

    urls = rss_ingest.collect_feed_urls(args, [])

    assert "https://example.test/custom.xml" in urls
    assert rss_ingest.CURATED_FEED_URLS[0] in urls


def test_collect_feed_urls_can_add_person_news_feeds() -> None:
    args = type("Args", (), {"url": [], "curated": False, "person_news": True, "all": False})()
    person = make_person("Dario Amodei", "Anthropic")

    urls = rss_ingest.collect_feed_urls(args, [person])

    assert "https://news.google.com/rss/search?q=%22Dario%20Amodei%22%20AI&hl=en-US&gl=US&ceid=US:en" in urls
    assert "https://news.google.com/rss/search?q=%22Dario%20Amodei%22%20%22Anthropic%22%20AI&hl=en-US&gl=US&ceid=US:en" in urls
    assert any("career" in url and "learning" in url for url in urls)


def test_build_person_feed_urls_expands_each_tracked_person() -> None:
    people = [
        make_person("Sam Altman", "OpenAI"),
        make_person("Satya Nadella", "Microsoft"),
    ]

    urls = rss_ingest.build_person_feed_urls(people)

    assert any("%22Sam%20Altman%22%20AI" in url for url in urls)
    assert any("%22Sam%20Altman%22%20%22OpenAI%22%20AI" in url for url in urls)
    assert any("%22Satya%20Nadella%22%20AI" in url for url in urls)
    assert any("%22Satya%20Nadella%22%20%22Microsoft%22%20AI" in url for url in urls)
    assert len(urls) == len(set(urls))


def test_collect_feed_urls_all_includes_curated_and_person_feeds() -> None:
    args = type("Args", (), {"url": ["https://example.test/custom.xml"], "curated": False, "person_news": False, "all": True})()
    person = make_person("Jensen Huang", "NVIDIA")

    urls = rss_ingest.collect_feed_urls(args, [person])

    assert "https://example.test/custom.xml" in urls
    assert rss_ingest.CURATED_FEED_URLS[0] in urls
    assert any("%22Jensen%20Huang%22%20AI" in url for url in urls)
    assert any("%22Jensen%20Huang%22%20%22NVIDIA%22%20AI" in url for url in urls)


def test_collect_feed_urls_free_sources_adds_no_cost_discovery_feeds() -> None:
    args = type(
        "Args",
        (),
        {
            "url": [],
            "curated": False,
            "person_news": False,
            "free_sources": True,
            "all": False,
            "source_manifest": None,
        },
    )()
    person = make_person("Geoffrey Hinton", "University of Toronto")

    urls = rss_ingest.collect_feed_urls(args, [person])

    assert rss_ingest.CURATED_FEED_URLS[0] in urls
    assert any(url.startswith("https://news.google.com/rss/search") for url in urls)
    assert any("api.gdeltproject.org/api/v2/doc/doc" in url and "format=rss" in url for url in urls)
    assert any(url.startswith("https://www.reddit.com/search.rss") for url in urls)
    assert any(url.startswith("http://export.arxiv.org/api/query") for url in urls)
    assert "https://onlinelibrary.wiley.com/rss/journal/30673941" in urls
    assert not any("api.x.com" in url or "tiktokapis.com" in url for url in urls)


def test_wiley_feed_is_classified_as_research_validation_source() -> None:
    assert rss_ingest.source_type_for_feed_url("https://onlinelibrary.wiley.com/rss/journal/30673941") == (
        "research_validation"
    )
    assert rss_ingest.source_type_for_feed_url("https://onlinelibrary.wiley.com/rss/journal/example/") == (
        "research_validation"
    )
    assert rss_ingest.source_type_for_feed_url("https://openai.com/news/rss.xml") == "rss"
    assert rss_ingest.source_type_for_feed_url("https://hnrss.org/newest?q=AI&points=50") == "community_discussion"
    assert rss_ingest.source_type_for_feed_url("https://www.techdirt.com/feed/") == "media_analysis"


def test_load_source_account_feeds_reads_manual_manifest(tmp_path) -> None:
    manifest = tmp_path / "source-account-manifest.csv"
    manifest.write_text(
        "\n".join(
            [
                (
                    "person_slug,official_blog_feed_url,google_alert_feed_url,youtube_channel_ids,"
                    "github_owner,arxiv_author_query,semantic_scholar_author_id"
                ),
                (
                    "sam-altman,https://example.test/blog.xml,https://example.test/alert.xml,"
                    "UC123; UC456,openai,all:Sam Altman AND all:AI,12345"
                ),
            ]
        )
    )

    urls = rss_ingest.load_source_account_feeds(manifest)

    assert "https://example.test/blog.xml" in urls
    assert "https://example.test/alert.xml" in urls
    assert "https://www.youtube.com/feeds/videos.xml?channel_id=UC123" in urls
    assert "https://www.youtube.com/feeds/videos.xml?channel_id=UC456" in urls
    assert "https://github.com/openai.atom" in urls
    assert any(url.startswith("http://export.arxiv.org/api/query") for url in urls)
    assert "https://api.semanticscholar.org/graph/v1/author/12345/papers?fields=title,url,abstract,year,venue&limit=20" in urls


def test_parse_feed_items_supports_semantic_scholar_json() -> None:
    json_data = b"""
    {
      "data": [
        {
          "title": "AI tools and changing workforce skills",
          "url": "https://www.semanticscholar.org/paper/example",
          "abstract": "The paper studies how AI tools change workforce learning and skills.",
          "year": 2026,
          "venue": "Example Venue"
        }
      ]
    }
    """

    assert rss_ingest.parse_feed_items(json_data) == [
        rss_ingest.FeedItem(
            "AI tools and changing workforce skills",
            "https://www.semanticscholar.org/paper/example",
            "Example Venue 2026. The paper studies how AI tools change workforce learning and skills.",
        )
    ]


def test_collect_feed_urls_free_sources_can_include_manual_manifest(tmp_path) -> None:
    manifest = tmp_path / "source-account-manifest.csv"
    manifest.write_text(
        "\n".join(
            [
                "person_slug,official_blog_feed_url,google_alert_feed_url,youtube_channel_ids",
                "andrew-ng,https://example.test/andrew.xml,,UC789",
            ]
        )
    )
    args = type(
        "Args",
        (),
        {
            "url": [],
            "curated": False,
            "person_news": False,
            "free_sources": True,
            "all": False,
            "source_manifest": str(manifest),
        },
    )()

    urls = rss_ingest.collect_feed_urls(args, [make_person("Andrew Ng", "DeepLearning.AI")])

    assert "https://example.test/andrew.xml" in urls
    assert "https://www.youtube.com/feeds/videos.xml?channel_id=UC789" in urls


def test_collect_feed_urls_manifest_only_uses_manual_sources(tmp_path) -> None:
    manifest = tmp_path / "source-account-manifest.csv"
    manifest.write_text(
        "\n".join(
            [
                "person_slug,official_blog_feed_url,google_alert_feed_url,youtube_channel_ids,github_owner",
                "sam-altman,https://example.test/blog.xml,,UC123,openai",
            ]
        )
    )
    args = type(
        "Args",
        (),
        {
            "url": [],
            "curated": False,
            "person_news": False,
            "free_sources": False,
            "manifest_only": True,
            "all": False,
            "source_manifest": str(manifest),
        },
    )()

    urls = rss_ingest.collect_feed_urls(args, [make_person("Sam Altman", "OpenAI")])

    assert urls == [
        "https://example.test/blog.xml",
        "https://www.youtube.com/feeds/videos.xml?channel_id=UC123",
        "https://github.com/openai.atom",
    ]


def test_collect_feed_urls_free_sources_prioritizes_manifest_before_discovery(tmp_path) -> None:
    manifest = tmp_path / "source-account-manifest.csv"
    manifest.write_text(
        "\n".join(
            [
                "person_slug,official_blog_feed_url",
                "sam-altman,https://example.test/blog.xml",
            ]
        )
    )
    args = type(
        "Args",
        (),
        {
            "url": [],
            "curated": False,
            "person_news": False,
            "free_sources": True,
            "manifest_only": False,
            "all": False,
            "source_manifest": str(manifest),
            "max_feeds": 2,
        },
    )()

    urls = rss_ingest.collect_feed_urls(args, [make_person("Sam Altman", "OpenAI")])

    assert urls == [
        "https://example.test/blog.xml",
        rss_ingest.CURATED_FEED_URLS[0],
    ]


def test_collect_feed_urls_can_limit_total_feeds_for_smoke_runs() -> None:
    args = type(
        "Args",
        (),
        {
            "url": ["https://example.test/custom.xml"],
            "curated": False,
            "person_news": False,
            "free_sources": True,
            "all": False,
            "source_manifest": None,
            "max_feeds": 3,
        },
    )()

    urls = rss_ingest.collect_feed_urls(args, [make_person("Sam Altman", "OpenAI")])

    assert urls == [
        "https://example.test/custom.xml",
        rss_ingest.CURATED_FEED_URLS[0],
        rss_ingest.CURATED_FEED_URLS[1],
    ]


def test_load_feed_items_returns_empty_list_when_feed_fetch_fails(monkeypatch) -> None:
    def fail_fetch(_: str) -> bytes:
        raise OSError("network failed")

    monkeypatch.setattr(rss_ingest, "fetch_rss_feed", fail_fetch)

    assert rss_ingest.load_feed_items("https://example.test/feed.xml", limit=10) == []


def test_fetch_rss_feed_uses_request_timeout(monkeypatch) -> None:
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self) -> bytes:
            return b"<rss />"

    class FakeOpener:
        def open(self, request, timeout):
            captured["request"] = request
            captured["timeout"] = timeout
            return FakeResponse()

    monkeypatch.setattr(rss_ingest.urllib.request, "build_opener", lambda *_: FakeOpener())

    assert rss_ingest.fetch_rss_feed("https://example.test/feed.xml", timeout_seconds=7) == b"<rss />"
    assert captured["timeout"] == 7


def test_fetch_rss_feed_uses_fresh_anonymous_opener_per_request(monkeypatch) -> None:
    openers = []
    handler_names = []

    class FakeResponse:
        def __init__(self, body: bytes):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self) -> bytes:
            return self.body

    class FakeOpener:
        def __init__(self):
            openers.append(self)

        def open(self, request, timeout):
            assert "Cookie" not in request.headers
            assert request.headers["Cache-control"] == "no-cache"
            return FakeResponse(f"<rss>{len(openers)}</rss>".encode())

    def fake_build_opener(*handlers):
        handler_names.append([type(handler).__name__ for handler in handlers])
        return FakeOpener()

    monkeypatch.setattr(rss_ingest.urllib.request, "build_opener", fake_build_opener)

    first = rss_ingest.fetch_rss_feed("https://example.test/feed.xml")
    second = rss_ingest.fetch_rss_feed("https://example.test/feed.xml")

    assert first == b"<rss>1</rss>"
    assert second == b"<rss>2</rss>"
    assert len(openers) == 2
    assert openers[0] is not openers[1]
    assert all("HTTPCookieProcessor" in names for names in handler_names)


def test_useful_feed_item_runs_ingestion(monkeypatch) -> None:
    person = make_person("Satya Nadella", "Microsoft")
    item = rss_ingest.FeedItem(
        title="Satya Nadella says AI changes how workers learn",
        link="https://www.cnbc.com/satya-ai-workers.html",
        description="Satya Nadella said AI tools change work, learning, and employee skills.",
        published_at=datetime(2026, 7, 20, 8, 37, tzinfo=UTC),
    )
    calls = []

    class FakeDB:
        def scalar(self, _statement):
            return None

    class FakeSource:
        id = 7

    def fake_ingest(db, manual_item):
        calls.append((db, manual_item))
        return object(), None

    monkeypatch.setattr(rss_ingest, "ingest_manual_raw_item", fake_ingest)

    outcome = rss_ingest.process_feed_match(FakeDB(), FakeSource(), person, item)

    assert outcome == "ingested"
    assert len(calls) == 1
    assert calls[0][1].person_id == person.id
    assert calls[0][1].published_at == datetime(2026, 7, 20, 8, 37, tzinfo=UTC)


def test_feed_item_is_skipped_when_source_url_already_ingested_for_another_person(monkeypatch) -> None:
    person = make_person("Geoffrey Hinton", "University of Toronto")
    item = rss_ingest.FeedItem(
        title="Three Ways to Think About AI and Jobs",
        link="https://www.reddit.com/r/example/comments/abc/three_ways_to_think_about_ai_and_jobs/",
        description="Geoffrey Hinton and Dario Amodei are mentioned in an article about AI and jobs.",
    )
    calls = []

    class FakeDB:
        def scalar(self, _statement):
            return object()

    class FakeSource:
        id = 7

    def fake_ingest(*_):
        calls.append("called")
        return object(), None

    monkeypatch.setattr(rss_ingest, "ingest_manual_raw_item", fake_ingest)

    outcome = rss_ingest.process_feed_match(FakeDB(), FakeSource(), person, item)

    assert outcome == "duplicate"
    assert calls == []


def test_low_quality_feed_item_is_filtered_before_ingestion(monkeypatch) -> None:
    person = make_person("Fei-Fei Li", "Stanford University")
    item = rss_ingest.FeedItem(
        title="Fei-Fei Li - Encyclopedia Britannica",
        link="https://news.google.com/rss/articles/example",
        description="Fei-Fei Li is a professor and computer scientist.",
    )
    calls = []

    class FakeDB:
        def scalar(self, _statement):
            return None

    class FakeSource:
        id = 7

    monkeypatch.setattr(rss_ingest, "ingest_manual_raw_item", lambda *_: calls.append("called"))

    outcome = rss_ingest.process_feed_match(FakeDB(), FakeSource(), person, item)

    assert outcome == "filtered"
    assert calls == []


def test_medium_quality_feed_item_marks_card_for_review(monkeypatch) -> None:
    person = make_person("Reid Hoffman", "LinkedIn")
    item = rss_ingest.FeedItem(
        title="Reid Hoffman discusses AI and jobs in a podcast clip",
        link="https://example-news.test/reid-hoffman-ai-jobs",
        description="Reid Hoffman discusses AI, jobs, work, and career changes in a podcast clip.",
    )

    class FakeDB:
        def __init__(self):
            self.committed = False

        def scalar(self, _statement):
            return None

        def commit(self):
            self.committed = True

    class FakeSource:
        id = 7

    class FakeRawItem:
        status = "processed"

    class FakeCard:
        review_status = "approved"

    def fake_quality(**_):
        return QualityDecision(True, 0.61, "medium", "来源可靠性中等", True)

    monkeypatch.setattr(rss_ingest, "assess_item_quality", fake_quality)
    monkeypatch.setattr(rss_ingest, "ingest_manual_raw_item", lambda *_: (FakeRawItem(), FakeCard()))

    db = FakeDB()
    outcome = rss_ingest.process_feed_match(db, FakeSource(), person, item)

    assert outcome == "needs_review"
    assert db.committed is True
