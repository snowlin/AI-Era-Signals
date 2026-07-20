# Dual Entry Idea Review Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a dedicated dual-entry home page, move the existing signal feed to `/signals`, and add an MVP `/ideas` flow that reviews a user idea against existing ViewpointCards.

**Architecture:** Keep Phase 1 small and reversible. The frontend gets new routes for `/signals` and `/ideas`; the backend gets an ephemeral `POST /ideas/review` endpoint that does not persist idea judgments. The first idea review uses existing approved `ViewpointCard` records only and must expose `generation_meta`.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic, Next.js App Router, TypeScript, SQLite, local Ollama-compatible agent pattern.

## Global Constraints

- Use new route structure: `/` is the dual-entry home page, `/signals` is the signal feed, `/ideas` is idea review.
- Do not implement full web search or automatic scraping triggered by an idea.
- Do not use `true` / `false` as idea judgment labels.
- Allowed preliminary judgments: `insufficient_evidence`, `partially_supported`, `partially_challenged`, `worth_tracking`, `not_relevant`.
- Phase 1 returns Idea Judgment Cards ephemerally; persist only after a future Save action.
- If evidence is insufficient, the output must clearly say `Evidence insufficient.` and `证据不足。`
- Every generated idea review response must include `generation_meta`.
- Use TDD for each behavior change.
- Keep rollback simple: remove `/ideas`, `/ideas/review`, and restore `/` feed if needed.

---

## File Structure

- `frontend/src/app/page.tsx`: Replace with lightweight dual-entry home page.
- `frontend/src/app/signals/page.tsx`: New route containing the current signal feed logic from the existing home page.
- `frontend/src/app/ideas/page.tsx`: New route containing the idea input form and result sections.
- `frontend/src/components/PrimaryNav.tsx`: Change Signals href from `/` to `/signals`; add Ideas href.
- `frontend/src/components/PersonTabs.tsx`: Change generated person filter links from `/` to `/signals`.
- `frontend/src/lib/types.ts`: Add idea review request/response types.
- `frontend/src/lib/api.ts`: Add `reviewIdea()` API client and normalize idea review response.
- `frontend/src/app/globals.css`: Add compact dual-entry and idea-review styles.
- `frontend/tests/test_dual_entry_routes.py`: New frontend source tests for home, nav, signals route, and person tab links.
- `frontend/tests/test_idea_review_page.py`: New frontend source tests for `/ideas` UI sections and API usage.
- `backend/app/schemas.py`: Add idea review request/response schemas.
- `backend/app/services/idea_review.py`: New service and local agent for idea review against existing cards.
- `backend/app/api/routes.py`: Add `POST /ideas/review`.
- `backend/tests/test_idea_review_service.py`: New service tests for idea review behavior.
- `backend/tests/test_api.py`: Add API test for `/ideas/review`.
- `docs/data-flow.md`: Add idea-first data flow.
- `docs/project-map.md`: Add new route and service entries.

---

### Task 1: Split Home And Signals Routes

**Files:**
- Create: `frontend/src/app/signals/page.tsx`
- Create: `frontend/tests/test_dual_entry_routes.py`
- Modify: `frontend/src/app/page.tsx`
- Modify: `frontend/src/components/PrimaryNav.tsx`
- Modify: `frontend/src/components/PersonTabs.tsx`
- Modify: `frontend/src/app/globals.css`

**Interfaces:**
- Consumes: Existing `getPeopleWithMeta()`, `getViewpointsWithMeta()`, `mergeDataSourceMeta()`, `PersonTabs`, `ViewpointCard`, `DataSourceStatus`.
- Produces: `/` dual-entry home, `/signals` feed route, nav item `Ideas`, person filter links under `/signals`.

- [ ] **Step 1: Write failing route split tests**

Create `frontend/tests/test_dual_entry_routes.py`:

