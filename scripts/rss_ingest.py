import argparse
import csv
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from urllib.parse import quote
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
    # Use a standard user agent to avoid being blocked with 403 Forbidden
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout_seconds) as response:
        return response.read()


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
    urls = [*CURATED_FEED_URLS]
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


def process_feed_match(db, source: Source, person: Person, item: FeedItem) -> str:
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


def main() -> None:
    args = parse_args()

    create_db()
    db = SessionLocal()

    try:
        # Seed backend to make sure people and sources exist
        seed_database(db)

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
            source = db.scalar(select(Source).where(Source.url == feed_url))
            if not source:
                source = Source(
                    name=f"RSS: {feed_url}",
                    source_type="rss",
                    url=feed_url,
                    reliability_note="Automatically created RSS source.",
                )
                db.add(source)
                db.commit()
                db.refresh(source)

            print(f"Fetching RSS feed from: {feed_url} ...")
            items = load_feed_items(feed_url, args.limit, timeout_seconds=args.timeout_seconds)
            print(f"Found {len(items)} items in the RSS feed.")

            for item in items:
                full_text = f"{item.title} {item.description}"

                for person in people:
                    if matches_person(person, full_text):
                        existing = db.scalar(
                            select(RawItem).where(
                                RawItem.source_url == item.link,
                                RawItem.person_id == person.id,
                            )
                        )
                        if existing:
                            skipped_count += 1
                            continue

                        print(f"Matched keyword for '{person.name}': {item.title}")
                        outcome = process_feed_match(db, source, person, item)
                        if outcome == "filtered":
                            filtered_count += 1
                        elif outcome == "needs_review":
                            quality_review_count += 1
                            ingested_count += 1
                        else:
                            ingested_count += 1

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
