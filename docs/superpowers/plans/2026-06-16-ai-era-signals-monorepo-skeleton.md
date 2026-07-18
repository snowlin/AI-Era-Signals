# AI Era Signals Monorepo Skeleton Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local runnable monorepo skeleton for the AI Era Signals opinion tracking product.

**Architecture:** The repository will contain a FastAPI backend, a Next.js frontend, scripts, prompt templates, and documentation. The backend owns SQLite persistence, seed data, manual ingestion, mock AI extraction, review routing, and API contracts. The frontend consumes the backend API with a deterministic fallback dataset so the interface remains usable before both servers are wired together.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy, Pydantic, Pytest, Next.js, TypeScript, React, CSS modules or global CSS, SQLite.

---

## File Structure

- `README.md`: local setup, run commands, project map, and development workflow.
- `.env.example`: shared configuration examples.
- `.gitignore`: Python, Node, SQLite, env, and build artifacts.
- `backend/pyproject.toml`: Python package metadata and tool configuration.
- `backend/app/main.py`: FastAPI application factory and router mounting.
- `backend/app/config.py`: environment-driven settings.
- `backend/app/database.py`: SQLAlchemy engine, session, and table creation helpers.
- `backend/app/models.py`: SQLAlchemy models for people, sources, raw items, and viewpoint cards.
- `backend/app/schemas.py`: Pydantic request and response models.
- `backend/app/seed_data.py`: curated people and sample source data.
- `backend/app/services/extraction.py`: deterministic mock extraction service.
- `backend/app/services/ingestion.py`: manual raw item ingestion and extraction orchestration.
- `backend/app/services/review.py`: review queue and approve/reject behavior.
- `backend/app/api/routes.py`: health, people, viewpoint, review, and manual ingestion endpoints.
- `backend/tests/test_api.py`: API behavior tests.
- `prompts/relevance_filter.md`: relevance filter prompt template.
- `prompts/viewpoint_extraction.md`: viewpoint extraction prompt template.
- `scripts/seed_backend.py`: local database seeding entry point.
- `scripts/manual_ingest.py`: CLI entry point for adding one raw item.
- `frontend/package.json`: Next.js scripts and dependencies.
- `frontend/tsconfig.json`: TypeScript configuration.
- `frontend/next.config.mjs`: Next.js configuration.
- `frontend/src/app/layout.tsx`: shared app shell.
- `frontend/src/app/page.tsx`: viewpoint feed.
- `frontend/src/app/people/page.tsx`: people directory.
- `frontend/src/app/review/page.tsx`: review queue.
- `frontend/src/app/reports/daily/page.tsx`: daily report page shell.
- `frontend/src/lib/api.ts`: backend fetch helpers with fallback data.
- `frontend/src/lib/types.ts`: shared frontend types.
- `frontend/src/lib/fallback-data.ts`: deterministic data for local UI development.
- `frontend/src/components/ViewpointCard.tsx`: trust-forward viewpoint card.
- `frontend/src/components/ScorePill.tsx`: AI estimate score display.
- `frontend/src/components/PersonTable.tsx`: people directory table.
- `frontend/src/app/globals.css`: application styling.
- `docs/data-dictionary.md`: field definitions and trust rules.
- `docs/roadmap.md`: four-week roadmap adapted from `product.md`.

---

### Task 1: Repository Foundation

**Files:**
- Create: `README.md`
- Create: `.env.example`
- Modify: `.gitignore`
- Create: `docs/data-dictionary.md`
- Create: `docs/roadmap.md`

- [ ] **Step 1: Write project documentation**

Create `README.md` with:

```markdown
# AI Era Signals

AI Era Signals tracks public opinions from global AI figures and turns them into structured career, work, learning, productivity, and growth signals.

## Project Shape

- `backend/`: FastAPI, SQLite, data models, APIs, and mock AI extraction.
- `frontend/`: Next.js interface for viewpoints, people, review, and daily reports.
- `scripts/`: local seed and manual ingestion commands.
- `prompts/`: prompt templates for relevance filtering and viewpoint extraction.
- `docs/`: product notes, data dictionary, roadmap, and implementation specs.

## Local Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
uvicorn app.main:app --reload
```

## Local Frontend

```bash
cd frontend
npm install
npm run dev
```

## Trust Rules

- Every viewpoint card keeps a source URL.
- Every viewpoint card keeps an evidence excerpt.
- AI scores are estimates, not facts.
- Paraphrases and media summaries are never displayed as direct quotes.
- Low-confidence or uncertain cards enter review before publication.
```

- [ ] **Step 2: Write environment example**

Create `.env.example` with:

```bash
BACKEND_DATABASE_URL=sqlite:///./ai_era_signals.db
BACKEND_REVIEW_CONFIDENCE_THRESHOLD=0.72
BACKEND_OPENAI_API_KEY=
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