```python
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOME_PAGE = ROOT / "src" / "app" / "page.tsx"
SIGNALS_PAGE = ROOT / "src" / "app" / "signals" / "page.tsx"
PRIMARY_NAV = ROOT / "src" / "components" / "PrimaryNav.tsx"
PERSON_TABS = ROOT / "src" / "components" / "PersonTabs.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_home_page_is_dual_entry_without_feed_loading():
    source = HOME_PAGE.read_text()
    assert "Read Signals" in source
    assert "Review Idea" in source
    assert 'href="/signals"' in source
    assert 'href="/ideas"' in source
    assert "getViewpointsWithMeta" not in source
    assert "PersonTabs" not in source


def test_signals_page_owns_existing_feed_flow():
    source = SIGNALS_PAGE.read_text()
    assert "getPeopleWithMeta" in source
    assert "getViewpointsWithMeta" in source
    assert "PersonTabs" in source
    assert "ViewpointCard" in source
    assert 'action="/signals"' in source


def test_primary_nav_uses_new_routes():
    source = PRIMARY_NAV.read_text()
    assert '{ href: "/signals", label: "Signals" }' in source
    assert '{ href: "/ideas", label: "Ideas" }' in source
    assert '{ href: "/", label: "Signals" }' not in source


def test_person_tabs_keep_filtering_inside_signals_route():
    source = PERSON_TABS.read_text()
    assert 'return `/signals?${params.toString()}`;' in source


def test_dual_entry_styles_exist():
    source = CSS.read_text()
    assert ".entry-grid" in source
    assert ".entry-card" in source
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
backend/.venv/bin/python -m pytest frontend/tests/test_dual_entry_routes.py -q
```

Expected: FAIL because `/signals/page.tsx` does not exist and nav still points Signals to `/`.

- [ ] **Step 3: Move the existing feed to `/signals`**

Create directory and copy current `frontend/src/app/page.tsx` contents into `frontend/src/app/signals/page.tsx`.

In `frontend/src/app/signals/page.tsx`, make these exact route-specific edits:

```tsx
type SignalsPageProps = {
  searchParams?: Promise<Record<string, string | string[] | undefined>>;
};

export default async function SignalsPage({ searchParams }: SignalsPageProps) {
```

Change the filter form action:

```tsx
<form className="filter-bar" action="/signals">
```

Keep the existing imports and feed logic intact.

- [ ] **Step 4: Replace `/` with dual-entry page**

Replace `frontend/src/app/page.tsx` with:

```tsx
import Link from "next/link";

export default function HomePage() {
  return (
    <section className="entry-page" aria-labelledby="entry-title">
      <div className="entry-heading">
        <p className="kicker">AI-ROS Signal Engine</p>
        <h1 id="entry-title">Choose how you want to think today.</h1>
        <p>
          Read verified public AI signals, or start from your own idea and ask the system what evidence is needed.
        </p>
      </div>
      <div className="entry-grid">
        <Link className="entry-card" href="/signals">
          <span>Read Signals</span>
          <strong>读信息</strong>
          <p>查看已抓取、已分析、可审核的 AI 人物信号。</p>
        </Link>
        <Link className="entry-card" href="/ideas">
          <span>Review Idea</span>
          <strong>验证想法</strong>
          <p>输入一个想法，让系统拆解假设、匹配已有证据，并告诉你下一步该查什么。</p>
        </Link>
      </div>
    </section>
  );
}
```

- [ ] **Step 5: Update nav and person tab route generation**

In `frontend/src/components/PrimaryNav.tsx`, set:

```tsx
const navItems = [
  { href: "/signals", label: "Signals" },
  { href: "/ideas", label: "Ideas" },
  { href: "/people", label: "People" },
  { href: "/review", label: "Review" },
  { href: "/reports/daily", label: "Daily" }
];
```

In `frontend/src/components/PersonTabs.tsx`, change the return statement:

```tsx
return `/signals?${params.toString()}`;
```

- [ ] **Step 6: Add dual-entry styles**

Append these styles to `frontend/src/app/globals.css`:

