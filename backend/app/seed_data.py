from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Person, RawItem, Source, ViewpointCard


VERIFIED_AT = datetime(2026, 7, 17, tzinfo=UTC)
YAO_CLASS_VERIFIED_AT = datetime(2026, 7, 25, tzinfo=UTC)
CHINA_LEARNING_VERIFIED_AT = datetime(2026, 7, 26, tzinfo=UTC)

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
        "Andrew Chi-Chih Yao",
        "andrew-chi-chih-yao",
        "Tsinghua University",
        "Dean, College of AI",
        "yao_class",
        "https://cqi.tsinghua.edu.cn/en/People/Faculty/yaoqizhi.htm",
    ),
    (
        "Shunyu Yao",
        "shunyu-yao",
        "Tencent",
        "Chief AI Scientist",
        "yao_class",
        "https://www.thepaper.cn/newsDetail_forward_32195162",
    ),
    (
        "Lijie Chen",
        "lijie-chen",
        "UC Berkeley",
        "Assistant Professor",
        "yao_class",
        "https://chen-lijie.github.io/",
    ),
    (
        "Dingli Yu",
        "dingli-yu",
        "OpenAI",
        "Member of Technical Staff",
        "yao_class",
        "https://dingliyu.net/",
    ),
    (
        "Zuofan Wu",
        "zuofan-wu",
        "DeepSeek AI",
        "DeepSeek-R1 Research Contributor",
        "yao_class",
        "https://doi.org/10.1038/s41586-025-09422-z",
    ),
    (
        "Zhizhou Ren",
        "zhizhou-ren",
        "DeepSeek AI",
        "Researcher",
        "yao_class",
        "https://www.alphaxiv.org/researchers/zhizhou-ren",
    ),
    (
        "Huiwen Chang",
        "huiwen-chang",
        "Meta",
        "AI Researcher",
        "yao_class",
        "https://www.linkedin.com/in/huiwen-chang-999962156",
    ),
    (
        "Peilin Zhong",
        "peilin-zhong",
        "Google Research",
        "Research Scientist",
        "yao_class",
        "https://www.cs.columbia.edu/~peilin/",
    ),
    (
        "Yuqing Ai",
        "yuqing-ai",
        "Meta",
        "AI Researcher",
        "yao_class",
        "https://www.linkedin.com/in/yuqing-ai-abb239277",
    ),
    (
        "Tiancheng Lou",
        "tiancheng-lou",
        "Pony.ai",
        "Founder and CTO",
        "yao_class",
        "https://www.pony.ai/story",
    ),
    (
        "Yin Qi",
        "yin-qi",
        "Megvii",
        "Co-Founder",
        "yao_class",
        "https://www.megvii.com/news_detail/id/116",
    ),
    (
        "Wenbin Tang",
        "wenbin-tang",
        "Megvii",
        "Co-Founder and CTO",
        "yao_class",
        "https://www.megvii.com/news_detail/id/116",
    ),
    (
        "Yang Mu",
        "yang-mu",
        "Megvii",
        "Co-Founder",
        "yao_class",
        "https://www.megvii.com/news_detail/id/116",
    ),
    (
        "Danqi Chen",
        "danqi-chen",
        "Princeton University / Thinking Machines Lab",
        "Associate Professor; Member of Technical Staff on sabbatical",
        "yao_class",
        "https://www.cs.princeton.edu/~danqic/",
    ),
    (
        "Rong Ge",
        "rong-ge",
        "Duke University",
        "Professor of Computer Science",
        "yao_class",
        "https://scholars.duke.edu/person/rongge",
    ),
    (
        "Tengyu Ma",
        "tengyu-ma",
        "Stanford University",
        "Assistant Professor of Computer Science",
        "yao_class",
        "https://ai.stanford.edu/~tengyuma/",
    ),
    (
        "Yuanming Hu",
        "yuanming-hu",
        "Meshy AI",
        "Founder and CEO",
        "yao_class",
        "https://yuanming.taichi.graphics/",
    ),
    (
        "Liang Wenfeng",
        "liang-wenfeng",
        "DeepSeek AI",
        "Founder",
        "china_ai_learning_matrix",
        "https://www.ehangzhou.gov.cn/2025-01/22/c_292410.htm",
    ),
    (
        "Lu Qi",
        "lu-qi",
        "MiraclePlus",
        "Founder and CEO",
        "china_ai_learning_matrix",
        "https://cdss.berkeley.edu/qi-lu",
    ),
    (
        "Wang Xiaochuan",
        "wang-xiaochuan",
        "Baichuan AI",
        "Founder and CEO",
        "china_ai_learning_matrix",
        "https://www.baichuan-ai.com/",
    ),
    (
        "Yang Zhilin",
        "yang-zhilin",
        "Moonshot AI",
        "Founder and CEO",
        "china_ai_learning_matrix",
        "https://www.thewirechina.com/2025/09/28/who-is-moonshot-ai/",
    ),
    (
        "Yan Junjie",
        "yan-junjie",
        "MiniMax",
        "Founder, Chairman, CEO and CTO",
        "china_ai_learning_matrix",
        "https://ir.minimax.io/corporate-information/management",
    ),
    (
        "Wang Xingxing",
        "wang-xingxing",
        "Unitree Robotics",
        "Founder and CEO",
        "china_ai_learning_matrix",
        "https://www.unitree.com/about/",
    ),
    (
        "Zhang Bo",
        "zhang-bo",
        "Tsinghua University",
        "Professor and Academician",
        "china_ai_learning_matrix",
        "https://www.cs.tsinghua.edu.cn/info/1121/3552.htm",
    ),
    (
        "Zhang Linfeng",
        "zhang-linfeng",
        "DP Technology",
        "Founder and Chief Scientist",
        "china_ai_learning_matrix",
        "https://www.dp.tech/about",
    ),
    (
        "Wang Haifeng",
        "wang-haifeng",
        "Baidu",
        "Chief Technology Officer",
        "china_ai_learning_matrix",
        "https://haifengwang.net/",
    ),
    (
        "Xu Li",
        "xu-li",
        "SenseTime",
        "Co-Founder, Executive Chairman and CEO",
        "china_ai_learning_matrix",
        "https://www.sensetime.com/en/investor_corp_governance",
    ),
    (
        "Zhu Xiaohu",
        "zhu-xiaohu",
        "GSR Ventures China",
        "Managing Partner",
        "china_ai_learning_matrix",
        "https://gsrventureschina.com/team",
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

DEFAULT_LEARNING_PROFILE = ("ai_product_strategy", ["career_growth", "product_judgment"], "global")
TIER_LEARNING_PROFILES = {
    "tier_1": ("ai_product_strategy", ["product_judgment", "industry_strategy"], "global"),
    "key_figure": ("foundation_theory", ["research_mindset", "technical_judgment"], "global"),
    "yao_class": ("foundation_theory", ["research_mindset", "technical_judgment"], "chinese_origin_global"),
    "china_ai_learning_matrix": ("ai_product_strategy", ["career_growth", "industry_strategy"], "china"),
    "community": ("community_signal", ["industry_strategy"], "community"),
}
PERSON_LEARNING_PROFILES = {
    "sam-altman": ("ai_product_strategy", ["product_judgment", "startup_judgment", "industry_strategy"], "global"),
    "dario-amodei": ("frontier_model", ["technical_judgment", "industry_strategy"], "global"),
    "jensen-huang": ("ai_engineering_agent", ["technical_judgment", "industry_strategy"], "global"),
    "demis-hassabis": ("ai_for_science", ["research_mindset", "technical_judgment"], "global"),
    "satya-nadella": ("ai_product_strategy", ["product_judgment", "industry_strategy"], "global"),
    "sundar-pichai": ("ai_product_strategy", ["product_judgment", "industry_strategy"], "global"),
    "mustafa-suleyman": ("ai_product_strategy", ["product_judgment", "industry_strategy"], "global"),
    "mark-zuckerberg": ("frontier_model", ["technical_judgment", "industry_strategy"], "global"),
    "elon-musk": ("frontier_model", ["startup_judgment", "industry_strategy"], "global"),
    "andrew-ng": ("foundation_theory", ["research_mindset", "career_growth"], "global"),
    "andrej-karpathy": ("ai_engineering_agent", ["engineering_workflow", "technical_judgment"], "global"),
    "ethan-mollick": ("ai_product_strategy", ["career_growth", "product_judgment"], "global"),
    "geoffrey-hinton": ("foundation_theory", ["research_mindset", "technical_judgment"], "global"),
    "yann-lecun": ("foundation_theory", ["research_mindset", "technical_judgment"], "global"),
    "fei-fei-li": ("foundation_theory", ["research_mindset", "technical_judgment", "career_growth"], "chinese_origin_global"),
    "aravind-srinivas": ("ai_product_strategy", ["product_judgment", "startup_judgment"], "global"),
    "ilya-sutskever": ("frontier_model", ["research_mindset", "technical_judgment"], "global"),
    "reid-hoffman": ("startup_investment", ["startup_judgment", "career_growth"], "global"),
    "erik-brynjolfsson": ("ai_product_strategy", ["research_mindset", "industry_strategy"], "global"),
    "david-autor": ("ai_product_strategy", ["research_mindset", "career_growth"], "global"),
    "andrew-chi-chih-yao": ("foundation_theory", ["research_mindset", "technical_judgment"], "chinese_origin_global"),
    "shunyu-yao": ("ai_engineering_agent", ["engineering_workflow", "technical_judgment"], "chinese_origin_global"),
    "lijie-chen": ("foundation_theory", ["research_mindset", "technical_judgment"], "chinese_origin_global"),
    "dingli-yu": ("frontier_model", ["engineering_workflow", "technical_judgment"], "chinese_origin_global"),
    "zuofan-wu": ("frontier_model", ["engineering_workflow", "technical_judgment"], "china"),
    "zhizhou-ren": ("frontier_model", ["research_mindset", "technical_judgment"], "china"),
    "huiwen-chang": ("frontier_model", ["technical_judgment", "engineering_workflow"], "chinese_origin_global"),
    "peilin-zhong": ("foundation_theory", ["research_mindset", "technical_judgment"], "chinese_origin_global"),
    "yuqing-ai": ("frontier_model", ["technical_judgment", "engineering_workflow"], "chinese_origin_global"),
    "tiancheng-lou": ("robotics_embodied_ai", ["startup_judgment", "engineering_workflow"], "china"),
    "yin-qi": ("ai_product_strategy", ["startup_judgment", "industry_strategy"], "china"),
    "wenbin-tang": ("ai_engineering_agent", ["engineering_workflow", "technical_judgment"], "china"),
    "yang-mu": ("ai_product_strategy", ["startup_judgment", "product_judgment"], "china"),
    "danqi-chen": ("foundation_theory", ["research_mindset", "technical_judgment"], "chinese_origin_global"),
    "rong-ge": ("foundation_theory", ["research_mindset", "technical_judgment"], "chinese_origin_global"),
    "tengyu-ma": ("foundation_theory", ["research_mindset", "technical_judgment"], "chinese_origin_global"),
    "yuanming-hu": ("ai_engineering_agent", ["engineering_workflow", "technical_judgment", "startup_judgment"], "chinese_origin_global"),
    "liang-wenfeng": ("frontier_model", ["technical_judgment", "startup_judgment", "industry_strategy"], "china"),
    "lu-qi": ("startup_investment", ["career_growth", "product_judgment", "startup_judgment", "industry_strategy"], "china"),
    "wang-xiaochuan": ("ai_product_strategy", ["career_growth", "product_judgment", "startup_judgment"], "china"),
    "yang-zhilin": ("frontier_model", ["technical_judgment", "product_judgment", "startup_judgment"], "china"),
    "yan-junjie": ("frontier_model", ["technical_judgment", "product_judgment", "industry_strategy"], "china"),
    "wang-xingxing": ("robotics_embodied_ai", ["engineering_workflow", "startup_judgment", "industry_strategy"], "china"),
    "zhang-bo": ("foundation_theory", ["research_mindset", "technical_judgment"], "china"),
    "zhang-linfeng": ("ai_for_science", ["research_mindset", "technical_judgment", "industry_strategy"], "china"),
    "wang-haifeng": ("ai_product_strategy", ["product_judgment", "industry_strategy", "technical_judgment"], "china"),
    "xu-li": ("ai_product_strategy", ["industry_strategy", "product_judgment", "technical_judgment"], "china"),
    "zhu-xiaohu": ("startup_investment", ["startup_judgment", "industry_strategy"], "china"),
    "ai-community": ("community_signal", ["industry_strategy"], "community"),
}


def learning_profile_for(slug: str, tier: str) -> tuple[str, list[str], str]:
    primary_track, learning_tags, region = PERSON_LEARNING_PROFILES.get(
        slug,
        TIER_LEARNING_PROFILES.get(tier, DEFAULT_LEARNING_PROFILE),
    )
    return primary_track, list(learning_tags), region


def seed_people(db: Session) -> list[Person]:
    people: list[Person] = []
    for name, slug, organization, role_title, tier, role_source_url in CURATED_PEOPLE:
        tracking_keywords = [name, organization, f"{name} AI career"]
        if tier == "yao_class":
            verified_at = YAO_CLASS_VERIFIED_AT
        elif tier == "china_ai_learning_matrix":
            verified_at = CHINA_LEARNING_VERIFIED_AT
        else:
            verified_at = VERIFIED_AT
        primary_track, learning_tags, region = learning_profile_for(slug, tier)
        existing = db.scalar(select(Person).where(Person.slug == slug))
        if existing:
            existing.name = name
            existing.organization = organization
            existing.role_title = role_title
            existing.role_source_url = role_source_url
            existing.last_verified_at = verified_at
            existing.tracking_keywords = tracking_keywords
            existing.tier = tier
            existing.primary_track = primary_track
            existing.learning_tags = learning_tags
            existing.region = region
            people.append(existing)
            continue
        person = Person(
            name=name,
            slug=slug,
            organization=organization,
            role_title=role_title,
            role_source_url=role_source_url,
            last_verified_at=verified_at,
            tracking_keywords=tracking_keywords,
            tier=tier,
            primary_track=primary_track,
            learning_tags=learning_tags,
            region=region,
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