- [ ] **Step 3: Write ignore rules**

Replace `.gitignore` with:

```gitignore
.DS_Store
.env
.venv/
__pycache__/
.pytest_cache/
*.pyc
*.db
*.sqlite
node_modules/
.next/
out/
dist/
coverage/
```

- [ ] **Step 4: Write data dictionary**

Create `docs/data-dictionary.md` with:

```markdown
# Data Dictionary

## people

- `name`: public figure name.
- `slug`: stable URL-friendly identifier.
- `organization`: current primary organization.
- `role_title`: current public role.
- `role_source_url`: source used to verify the role.
- `last_verified_at`: date the role was last checked.
- `tracking_keywords`: search terms used during ingestion.
- `tier`: curation priority.

## raw_items

- `status = new`: item was stored but not processed.
- `status = processing`: extraction is running.
- `status = processed`: extraction produced at least one card.
- `status = not_relevant`: item failed the AI plus career or growth relevance filter.
- `status = needs_review`: item produced a card that needs human review.
- `status = failed`: extraction failed.

## viewpoint_cards

- `quote_type = direct_quote`: exact quote from the source.
- `quote_type = paraphrase`: rewritten viewpoint attributed to the source.
- `quote_type = media_summary`: summary from a media or transcript source.
- `quote_type = uncertain`: attribution or wording is uncertain.
- `career_relevance_score`: AI estimate from 0 to 1.
- `growth_relevance_score`: AI estimate from 0 to 1.
- `confidence_score`: AI estimate of extraction confidence from 0 to 1.
- `evidence_excerpt`: short source excerpt supporting the card.
- `review_status`: `pending`, `approved`, or `rejected`.
```

- [ ] **Step 5: Write roadmap**

Create `docs/roadmap.md` with:

```markdown
# Roadmap

## Week 1: Data Foundation

- Create SQLite tables for people, sources, raw items, and viewpoint cards.
- Seed the curated AI figure list.
- Support manual raw item submission.

## Week 2: AI Opinion Extraction

- Add relevance filtering prompt.
- Add viewpoint extraction prompt.
- Replace deterministic mock extraction with a real LLM adapter.

## Week 3: Web Interface

- Build viewpoint feed.
- Build people directory.
- Build daily report page shell.
- Build review queue.

## Week 4: Automation And Optimization

- Add RSS ingestion.
- Add scheduled processing.
- Add Markdown report generation.
- Add search and tag filtering.
```

- [ ] **Step 6: Verify repository foundation**

Run:

```bash
test -f README.md && test -f .env.example && test -f docs/data-dictionary.md && test -f docs/roadmap.md
```

Expected: command exits with status `0`.

---

### Task 2: Backend Package And Database Models

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `backend/app/database.py`
- Create: `backend/app/models.py`
- Create: `backend/tests/test_models.py`

- [ ] **Step 1: Create backend package config**

Create `backend/pyproject.toml` with:

```toml
[project]
name = "ai-era-signals-backend"
version = "0.1.0"
description = "FastAPI backend for AI Era Signals"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.111.0",
  "pydantic-settings>=2.3.0",
  "sqlalchemy>=2.0.30",
  "uvicorn[standard]>=0.30.0",
]

[project.optional-dependencies]
dev = [
  "httpx>=0.27.0",
  "pytest>=8.2.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

- [ ] **Step 2: Create settings**

Create `backend/app/config.py` with:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./ai_era_signals.db"
    review_confidence_threshold: float = 0.72
    openai_api_key: str = ""

    model_config = SettingsConfigDict(
        env_prefix="BACKEND_",
        env_file="../.env",
        extra="ignore",
    )


settings = Settings()
```

- [ ] **Step 3: Create database helpers**

Create `backend/app/database.py` with:

```python
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}
    if settings.database_url.startswith("sqlite")
    else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def create_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 4: Create models**

Create `backend/app/models.py` with complete SQLAlchemy models for `Person`, `Source`, `RawItem`, and `ViewpointCard`. Use string columns for enum-like fields in the first skeleton, JSON for tracking keywords, and datetime timestamps with UTC defaults.

- [ ] **Step 5: Write model test**

Create `backend/tests/test_models.py` with a test that creates an in-memory SQLite engine, creates all tables, and asserts the four table names exist.

- [ ] **Step 6: Run model test**

Run:

```bash
cd backend
python -m pytest tests/test_models.py -v
```

Expected: `1 passed`.

---

### Task 3: Backend Schemas, Seed Data, And Services

**Files:**
- Create: `backend/app/schemas.py`
- Create: `backend/app/seed_data.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/extraction.py`
- Create: `backend/app/services/ingestion.py`
- Create: `backend/app/services/review.py`
- Create: `backend/tests/test_services.py`

- [ ] **Step 1: Create Pydantic schemas**

Create schemas for people, manual raw item creation, viewpoint cards, review requests, review responses, and health responses. Use `from_attributes = True` for database-backed response models.

- [ ] **Step 2: Create seed data**

Create `backend/app/seed_data.py` with the curated figures from `product.md`: Sam Altman, Dario Amodei, Jensen Huang, Demis Hassabis, Satya Nadella, Sundar Pichai, Mustafa Suleyman, Mark Zuckerberg, Elon Musk, Andrew Ng, Andrej Karpathy, Ethan Mollick, Geoffrey Hinton, Yann LeCun, Fei-Fei Li, Aravind Srinivas, Ilya Sutskever, Reid Hoffman, Erik Brynjolfsson, and David Autor.

- [ ] **Step 3: Create mock extraction service**

Create `backend/app/services/extraction.py` with:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class ExtractionResult:
    is_relevant: bool
    quote_type: str
    viewpoint: str
    summary_zh: str
    career_implication_zh: str
    growth_implication_zh: str
    career_relevance_score: float
    growth_relevance_score: float
    confidence_score: float
    evidence_excerpt: str


class MockExtractionService:
    def extract(self, raw_text: str) -> ExtractionResult:
        lowered = raw_text.lower()
        is_relevant = "ai" in lowered and (
            "career" in lowered
            or "learn" in lowered
            or "work" in lowered
            or "productivity" in lowered
            or "growth" in lowered
        )
        if not is_relevant:
            return ExtractionResult(
                is_relevant=False,
                quote_type="uncertain",
                viewpoint="",
                summary_zh="该内容未同时满足 AI 与职业/成长相关性。",
                career_implication_zh="无明确职业启示。",
                growth_implication_zh="无明确成长启示。",
                career_relevance_score=0.1,
                growth_relevance_score=0.1,
                confidence_score=0.9,
                evidence_excerpt=raw_text[:240],
            )

        return ExtractionResult(
            is_relevant=True,
            quote_type="paraphrase",
            viewpoint="AI is changing how people work, learn, and plan career growth.",
            summary_zh="该观点强调 AI 正在改变工作方式、学习路径与职业成长判断。",
            career_implication_zh="用户需要持续观察岗位任务如何被 AI 重组，并调整技能组合。",
            growth_implication_zh="用户应把 AI 工具使用能力纳入日常学习和复盘。",
            career_relevance_score=0.82,
            growth_relevance_score=0.78,
            confidence_score=0.76,
            evidence_excerpt=raw_text[:240],
        )
```

- [ ] **Step 4: Create ingestion service**

Create a service that stores a manual raw item, runs `MockExtractionService`, creates a viewpoint card for relevant items, and sets review status to `pending` when quote type is `uncertain` or confidence is below the configured threshold.

- [ ] **Step 5: Create review service**

Create a service that lists pending cards and updates `review_status` plus `human_reviewed` when approving or rejecting.

- [ ] **Step 6: Write service tests**

Create tests that prove relevant manual text creates a viewpoint card, irrelevant text sets raw item status to `not_relevant`, and low-confidence or uncertain cards are routed to pending review.

- [ ] **Step 7: Run service tests**

Run:

```bash
cd backend
python -m pytest tests/test_services.py -v
```

Expected: all tests pass.

---

### Task 4: Backend API

**Files:**
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/routes.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/test_api.py`

- [ ] **Step 1: Create routes**

Create endpoints:

- `GET /health`
- `GET /people`
- `GET /viewpoints`
- `GET /review-queue`
- `POST /raw-items/manual`
- `POST /viewpoints/{viewpoint_id}/review`

- [ ] **Step 2: Create app entry point**

Create `backend/app/main.py` that creates tables on startup and includes the router.

- [ ] **Step 3: Write API tests**

Create API tests using `fastapi.testclient.TestClient`. Tests must cover health, seeded people availability, manual ingestion, viewpoint listing, review queue listing, and approving a viewpoint.

- [ ] **Step 4: Run API tests**

Run:

```bash
cd backend
python -m pytest tests/test_api.py -v
```

Expected: all tests pass.

---

### Task 5: Prompt Templates And Scripts

**Files:**
- Create: `prompts/relevance_filter.md`
- Create: `prompts/viewpoint_extraction.md`
- Create: `scripts/seed_backend.py`
- Create: `scripts/manual_ingest.py`

- [ ] **Step 1: Write relevance filter prompt**

Create a prompt that requires a double filter: AI relevance and career/growth relevance. The output contract must include `is_relevant`, `ai_relevance_reason`, and `career_growth_relevance_reason`.

- [ ] **Step 2: Write extraction prompt**

Create a prompt that requires `quote_type`, evidence excerpt, scores, Chinese summary, career implication, growth implication, and an explicit warning not to invent direct quotes.

- [ ] **Step 3: Create seed script**

Create a script that imports backend seed helpers and writes curated people into SQLite.

- [ ] **Step 4: Create manual ingest script**

Create a script that accepts `--person-slug`, `--title`, `--source-url`, and `--text`, then calls backend ingestion service.

- [ ] **Step 5: Verify scripts import**

Run:

```bash
python -m py_compile scripts/seed_backend.py scripts/manual_ingest.py
```

Expected: command exits with status `0`.

---

### Task 6: Frontend Foundation And Data Layer

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/next.config.mjs`
- Create: `frontend/src/lib/types.ts`
- Create: `frontend/src/lib/fallback-data.ts`
- Create: `frontend/src/lib/api.ts`
- Create: `frontend/src/app/layout.tsx`
- Create: `frontend/src/app/globals.css`

