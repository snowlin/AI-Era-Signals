import argparse
import csv
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
import http.cookiejar
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from urllib.parse import quote, urlparse
import urllib.request
import re

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select
from app.database import SessionLocal, create_db
from app.models import Person, Source, RawItem
from app.seed_data import seed_database
from app.services.ingestion import ManualRawItemInput, ingest_manual_raw_item
from app.services.quality_filter import assess_item_quality


CURATED_FEED_URLS = [
    "https://openai.com/news/rss.xml",
    "https://blogs.nvidia.com/feed/",
    "https://blog.google/rss/",
    "https://deepmind.google/blog/rss.xml",
    "https://news.mit.edu/rss/topic/artificial-intelligence2",
    "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml",
    # 方案 A: Show HN 开发者自研项目与新颖点子 (官方 Algolia API 超快抓取)
    "https://hn.algolia.com/api/v1/search?query=Show+HN+AI&tags=story",
    "https://hn.algolia.com/api/v1/search?query=Show+HN+Agent&tags=story",
    "https://hn.algolia.com/api/v1/search?query=Show+HN+LLM&tags=story",
    # 方案 B: 高赞爆款 (Points >= 20) 深度讨论与实践步骤
    "https://hn.algolia.com/api/v1/search?query=AI+architecture&numericFilters=points%3E%3D20&tags=story",
    "https://hn.algolia.com/api/v1/search?query=AI+workflow&numericFilters=points%3E%3D20&tags=story",
    "https://hn.algolia.com/api/v1/search?query=AI+best+practices&numericFilters=points%3E%3D20&tags=story",
    "https://hn.algolia.com/api/v1/search?query=agent+framework&numericFilters=points%3E%3D20&tags=story",
    # 方案 C: AI 应用工程与前端/技术实践结合
    "https://hn.algolia.com/api/v1/search?query=AI+engineering&numericFilters=points%3E%3D20&tags=story",
    "https://hn.algolia.com/api/v1/search?query=LLM+UI&tags=story",
    "https://hn.algolia.com/api/v1/search?query=TypeScript+AI&tags=story",
    "https://hn.algolia.com/api/v1/search?query=WebGPU+AI&tags=story",
    "https://www.techdirt.com/feed/",
]

RESEARCH_VALIDATION_FEED_URLS = [
    # Wiley journal RSS only. Do not crawl Wiley article pages or PDFs without TDM/API authorization.
    "https://onlinelibrary.wiley.com/rss/journal/30673941",
]

GITHUB_AI_FEED_URLS = [
    "https://hnrss.org/newest?q=github+AI+stars&points=15",
    "https://hnrss.org/newest?q=github+agent&points=15",
    "https://hnrss.org/newest?q=github+llm+ui&points=15",
]

DEFAULT_SOURCE_MANIFEST = PROJECT_ROOT / "docs" / "source-account-manifest.csv"


@dataclass(frozen=True)
class FeedItem:
    title: str
    link: str
    description: str
    published_at: datetime | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest articles from an RSS feed for tracked figures.")
    parser.add_argument("--url", action="append", default=[], help="URL of an RSS/Atom feed to parse. Repeatable.")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Ingest explicit, curated, tracked-person news, and no-cost discovery feeds.",
    )
    parser.add_argument("--curated", action="store_true", help="Ingest the built-in curated AI/news feeds.")
    parser.add_argument("--github", action="store_true", help="Ingest GitHub Trending and High-Star AI repo feeds.")
    parser.add_argument(
        "--person-news",
        action="store_true",
        help="Add Google News RSS search feeds for each tracked person.",
    )
    parser.add_argument(
        "--free-sources",
        action="store_true",
        help="Add no-cost discovery feeds: curated RSS, Google News, GDELT RSS, Reddit RSS, arXiv Atom, and manifest feeds.",
    )
    parser.add_argument(
        "--manifest-only",
        action="store_true",
        help="Only ingest sources listed in the source manifest.",
    )
    parser.add_argument(
        "--source-manifest",
        default=str(DEFAULT_SOURCE_MANIFEST),
        help="CSV manifest with manually verified feeds and YouTube channel IDs.",
    )
    parser.add_argument("--limit", type=int, default=50, help="Maximum number of newest feed items to inspect.")
    parser.add_argument("--max-feeds", type=int, default=0, help="Maximum number of feeds to fetch. 0 means no cap.")
    parser.add_argument("--timeout-seconds", type=float, default=10.0, help="Network timeout per feed request.")
    return parser.parse_args()