```css
.entry-page {
  display: grid;
  gap: 24px;
  min-height: 62vh;
  place-content: center;
}

.entry-heading {
  max-width: 860px;
}

.entry-heading h1 {
  font-family: var(--serif);
  font-size: clamp(2rem, 5vw, 5rem);
  line-height: 0.95;
  margin: 0 0 12px;
}

.entry-heading p {
  color: var(--muted);
  font-size: 1rem;
  line-height: 1.6;
  max-width: 720px;
}

.entry-grid {
  display: grid;
  gap: 14px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.entry-card {
  background: var(--panel);
  border: 1px solid var(--line);
  color: var(--ink);
  display: grid;
  gap: 10px;
  min-height: 190px;
  padding: 22px;
  text-decoration: none;
}

.entry-card:hover,
.entry-card:focus-visible {
  border-color: var(--accent-strong);
  outline: 2px solid transparent;
}

.entry-card span {
  color: var(--accent-strong);
  font-size: 0.78rem;
  font-weight: 800;
  text-transform: uppercase;
}

.entry-card strong {
  font-size: 1.8rem;
  line-height: 1.05;
}

.entry-card p {
  color: var(--muted);
  line-height: 1.55;
  margin: 0;
}

@media (max-width: 760px) {
  .entry-grid {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **Step 7: Run tests**

Run:

```bash
backend/.venv/bin/python -m pytest frontend/tests/test_dual_entry_routes.py frontend/tests/test_primary_nav_active.py -q
```

Expected: PASS.

- [ ] **Step 8: Run typecheck**

Run:

```bash
cd frontend && source ~/.nvm/nvm.sh && nvm use 22.13.1 && npm run typecheck
```

Expected: PASS.

- [ ] **Step 9: Commit**

```bash
git add frontend/src/app/page.tsx frontend/src/app/signals/page.tsx frontend/src/components/PrimaryNav.tsx frontend/src/components/PersonTabs.tsx frontend/src/app/globals.css frontend/tests/test_dual_entry_routes.py
git commit -m "feat: add dual entry routes"
```

---

### Task 2: Add Backend Idea Review Service

**Files:**
- Create: `backend/app/services/idea_review.py`
- Create: `backend/tests/test_idea_review_service.py`
- Modify: `backend/app/schemas.py`

**Interfaces:**
- Consumes: SQLAlchemy `Session`, approved `ViewpointCard` rows, existing `generation_meta` pattern.
- Produces: `review_idea(db: Session, content: str) -> IdeaReviewResult`.

- [ ] **Step 1: Write failing service tests**

Create `backend/tests/test_idea_review_service.py`:

```python
from datetime import UTC, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models import Person, RawItem, Source, ViewpointCard
from app.services.idea_review import review_idea