- [ ] **Step 1: Create Next.js config files**

Create a minimal TypeScript Next.js app with scripts for `dev`, `build`, `lint`, and `typecheck`.

- [ ] **Step 2: Create frontend types**

Define `Person`, `ViewpointCard`, and `DailyReport` types matching backend response fields.

- [ ] **Step 3: Create fallback data**

Create deterministic people, viewpoint cards, review cards, and daily report data that demonstrate quote type, evidence, source URLs, and AI estimate scores.

- [ ] **Step 4: Create API helpers**

Create fetch helpers that call `NEXT_PUBLIC_API_BASE_URL`, catch fetch failures, and return fallback data.

- [ ] **Step 5: Create layout and global styles**

Create a restrained product UI shell with navigation links to feed, people, review, and daily report pages.

- [ ] **Step 6: Run typecheck**

Run:

```bash
cd frontend
npm run typecheck
```

Expected: TypeScript reports no errors after dependencies are installed.

---

### Task 7: Frontend Pages And Components

**Files:**
- Create: `frontend/src/components/ScorePill.tsx`
- Create: `frontend/src/components/ViewpointCard.tsx`
- Create: `frontend/src/components/PersonTable.tsx`
- Create: `frontend/src/app/page.tsx`
- Create: `frontend/src/app/people/page.tsx`
- Create: `frontend/src/app/review/page.tsx`
- Create: `frontend/src/app/reports/daily/page.tsx`

- [ ] **Step 1: Create score component**

Create a score pill that labels values as `AI estimate` and formats scores as percentages.

- [ ] **Step 2: Create viewpoint card component**

Create a card that always renders person name, quote type, viewpoint, Chinese summary, career implication, growth implication, evidence excerpt, source URL, and three AI estimate score pills.

- [ ] **Step 3: Create people table**

Create a table that renders name, organization, role, role source URL, last verified date, tier, and tracking keywords.

- [ ] **Step 4: Create feed page**

Render approved or fallback viewpoint cards on `/`.

- [ ] **Step 5: Create people page**

Render seeded or fallback people on `/people`.

- [ ] **Step 6: Create review page**

Render pending review cards on `/review` and show approve/reject buttons as disabled until API mutation wiring is added.

- [ ] **Step 7: Create daily report page**

Render a page shell that summarizes top local or fallback cards and shows a generated-at timestamp.

- [ ] **Step 8: Run frontend checks**

Run:

```bash
cd frontend
npm run typecheck
npm run build
```

Expected: both commands pass after dependencies are installed.

---

### Task 8: End-To-End Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Run backend tests**

Run:

```bash
cd backend
python -m pytest -v
```

Expected: all backend tests pass.

- [ ] **Step 2: Run frontend checks**

Run:

```bash
cd frontend
npm run typecheck
npm run build
```

Expected: both commands pass.

- [ ] **Step 3: Start backend**

Run:

```bash
cd backend
uvicorn app.main:app --reload
```

Expected: FastAPI starts at `http://127.0.0.1:8000`.

- [ ] **Step 4: Start frontend**

Run:

```bash
cd frontend
npm run dev
```

Expected: Next.js starts at `http://localhost:3000`.

- [ ] **Step 5: Update README with verified commands**

Add a short `Verification` section listing the exact backend and frontend commands that passed.

---

## Self-Review

- Spec coverage: the plan covers monorepo structure, FastAPI backend, SQLite models, seed data, manual ingestion, mock extraction, prompt templates, Next.js pages, trust labels, evidence/source visibility, review queue, scripts, docs, and tests.
- Deferred scope: RSS ingestion, Google Alerts, YouTube integration, production PostgreSQL, real OpenAI tuning, user accounts, search ranking, and notifications remain out of first skeleton scope.
- Completeness scan: no unresolved markers or unspecified edge-case instructions are used as task content.
- Type consistency: backend names use `people`, `sources`, `raw_items`, `viewpoint_cards`, `quote_type`, `review_status`, `human_reviewed`, and score fields from the design spec.