def fetch_rss_feed(url: str, timeout_seconds: float = 10.0) -> bytes:
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
        "DNT": "1",
    }
    req = urllib.request.Request(url, headers=headers)
    opener = build_anonymous_feed_opener()
    with opener.open(req, timeout=timeout_seconds) as response:
        return response.read()


def build_anonymous_feed_opener() -> urllib.request.OpenerDirector:
    cookie_jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))


def google_news_feed_url(query: str) -> str:
    query = quote(query)
    return f"https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"


def gdelt_rss_url(query: str) -> str:
    return f"https://api.gdeltproject.org/api/v2/doc/doc?query={quote(query)}&mode=ArtList&format=rss"


def reddit_search_rss_url(query: str) -> str:
    return f"https://www.reddit.com/search.rss?q={quote(query)}&sort=new"


def arxiv_atom_url(query: str) -> str:
    return (
        "http://export.arxiv.org/api/query"
        f"?search_query={quote(query)}&sortBy=submittedDate&sortOrder=descending&max_results=25"
    )


def youtube_channel_rss_url(channel_id: str) -> str:
    return f"https://www.youtube.com/feeds/videos.xml?channel_id={quote(channel_id.strip())}"


def github_owner_atom_url(owner: str) -> str:
    return f"https://github.com/{quote(owner.strip())}.atom"


def semantic_scholar_author_papers_url(author_id: str) -> str:
    author_id = quote(author_id.strip())
    fields = "title,url,abstract,year,venue"
    return f"https://api.semanticscholar.org/graph/v1/author/{author_id}/papers?fields={fields}&limit=20"


def source_type_for_feed_url(feed_url: str) -> str:
    hostname = urlparse(feed_url).hostname or ""
    normalized_url = feed_url.rstrip("/")
    if normalized_url in RESEARCH_VALIDATION_FEED_URLS or hostname == "onlinelibrary.wiley.com":
        return "research_validation"
    if hostname in {"hnrss.org", "news.ycombinator.com", "hn.algolia.com"}:
        return "community_discussion"
    if hostname.endswith("techdirt.com"):
        return "media_analysis"
    return "rss"


def person_news_queries(person: Person) -> list[str]:
    return [
        f'"{person.name}" AI',
        f'"{person.name}" "{person.organization}" AI',
        f'"{person.name}" AI career OR work OR jobs OR learning',
    ]


def build_person_feed_urls(people: list[Person]) -> list[str]:
    urls: list[str] = []
    for person in people:
        urls.extend(google_news_feed_url(query) for query in person_news_queries(person))
    return list(dict.fromkeys(urls))


def person_free_source_queries(person: Person) -> list[str]:
    return [
        f'"{person.name}" AI career OR work OR jobs OR learning',
        f'"{person.name}" "{person.organization}" AI work OR jobs',
    ]


def build_no_cost_discovery_feed_urls(people: list[Person]) -> list[str]:
    urls = [*CURATED_FEED_URLS, *RESEARCH_VALIDATION_FEED_URLS]
    for person in people:
        for query in person_free_source_queries(person):
            urls.append(google_news_feed_url(query))
            urls.append(gdelt_rss_url(query))
            urls.append(reddit_search_rss_url(query))

        arxiv_query = f'all:"{person.name}" AND (all:AI OR cat:cs.AI OR cat:cs.LG)'
        urls.append(arxiv_atom_url(arxiv_query))

    return list(dict.fromkeys(urls))


def split_multi_value(value: str) -> list[str]:
    values: list[str] = []
    for part in re.split(r"[;|\n]", value):
        cleaned = part.strip()
        if cleaned:
            values.append(cleaned)
    return values