def make_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def seed_card(db: Session) -> ViewpointCard:
    person = Person(
        name="David Autor",
        slug="david-autor",
        organization="MIT",
        role_title="Professor",
        role_source_url="https://mit.edu",
        last_verified_at=datetime(2026, 6, 16, tzinfo=UTC),
        tracking_keywords=["David Autor", "AI jobs"],
        tier="tier_1",
    )
    source = Source(
        name="Manual",
        source_type="manual",
        url="manual://test",
        reliability_note="Test source",
    )
    db.add_all([person, source])
    db.flush()
    raw_item = RawItem(
        source_id=source.id,
        person_id=person.id,
        title="AI will reshape entry-level jobs",
        source_url="https://example.com/jobs",
        raw_text="AI tools may reshape entry-level programming work and require workflow design skills.",
        status="processed",
    )
    db.add(raw_item)
    db.flush()
    card = ViewpointCard(
        raw_item_id=raw_item.id,
        person_id=person.id,
        quote_type="media_summary",
        viewpoint="AI tools may reshape entry-level programming work.",
        summary_zh="来源内容提到 AI 工具可能重塑初级编程工作。",
        career_implication_zh="职业侧需要关注初级岗位变化。",
        growth_implication_zh="成长侧需要学习 AI workflow 设计。",
        career_relevance_score=0.86,
        growth_relevance_score=0.82,
        confidence_score=0.8,
        evidence_excerpt="AI tools may reshape entry-level programming work and require workflow design skills.",
        source_url=raw_item.source_url,
        review_status="approved",
        human_reviewed=False,
        generation_meta={"thought": {"provider": "local", "fallback_used": False, "model": "", "reason": "test"}},
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


def test_review_idea_returns_insufficient_evidence_without_matching_cards():
    db = make_session()

    result = review_idea(db, "I think quantum computing will replace product managers next year.")

    assert result.preliminary_judgment == "insufficient_evidence"
    assert result.idea_summary_zh
    assert result.matched_cards == []
    assert "证据不足" in result.confidence_reason
    assert result.needs_review is True
    assert result.generation_meta["provider"] == "local"


def test_review_idea_matches_existing_cards_and_marks_worth_tracking():
    db = make_session()
    card = seed_card(db)

    result = review_idea(db, "初级程序员岗位会减少，但 AI workflow 设计能力会更重要。")

    assert result.preliminary_judgment == "worth_tracking"
    assert result.matched_cards[0]["viewpoint_card_id"] == card.id
    assert result.matched_cards[0]["relationship"] in {"supports", "contextualizes"}
    assert result.hypotheses
    assert result.evidence_needed
    assert result.next_actions
```

- [ ] **Step 2: Run service tests to verify failure**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_idea_review_service.py -q
```

Expected: FAIL with `ModuleNotFoundError: No module named 'app.services.idea_review'`.

- [ ] **Step 3: Add schemas**

In `backend/app/schemas.py`, add:

```python
class IdeaReviewRequest(BaseModel):
    content: str = Field(min_length=3, max_length=2000)


class IdeaReviewResponse(BaseModel):
    idea_summary_zh: str
    hypotheses: list[dict[str, str]]
    evidence_needed: list[str]
    matched_cards: list[dict[str, object]]
    preliminary_judgment: str
    next_actions: list[dict[str, str]]
    confidence_reason: str
    needs_review: bool
    generation_meta: dict[str, object]
```

- [ ] **Step 4: Implement local idea review service**

Create `backend/app/services/idea_review.py`:

```python
from dataclasses import dataclass
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ViewpointCard


JUDGMENT_INSUFFICIENT = "insufficient_evidence"
JUDGMENT_WORTH_TRACKING = "worth_tracking"


@dataclass(frozen=True)
class IdeaReviewResult:
    idea_summary_zh: str
    hypotheses: list[dict[str, str]]
    evidence_needed: list[str]
    matched_cards: list[dict[str, object]]
    preliminary_judgment: str
    next_actions: list[dict[str, str]]
    confidence_reason: str
    needs_review: bool
    generation_meta: dict[str, object]


def review_idea(db: Session, content: str) -> IdeaReviewResult:
    cleaned = _compact(content)
    terms = _idea_terms(cleaned)
    cards = list(
        db.scalars(
            select(ViewpointCard)
            .where(ViewpointCard.review_status == "approved")
            .order_by(ViewpointCard.created_at.desc())
            .limit(80)
        )
    )
    matched_cards = _match_cards(cards, terms)
    judgment = JUDGMENT_WORTH_TRACKING if matched_cards else JUDGMENT_INSUFFICIENT
    return IdeaReviewResult(
        idea_summary_zh=f"你想验证的想法是：{cleaned}",
        hypotheses=_build_hypotheses(cleaned),
        evidence_needed=[
            "AI 关键人物公开观点",
            "招聘或岗位变化数据",
            "公司博客、研究报告或可靠媒体证据",
            "已有 ViewpointCard 中可核验的来源证据",
        ],
        matched_cards=matched_cards,
        preliminary_judgment=judgment,
        next_actions=_next_actions(judgment),
        confidence_reason=(
            "已有卡片能提供初步线索，但仍需人工核对原始来源。"
            if matched_cards
            else "证据不足。Evidence insufficient. 当前已有卡片没有提供足够支持。"
        ),
        needs_review=True,
        generation_meta={
            "provider": "local",
            "model": "",
            "fallback_used": False,
            "reason": "phase 1 local idea review against existing ViewpointCards",
        },
    )


def _compact(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _idea_terms(content: str) -> set[str]:
    lowered = content.lower()
    raw_terms = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}|[\u4e00-\u9fff]{2,}", lowered)
    stop_terms = {"think", "will", "with", "that", "this", "我觉得", "一个", "但是"}
    return {term for term in raw_terms if term not in stop_terms}


def _match_cards(cards: list[ViewpointCard], terms: set[str]) -> list[dict[str, object]]:
    matches: list[dict[str, object]] = []
    for card in cards:
        haystack = " ".join(
            [
                card.viewpoint,
                card.summary_zh,
                card.career_implication_zh,
                card.growth_implication_zh,
                card.evidence_excerpt,
                card.raw_item.title,
                card.raw_item.raw_text[:600],
            ]
        ).lower()
        overlap = sorted(term for term in terms if term.lower() in haystack)
        if len(overlap) >= 2:
            matches.append(
                {
                    "viewpoint_card_id": card.id,
                    "relationship": "contextualizes",
                    "reason_zh": f"已有卡片包含相关线索：{', '.join(overlap[:4])}",
                }
            )
    return matches[:5]


def _build_hypotheses(content: str) -> list[dict[str, str]]:
    return [
        {
            "claim_zh": content,
            "claim_en": "",
            "dimension": "career",
            "evidence_needed": "需要公开观点、岗位数据和已有信号卡片交叉验证。",
        }
    ]


def _next_actions(judgment: str) -> list[dict[str, str]]:
    if judgment == JUDGMENT_WORTH_TRACKING:
        return [
            {
                "action_type": "verify_source",
                "priority": "high",
                "action_zh": "打开匹配卡片的原始来源，确认它是否真的支持这个想法。",
            }
        ]
    return [
        {
            "action_type": "find_evidence",
            "priority": "high",
            "action_zh": "先补充可靠来源，再要求系统重新判断这个想法。",
        }
    ]
```

- [ ] **Step 5: Run service tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_idea_review_service.py -q
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/schemas.py backend/app/services/idea_review.py backend/tests/test_idea_review_service.py
git commit -m "feat: add idea review service"
```

---

### Task 3: Add `/ideas/review` API

**Files:**
- Modify: `backend/app/api/routes.py`
- Modify: `backend/tests/test_api.py`

**Interfaces:**
- Consumes: `IdeaReviewRequest`, `IdeaReviewResponse`, `review_idea(db, content)`.
- Produces: `POST /ideas/review`.

- [ ] **Step 1: Write failing API test**

Append to `backend/tests/test_api.py`:

```python
def test_ideas_review_endpoint_returns_ephemeral_judgment() -> None:
    client = make_test_client()

    response = client.post(
        "/ideas/review",
        json={"content": "我觉得 AI workflow 设计能力会变得更重要。"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["idea_summary_zh"]
    assert body["preliminary_judgment"] in [
        "insufficient_evidence",
        "partially_supported",
        "partially_challenged",
        "worth_tracking",
        "not_relevant",
    ]
    assert "generation_meta" in body
    assert body["needs_review"] is True


def test_ideas_review_endpoint_rejects_empty_idea() -> None:
    client = make_test_client()

    response = client.post("/ideas/review", json={"content": ""})

    assert response.status_code == 422
```

- [ ] **Step 2: Run API tests to verify failure**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_api.py::test_ideas_review_endpoint_returns_ephemeral_judgment backend/tests/test_api.py::test_ideas_review_endpoint_rejects_empty_idea -q
```

Expected: first test FAILS with 404, second may fail with 404.

- [ ] **Step 3: Add route**

In `backend/app/api/routes.py`, import:

```python
    IdeaReviewRequest,
    IdeaReviewResponse,
```

and:

```python
from app.services.idea_review import review_idea
```

Add route:

```python
@router.post("/ideas/review", response_model=IdeaReviewResponse)
def review_idea_endpoint(
    payload: IdeaReviewRequest,
    db: Session = Depends(get_db),
) -> IdeaReviewResponse:
    result = review_idea(db, payload.content)
    return IdeaReviewResponse(
        idea_summary_zh=result.idea_summary_zh,
        hypotheses=result.hypotheses,
        evidence_needed=result.evidence_needed,
        matched_cards=result.matched_cards,
        preliminary_judgment=result.preliminary_judgment,
        next_actions=result.next_actions,
        confidence_reason=result.confidence_reason,
        needs_review=result.needs_review,
        generation_meta=result.generation_meta,
    )
```

- [ ] **Step 4: Run API tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_api.py::test_ideas_review_endpoint_returns_ephemeral_judgment backend/tests/test_api.py::test_ideas_review_endpoint_rejects_empty_idea -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes.py backend/tests/test_api.py
git commit -m "feat: expose idea review endpoint"
```

---

### Task 4: Add Frontend Idea Review Page

**Files:**
- Create: `frontend/src/app/ideas/page.tsx`
- Create: `frontend/tests/test_idea_review_page.py`
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/api.ts`
- Modify: `frontend/src/app/globals.css`

**Interfaces:**
- Consumes: `POST /ideas/review`.
- Produces: `/ideas` form and result display.

- [ ] **Step 1: Write failing frontend source tests**

Create `frontend/tests/test_idea_review_page.py`:

```python
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
IDEAS_PAGE = ROOT / "src" / "app" / "ideas" / "page.tsx"
API = ROOT / "src" / "lib" / "api.ts"
TYPES = ROOT / "src" / "lib" / "types.ts"
CSS = ROOT / "src" / "app" / "globals.css"


def test_ideas_page_has_form_and_result_sections():
    source = IDEAS_PAGE.read_text()
    assert '"use client";' in source
    assert "Review Idea" in source
    assert "textarea" in source
    assert "Hypotheses" in source
    assert "Evidence needed" in source
    assert "Matched cards" in source
    assert "Preliminary judgment" in source
    assert "Generation source" in source


def test_api_client_exposes_review_idea():
    source = API.read_text()
    assert "export async function reviewIdea" in source
    assert 'fetch(`${API_BASE_URL}/ideas/review`' in source
    assert "normalizeIdeaReviewResult" in source


def test_types_include_idea_review_result():
    source = TYPES.read_text()
    assert "export type IdeaReviewResult" in source
    assert "preliminary_judgment" in source
    assert "matched_cards" in source
    assert "generation_meta" in source


def test_idea_review_styles_exist():
    source = CSS.read_text()
    assert ".idea-review-form" in source
    assert ".idea-review-result" in source
```

- [ ] **Step 2: Run frontend tests to verify failure**

Run:

```bash
backend/.venv/bin/python -m pytest frontend/tests/test_idea_review_page.py -q
```

Expected: FAIL because `/ideas/page.tsx` and types do not exist.

- [ ] **Step 3: Add frontend types**

Append to `frontend/src/lib/types.ts`:

```ts
export type IdeaReviewResult = {
  idea_summary_zh: string;
  hypotheses: {
    claim_zh: string;
    claim_en: string;
    dimension: string;
    evidence_needed: string;
  }[];
  evidence_needed: string[];
  matched_cards: {
    viewpoint_card_id: number;
    relationship: "supports" | "challenges" | "contextualizes" | "weak_match";
    reason_zh: string;
  }[];
  preliminary_judgment:
    | "insufficient_evidence"
    | "partially_supported"
    | "partially_challenged"
    | "worth_tracking"
    | "not_relevant";
  next_actions: {
    action_type: string;
    priority: "low" | "medium" | "high";
    action_zh: string;
  }[];
  confidence_reason: string;
  needs_review: boolean;
  generation_meta: GenerationStepMeta;
};
```

- [ ] **Step 4: Add API client**

In `frontend/src/lib/api.ts`, add import type:

```ts
import type { DailyReport, IdeaReviewResult, Person, ViewpointCard } from "./types";
```

Add:

```ts
function normalizeIdeaReviewResult(value: IdeaReviewResult): IdeaReviewResult {
  return {
    ...value,
    idea_summary_zh: normalizeString(value.idea_summary_zh),
    hypotheses: Array.isArray(value.hypotheses) ? value.hypotheses : [],
    evidence_needed: normalizeStringList(value.evidence_needed),
    matched_cards: Array.isArray(value.matched_cards) ? value.matched_cards : [],
    next_actions: Array.isArray(value.next_actions) ? value.next_actions : [],
    confidence_reason: normalizeString(value.confidence_reason),
    generation_meta: normalizeGenerationStepMeta(value.generation_meta) ?? {
      provider: "unknown",
      model: "",
      fallback_used: true,
      reason: "idea review generation source missing"
    }
  };
}

export async function reviewIdea(content: string): Promise<IdeaReviewResult> {
  const response = await fetch(`${API_BASE_URL}/ideas/review`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ content }),
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Idea review request failed with status ${response.status}`);
  }

  return normalizeIdeaReviewResult((await response.json()) as IdeaReviewResult);
}
```

- [ ] **Step 5: Add `/ideas` page**

Create `frontend/src/app/ideas/page.tsx`:

```tsx
"use client";

