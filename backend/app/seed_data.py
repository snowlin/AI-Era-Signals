from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Person, RawItem, Source, ViewpointCard


VERIFIED_AT = datetime(2026, 7, 17, tzinfo=UTC)

CURATED_PEOPLE = [
    (
        "Sam Altman",
        "sam-altman",
        "OpenAI",
        "CEO",
        "tier_1",
        "https://openai.com/index/review-completed-altman-brockman-to-continue-to-lead-openai/",
    ),
    (
        "Dario Amodei",
        "dario-amodei",
        "Anthropic",
        "CEO",
        "tier_1",
        "https://www.anthropic.com/news/statement-dario-amodei-american-ai-leadership",
    ),
    (
        "Jensen Huang",
        "jensen-huang",
        "NVIDIA",
        "CEO",
        "tier_1",
        "https://nvidianews.nvidia.com/bios/jensen-huang",
    ),
    (
        "Demis Hassabis",
        "demis-hassabis",
        "Google DeepMind",
        "CEO",
        "tier_1",
        "https://deepmind.google/about/",
    ),
    (
        "Satya Nadella",
        "satya-nadella",
        "Microsoft",
        "Chairman and CEO",
        "tier_1",
        "https://news.microsoft.com/source/exec/satya-nadella/",
    ),
    (
        "Sundar Pichai",
        "sundar-pichai",
        "Google and Alphabet",
        "CEO",
        "tier_1",
        "https://blog.google/authors/sundar-pichai/",
    ),
    (
        "Mustafa Suleyman",
        "mustafa-suleyman",
        "Microsoft AI",
        "CEO",
        "tier_1",
        "https://blogs.microsoft.com/blog/author/mustafasuleyman/",
    ),
    (
        "Mark Zuckerberg",
        "mark-zuckerberg",
        "Meta",
        "Founder and CEO",
        "tier_1",
        "https://investor.atmeta.com/leadership-and-governance/",
    ),
    ("Elon Musk", "elon-musk", "xAI", "Founder", "tier_1", "https://x.ai/company"),
    (
        "Andrew Ng",
        "andrew-ng",
        "DeepLearning.AI",
        "Founder",
        "key_figure",
        "https://www.coursera.org/instructor/andrewng",
    ),
    ("Andrej Karpathy", "andrej-karpathy", "Eureka Labs", "Founder", "key_figure", "https://eurekalabs.ai/"),
    (
        "Ethan Mollick",
        "ethan-mollick",
        "Wharton",
        "Professor",
        "key_figure",
        "https://mgmt.wharton.upenn.edu/profile/emollick/",
    ),
    (
        "Geoffrey Hinton",
        "geoffrey-hinton",
        "University of Toronto",
        "Professor Emeritus",
        "key_figure",
        "https://www.cs.toronto.edu/~hinton/",
    ),
    ("Yann LeCun", "yann-lecun", "Meta AI", "Chief AI Scientist", "key_figure", "https://yann.lecun.com/"),
    (
        "Fei-Fei Li",
        "fei-fei-li",
        "Stanford University",
        "Professor",
        "key_figure",
        "https://profiles.stanford.edu/fei-fei-li",
    ),
    (
        "Aravind Srinivas",
        "aravind-srinivas",
        "Perplexity",
        "CEO",
        "key_figure",
        "https://www.linkedin.com/in/aravind-srinivas-16051987",
    ),
    (
        "Ilya Sutskever",
        "ilya-sutskever",
        "Safe Superintelligence",
        "Co-Founder",
        "key_figure",
        "https://ssi.inc/",
    ),
    (
        "Reid Hoffman",
        "reid-hoffman",
        "LinkedIn and Inflection AI",
        "Co-Founder and Investor",
        "key_figure",
        "https://www.reidhoffman.org/",
    ),
    (
        "Erik Brynjolfsson",
        "erik-brynjolfsson",
        "Stanford University",
        "Professor",
        "key_figure",
        "https://economics.stanford.edu/people/erik-brynjolfsson",
    ),
    (
        "David Autor",
        "david-autor",
        "MIT",
        "Professor",
        "key_figure",
        "https://economics.mit.edu/people/faculty/david-h-autor",
    ),
    (
        "AI Community & GitHub",
        "ai-community",
        "Open Source & Industry",
        "Community Signals",
        "community",
        "https://github.com/trending",
    ),
]


def seed_people(db: Session) -> list[Person]:
    people: list[Person] = []
    for name, slug, organization, role_title, tier, role_source_url in CURATED_PEOPLE:
        tracking_keywords = [name, organization, f"{name} AI career"]
        existing = db.scalar(select(Person).where(Person.slug == slug))
        if existing:
            existing.name = name
            existing.organization = organization
            existing.role_title = role_title
            existing.role_source_url = role_source_url
            existing.last_verified_at = VERIFIED_AT
            existing.tracking_keywords = tracking_keywords
            existing.tier = tier
            people.append(existing)
            continue
        person = Person(
            name=name,
            slug=slug,
            organization=organization,
            role_title=role_title,
            role_source_url=role_source_url,
            last_verified_at=VERIFIED_AT,
            tracking_keywords=tracking_keywords,
            tier=tier,
        )
        db.add(person)
        people.append(person)
    db.commit()
    for person in people:
        db.refresh(person)
    return people


def seed_manual_source(db: Session) -> Source:
    existing = db.scalar(select(Source).where(Source.source_type == "manual"))
    if existing:
        return existing
    source = Source(
        name="Manual submissions",
        source_type="manual",
        url="manual://local",
        reliability_note="User-submitted source items for local testing.",
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


def remove_placeholder_viewpoints(db: Session) -> None:
    placeholder_viewpoints = [
        "AI is changing how people work, learn, and plan career growth.",
        "AI may affect career planning, but attribution is unclear.",
    ]
    placeholder_raw_ids = select(RawItem.id).where(
        RawItem.source_url.in_(["https://example.com/ai-career", "https://example.com/uncertain"]),
        RawItem.raw_text.in_(
            [
                "AI will change how people work, learn, and plan career growth.",
                "AI could change work and learning, according to an unclear summary.",
            ]
        ),
    )
    db.execute(
        delete(ViewpointCard).where(
            (ViewpointCard.viewpoint.in_(placeholder_viewpoints))
            | (ViewpointCard.raw_item_id.in_(placeholder_raw_ids))
        )
    )
    db.execute(delete(RawItem).where(RawItem.id.in_(placeholder_raw_ids)))
    db.commit()


def seed_database(db: Session) -> None:
    seed_people(db)
    seed_manual_source(db)
    remove_placeholder_viewpoints(db)