def load_source_account_feeds(manifest_path: str | Path | None) -> list[str]:
    if not manifest_path:
        return []

    path = Path(manifest_path)
    if not path.exists():
        return []

    urls: list[str] = []
    with path.open(newline="", encoding="utf-8") as manifest_file:
        reader = csv.DictReader(manifest_file)
        for row in reader:
            for field_name in ("official_blog_feed_url", "google_alert_feed_url"):
                value = (row.get(field_name) or "").strip()
                if value:
                    urls.append(value)

            for channel_id in split_multi_value(row.get("youtube_channel_ids") or ""):
                urls.append(youtube_channel_rss_url(channel_id))

            for github_owner in split_multi_value(row.get("github_owner") or ""):
                urls.append(github_owner_atom_url(github_owner))

            arxiv_query = (row.get("arxiv_author_query") or "").strip()
            if arxiv_query:
                urls.append(arxiv_atom_url(arxiv_query))

            for author_id in split_multi_value(row.get("semantic_scholar_author_id") or ""):
                urls.append(semantic_scholar_author_papers_url(author_id))

    return list(dict.fromkeys(urls))


def collect_feed_urls(args: argparse.Namespace, people: list[Person]) -> list[str]:
    urls = [*args.url]
    include_all = getattr(args, "all", False)
    include_free_sources = getattr(args, "free_sources", False) or include_all
    manifest_urls = load_source_account_feeds(getattr(args, "source_manifest", None))
    if getattr(args, "manifest_only", False):
        urls.extend(manifest_urls)
        return limit_feed_urls(args, urls)

    if args.curated or include_all:
        urls.extend(CURATED_FEED_URLS)
    if getattr(args, "github", False) or include_all:
        urls.extend(GITHUB_AI_FEED_URLS)
    if args.person_news or include_all:
        urls.extend(build_person_feed_urls(people))
    if include_free_sources:
        urls.extend(manifest_urls)
        urls.extend(build_no_cost_discovery_feed_urls(people))
    return limit_feed_urls(args, urls)


def limit_feed_urls(args: argparse.Namespace, urls: list[str]) -> list[str]:
    deduped_urls = list(dict.fromkeys(urls))
    max_feeds = getattr(args, "max_feeds", 0)
    if max_feeds and max_feeds > 0:
        return deduped_urls[:max_feeds]
    return deduped_urls


def parse_feed_items(xml_data: bytes) -> list[FeedItem]:
    stripped_data = xml_data.lstrip()
    if stripped_data.startswith(b"{") or stripped_data.startswith(b"["):
        try:
            payload = json.loads(stripped_data)
            if isinstance(payload, dict) and "hits" in payload:
                return parse_hn_algolia_items(payload)
        except Exception:
            pass
        return parse_semantic_scholar_items(stripped_data)

    root = ET.fromstring(xml_data)
    rss_items = [
        FeedItem(
            title=(item.findtext("title") or "").strip(),
            link=(item.findtext("link") or "").strip(),
            description=(item.findtext("description") or "").strip(),
            published_at=parse_feed_datetime(
                item.findtext("pubDate")
                or item.findtext("published")
                or item.findtext("updated")
                or item.findtext("dc:date", namespaces={"dc": "http://purl.org/dc/elements/1.1/"})
            ),
        )
        for item in root.findall(".//item")
    ]
    if rss_items:
        return rss_items

    namespace = {"atom": "http://www.w3.org/2005/Atom"}
    atom_items: list[FeedItem] = []
    for entry in root.findall(".//atom:entry", namespace):
        link_el = entry.find("atom:link", namespace)
        atom_items.append(
            FeedItem(
                title=(entry.findtext("atom:title", default="", namespaces=namespace) or "").strip(),
                link=(link_el.get("href") if link_el is not None else "").strip(),
                description=(
                    entry.findtext("atom:summary", default="", namespaces=namespace)
                    or entry.findtext("atom:content", default="", namespaces=namespace)
                    or ""
                ).strip(),
                published_at=parse_feed_datetime(
                    entry.findtext("atom:published", default="", namespaces=namespace)
                    or entry.findtext("atom:updated", default="", namespaces=namespace)
                ),
            )
        )
    return atom_items