import { FormEvent, useState } from "react";
import { reviewIdea } from "@/lib/api";
import type { IdeaReviewResult } from "@/lib/types";

export default function IdeasPage() {
  const [content, setContent] = useState("");
  const [result, setResult] = useState<IdeaReviewResult | null>(null);
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setIsLoading(true);
    try {
      const nextResult = await reviewIdea(content);
      setResult(nextResult);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Idea review failed.");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <section className="ideas-page">
      <div className="page-heading">
        <div>
          <p className="kicker">Idea-first review</p>
          <h1>Review Idea</h1>
        </div>
        <p>输入一个想法，让系统拆解假设、匹配已有证据，并告诉你下一步该查什么。</p>
      </div>
      <form className="idea-review-form" onSubmit={handleSubmit}>
        <label>
          <span>Your idea</span>
          <textarea
            value={content}
            onChange={(event) => setContent(event.target.value)}
            minLength={3}
            maxLength={2000}
            placeholder="我觉得未来两年初级程序员岗位会减少，但 AI workflow 设计岗位会增加。"
            required
          />
        </label>
        <button type="submit" disabled={isLoading}>
          {isLoading ? "Reviewing..." : "Review idea"}
        </button>
      </form>
      {error ? <p className="error-state">{error}</p> : null}
      {result ? <IdeaReviewResultView result={result} /> : null}
    </section>
  );
}