def parse_hn_algolia_items(payload: dict) -> list[FeedItem]:
    hits = payload.get("hits", []) if isinstance(payload, dict) else []
    items: list[FeedItem] = []
    for hit in hits:
        title = (hit.get("title") or "").strip()
        if not title:
            continue
        story_id = hit.get("objectID") or hit.get("story_id")
        hn_url = f"https://news.ycombinator.com/item?id={story_id}" if story_id else ""
        link = (hit.get("url") or hn_url or "").strip()
        if not link:
            continue
        points = hit.get("points", 0)
        num_comments = hit.get("num_comments", 0)
        story_text = (hit.get("story_text") or "").strip()

        description = f"Points: {points} | Comments: {num_comments}. {story_text}"
        published_at = parse_feed_datetime(hit.get("created_at"))

        items.append(
            FeedItem(
                title=title,
                link=link,
                description=description,
                published_at=published_at,
            )
        )
    return items


def parse_semantic_scholar_items(json_data: bytes) -> list[FeedItem]:
    payload = json.loads(json_data)
    papers = payload.get("data", []) if isinstance(payload, dict) else []
    items: list[FeedItem] = []
    for paper in papers:
        title = (paper.get("title") or "").strip()
        if not title:
            continue

        link = (paper.get("url") or "").strip()
        venue = str(paper.get("venue") or "").strip()
        year = str(paper.get("year") or "").strip()
        abstract = (paper.get("abstract") or "").strip()
        metadata = " ".join(part for part in [venue, year] if part)
        description = ". ".join(part for part in [metadata, abstract] if part)
        items.append(FeedItem(title=title, link=link, description=description))

    return items


def parse_feed_datetime(value: str | None) -> datetime | None:
    cleaned = (value or "").strip()
    if not cleaned:
        return None
    try:
        parsed = parsedate_to_datetime(cleaned)
    except (TypeError, ValueError):
        try:
            parsed = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def load_feed_items(feed_url: str, limit: int, timeout_seconds: float = 10.0) -> list[FeedItem]:
    try:
        xml_data = fetch_rss_feed(feed_url, timeout_seconds=timeout_seconds)
        return parse_feed_items(xml_data)[:limit]
    except Exception as exc:
        print(f"Skipping feed {feed_url}: {exc}")
        return []


def matches_person(person: Person, text: str) -> bool:
    return contains_phrase(text, person.name)


def contains_phrase(text: str, phrase: str) -> bool:
    normalized_phrase = " ".join(re.escape(part) for part in phrase.split())
    pattern = rf"(?<![A-Za-z0-9]){normalized_phrase}(?![A-Za-z0-9])"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def source_item_exists(db, source_url: str) -> bool:
    try:
        exists = db.scalar(select(RawItem.id).where(RawItem.source_url == source_url)) is not None
        if hasattr(db, "commit"):
            db.commit()
        return exists
    except Exception:
        if hasattr(db, "rollback"):
            db.rollback()
        return False


import time
from sqlalchemy.exc import OperationalError


def process_feed_match(
    db_or_source_id,
    source_or_person_id,
    person_or_item,
    item: FeedItem | None = None,
) -> str:
    if item is not None:
        db = db_or_source_id
        source = source_or_person_id
        person = person_or_item
        return _do_process_feed_match(db, source, person, item)

    source_id = db_or_source_id
    person_id = source_or_person_id
    actual_item = person_or_item

    for attempt in range(5):
        session = SessionLocal()
        try:
            source = session.get(Source, source_id)
            person = session.get(Person, person_id)
            if not source or not person:
                return "filtered"
            outcome = _do_process_feed_match(session, source, person, actual_item)
            session.commit()
            return outcome
        except OperationalError as exc:
            try:
                session.rollback()
            except Exception:
                pass
            if "locked" in str(exc) and attempt < 4:
                time.sleep(0.5 * (attempt + 1))
            else:
                raise
        finally:
            session.close()
    return "filtered"


def _do_process_feed_match(db, source: Source, person: Person, item: FeedItem) -> str:
    if source_item_exists(db, item.link):
        print(f"Skipped duplicate source item: {item.title}")
        return "duplicate"

    raw_text = item.description if item.description else item.title
    quality = assess_item_quality(
        person=person,
        title=item.title,
        source_url=item.link,
        raw_text=raw_text,
    )
    if not quality.is_useful:
        print(f"Filtered low-quality item for '{person.name}': {item.title} ({quality.reason})")
        return "filtered"

    raw_item, card = ingest_manual_raw_item(
        db,
        ManualRawItemInput(
            person_id=person.id,
            source_id=source.id,
            title=item.title,
            source_url=item.link,
            raw_text=raw_text,
            published_at=item.published_at,
        ),
    )
    if card is not None and quality.needs_review:
        card.review_status = "pending"
        raw_item.status = "needs_review"
        db.commit()
        return "needs_review"
    return "ingested"


def get_or_create_source_id(feed_url: str, expected_source_type: str) -> int:
    for attempt in range(5):
        session = SessionLocal()
        try:
            source = session.scalar(select(Source).where(Source.url == feed_url))
            if not source:
                source = Source(
                    name=f"RSS: {feed_url}",
                    source_type=expected_source_type,
                    url=feed_url,
                    reliability_note="Automatically created RSS source.",
                )
                session.add(source)
                session.commit()
                session.refresh(source)
            elif source.source_type != expected_source_type:
                source.source_type = expected_source_type
                session.commit()
                session.refresh(source)
            return source.id
        except OperationalError as exc:
            try:
                session.rollback()
            except Exception:
                pass
            if "locked" in str(exc) and attempt < 4:
                time.sleep(0.5 * (attempt + 1))
            else:
                raise
        finally:
            session.close()
    raise RuntimeError("Failed to obtain source ID")


def main() -> None:
    args = parse_args()

    create_db()
    db = SessionLocal()

    try:
        # Seed backend to make sure people and sources exist
        for attempt in range(5):
            try:
                seed_database(db)
                break
            except OperationalError as exc:
                if "locked" in str(exc) and attempt < 4:
                    try:
                        db.rollback()
                    except Exception:
                        pass
                    time.sleep(0.5 * (attempt + 1))
                else:
                    raise

        people = list(db.scalars(select(Person)))
        print(f"Loaded {len(people)} tracked figures.")
        feed_urls = collect_feed_urls(args, people)
        if not feed_urls:
            raise SystemExit(
                "Provide at least one --url, --curated, --person-news, --free-sources, --manifest-only, or --all."
            )
        ingested_count = 0
        skipped_count = 0
        filtered_count = 0
        quality_review_count = 0

        for feed_url in feed_urls:
            expected_source_type = source_type_for_feed_url(feed_url)
            source_id = get_or_create_source_id(feed_url, expected_source_type)

            print(f"Fetching RSS feed from: {feed_url} ...")
            items = load_feed_items(feed_url, args.limit, timeout_seconds=args.timeout_seconds)
            print(f"Found {len(items)} items in the RSS feed.")

            community_person = next((p for p in people if p.slug == "ai-community"), None)
            specific_people = [p for p in people if p.slug != "ai-community"]

            for item in items:
                full_text = f"{item.title} {item.description}"
                matched_any = False

                for person in specific_people:
                    if matches_person(person, full_text):
                        matched_any = True
                        if source_item_exists(db, item.link):
                            skipped_count += 1
                            continue

                        print(f"Matched keyword for '{person.name}': {item.title}")
                        outcome = process_feed_match(source_id, person.id, item)
                        if outcome == "duplicate":
                            skipped_count += 1
                        elif outcome == "filtered":
                            filtered_count += 1
                        elif outcome == "needs_review":
                            quality_review_count += 1
                            ingested_count += 1
                        else:
                            ingested_count += 1

                if not matched_any and community_person is not None:
                    if source_item_exists(db, item.link):
                        skipped_count += 1
                        continue

                    outcome = process_feed_match(source_id, community_person.id, item)
                    if outcome == "duplicate":
                        skipped_count += 1
                    elif outcome == "filtered":
                        filtered_count += 1
                    elif outcome == "needs_review":
                        quality_review_count += 1
                        ingested_count += 1
                        print(f"Matched community signal for review ('{community_person.name}'): {item.title}")
                    elif outcome == "ingested":
                        ingested_count += 1
                        print(f"Matched community signal ('{community_person.name}'): {item.title}")

        print(
            "Ingestion complete. Ingested: {ingested}, Sent to review: {review}, "
            "Filtered: {filtered}, Skipped (duplicates): {skipped}".format(
                ingested=ingested_count,
                review=quality_review_count,
                filtered=filtered_count,
                skipped=skipped_count,
            )
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()