function IdeaReviewResultView({ result }: { result: IdeaReviewResult }) {
  return (
    <section className="idea-review-result" aria-label="Idea review result">
      <h2>Preliminary judgment</h2>
      <p>{result.preliminary_judgment}</p>
      <p>{result.confidence_reason}</p>
      <div className="idea-review-grid">
        <section>
          <h3>Idea summary</h3>
          <p>{result.idea_summary_zh}</p>
        </section>
        <section>
          <h3>Hypotheses</h3>
          <ul>{result.hypotheses.map((item) => <li key={item.claim_zh}>{item.claim_zh}</li>)}</ul>
        </section>
        <section>
          <h3>Evidence needed</h3>
          <ul>{result.evidence_needed.map((item) => <li key={item}>{item}</li>)}</ul>
        </section>
        <section>
          <h3>Matched cards</h3>
          {result.matched_cards.length > 0 ? (
            <ul>
              {result.matched_cards.map((card) => (
                <li key={card.viewpoint_card_id}>
                  #{card.viewpoint_card_id} · {card.relationship} · {card.reason_zh}
                </li>
              ))}
            </ul>
          ) : (
            <p>Evidence insufficient. 证据不足。</p>
          )}
        </section>
        <section>
          <h3>Next actions</h3>
          <ul>{result.next_actions.map((item) => <li key={item.action_zh}>{item.action_zh}</li>)}</ul>
        </section>
        <section>
          <h3>Generation source</h3>
          <p>
            {result.generation_meta.provider}
            {result.generation_meta.model ? ` · ${result.generation_meta.model}` : ""}
            {result.generation_meta.fallback_used ? " · fallback" : ""}
          </p>
        </section>
      </div>
    </section>
  );
}
```

- [ ] **Step 6: Add styles**

Append to `frontend/src/app/globals.css`:

```css
.ideas-page {
  display: grid;
  gap: 18px;
}

.idea-review-form {
  background: var(--panel);
  border: 1px solid var(--line);
  display: grid;
  gap: 14px;
  padding: 16px;
}

.idea-review-form label {
  display: grid;
  gap: 8px;
}

.idea-review-form textarea {
  min-height: 150px;
  resize: vertical;
}

.idea-review-result {
  background: var(--panel);
  border: 1px solid var(--line);
  display: grid;
  gap: 14px;
  padding: 16px;
}

.idea-review-grid {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.idea-review-grid section {
  border-top: 1px solid var(--line);
  padding-top: 12px;
}

.error-state {
  color: #a33a2b;
  font-weight: 700;
}

@media (max-width: 820px) {
  .idea-review-grid {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **Step 7: Run frontend tests and typecheck**

Run:

```bash
backend/.venv/bin/python -m pytest frontend/tests/test_idea_review_page.py -q
cd frontend && source ~/.nvm/nvm.sh && nvm use 22.13.1 && npm run typecheck
```

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/app/ideas/page.tsx frontend/src/lib/types.ts frontend/src/lib/api.ts frontend/src/app/globals.css frontend/tests/test_idea_review_page.py
git commit -m "feat: add idea review page"
```

---

### Task 5: Update Documentation And Verify Whole Slice

**Files:**
- Modify: `docs/data-flow.md`
- Modify: `docs/project-map.md`

**Interfaces:**
- Consumes: Completed routes and backend endpoint.
- Produces: Updated project understanding docs.

- [ ] **Step 1: Update data flow**

In `docs/data-flow.md`, add:

````markdown
## Idea-first Review Flow

```text
User idea
-> frontend/src/app/ideas/page.tsx
-> reviewIdea()
-> POST /ideas/review
-> backend/app/services/idea_review.py
-> existing approved ViewpointCards
-> IdeaReviewResponse
-> Ideas page result sections
```

The first implementation does not perform live web search. It only reviews the idea against existing approved cards and marks missing evidence as insufficient.
````

- [ ] **Step 2: Update project map**

In `docs/project-map.md`, add entries for:

```text
frontend/src/app/signals/page.tsx
frontend/src/app/ideas/page.tsx
backend/app/services/idea_review.py
POST /ideas/review
```

- [ ] **Step 3: Run complete target verification**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_idea_review_service.py backend/tests/test_api.py frontend/tests/test_dual_entry_routes.py frontend/tests/test_idea_review_page.py frontend/tests/test_primary_nav_active.py -q
cd frontend && source ~/.nvm/nvm.sh && nvm use 22.13.1 && npm run typecheck
git diff --check
```

Expected:

```text
pytest passes
tsc --noEmit passes
git diff --check exits 0
```

- [ ] **Step 4: Commit**

```bash
git add docs/data-flow.md docs/project-map.md
git commit -m "docs: document idea review flow"
```

---

## Rollback Plan

If the route split fails:

```bash
git revert --no-edit "$(git log --format=%H --grep='feat: add dual entry routes' -n 1)"
```

If idea review backend fails:

```bash
git revert --no-edit "$(git log --format=%H --grep='feat: expose idea review endpoint' -n 1)"
git revert --no-edit "$(git log --format=%H --grep='feat: add idea review service' -n 1)"
```

If idea review frontend fails:

```bash
git revert --no-edit "$(git log --format=%H --grep='feat: add idea review page' -n 1)"
```

Because Phase 1 does not add persistent idea tables, rollback does not require database migration.
