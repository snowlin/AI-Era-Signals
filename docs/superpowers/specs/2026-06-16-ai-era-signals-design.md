# AI Era Signals Design

## Source

This design is derived from `product.md`, which defines an AI-powered opinion tracking system focused on career, work, learning, productivity, and personal growth signals from global AI figures.

## Goal

Build a monorepo full-stack project skeleton that can grow across the four-week roadmap in `product.md`.

The first generated project should not pretend all automation and AI extraction are complete. It should provide stable boundaries, local runnable services, seed data, mockable AI extraction, and clear extension points for RSS ingestion, OpenAI extraction, scheduled jobs, daily reports, search, and deployment.

## Recommended Approach

Use a single repository with separate backend, frontend, scripts, prompts, and docs areas.

- `backend/`: FastAPI service, SQLite data layer, domain models, API routes, and AI extraction service interface.
- `frontend/`: Next.js application for the viewpoint feed, people directory, review queue, and daily report page.
- `scripts/`: seed data and manual ingestion entry points.
- `prompts/`: relevance filtering and viewpoint extraction prompt templates.
- `docs/`: product decomposition, roadmap notes, data dictionary, and quality rules.

This matches the product direction while keeping the first implementation local and beginner-friendly.

## Users And Core Workflow

The target users are professionals, students, and developers who want to understand how AI changes career and learning choices.

The core workflow is:

1. The system stores curated AI figures and their verified role metadata.
2. The user or ingestion script submits a raw source item.
3. The backend stores the item and runs an extraction service.
4. The extraction service produces a viewpoint card or marks the item as not relevant.
5. Low-confidence, uncertain, or risky attribution cards enter review.
6. The frontend shows verified cards, evidence excerpts, source links, and AI estimate labels.

## Data Model

### `people`

Stores curated target figures.

Required fields:

- `id`
- `name`
- `slug`
- `organization`
- `role_title`
- `role_source_url`
- `last_verified_at`
- `tracking_keywords`
- `tier`
- `created_at`
- `updated_at`

The role fields are required because AI industry roles change frequently.

### `sources`

Stores source metadata.

Required fields:

- `id`
- `name`
- `source_type`
- `url`
- `reliability_note`
- `created_at`
- `updated_at`

`source_type` should support at least `rss`, `company_blog`, `personal_blog`, `youtube_search`, `google_alert`, and `manual`.

### `raw_items`

Stores unprocessed or processed source material.

Required fields:

- `id`
- `source_id`
- `person_id`
- `title`
- `source_url`
- `published_at`
- `raw_text`
- `status`
- `created_at`
- `updated_at`

`status` should support `new`, `processing`, `processed`, `not_relevant`, `needs_review`, and `failed`.

### `viewpoint_cards`

Stores structured extracted opinions.

Required fields:

- `id`
- `raw_item_id`
- `person_id`
- `quote_type`
- `viewpoint`
- `summary_zh`
- `career_implication_zh`
- `growth_implication_zh`
- `career_relevance_score`
- `growth_relevance_score`
- `confidence_score`
- `evidence_excerpt`
- `source_url`
- `review_status`
- `human_reviewed`
- `created_at`
- `updated_at`

`quote_type` should support `direct_quote`, `paraphrase`, `media_summary`, and `uncertain`.

`review_status` should support `pending`, `approved`, and `rejected`.

## Backend Design

The backend should use Python, FastAPI, SQLite, and SQLAlchemy.

Initial API endpoints:

- `GET /health`: service health check.
- `GET /people`: list seeded target figures.
- `GET /viewpoints`: list approved or publishable viewpoint cards.
- `GET /review-queue`: list cards that need human review.
- `POST /raw-items/manual`: submit a manual raw source item.
- `POST /viewpoints/{id}/review`: approve or reject a card.

The backend should separate route handlers from domain services:

- API routes validate request and response shapes.
- Services handle ingestion, extraction, and review decisions.
- Models define persistence only.
- Schemas define public API contracts.

## AI Extraction Boundary

The extraction layer should be replaceable.

Initial behavior:

- If no OpenAI API key is configured, return deterministic mock extraction results for local development.
- If an API key is configured later, the same service interface can call a real LLM.

The extraction result must include:

- AI and career or growth relevance result.
- quote type.
- evidence excerpt.
- viewpoint text.
- Chinese summary.
- career implication.
- growth implication.
- career relevance score.
- growth relevance score.
- confidence score.

Cards with `quote_type = uncertain` or `confidence_score` below the configured threshold should enter the review queue.

## Prompt Files

Prompt templates should live outside Python code so they can be reviewed as product logic.

Initial prompt files:

- `prompts/relevance_filter.md`
- `prompts/viewpoint_extraction.md`

Each prompt should emphasize that AI scores are estimates and that direct quotes must not be invented.

## Frontend Design

The frontend should use Next.js.

Initial pages:

- `/`: viewpoint feed with cards, score labels, quote type, evidence excerpt, source link, and person metadata.
- `/people`: target figure directory with role verification fields.
- `/review`: human review queue for low-confidence cards.
- `/reports/daily`: daily report page shell that summarizes top cards from local data or deterministic mock data.

The UI should make trust visible:

- Show `quote_type` on every card.
- Label AI-generated scores as estimates.
- Show evidence excerpts close to the viewpoint text.
- Show original source links.
- Do not display uncertain cards as approved insights.

## Scripts

Initial scripts:

- Seed the top target figures from `product.md`.
- Add a manual raw item for local testing.
- Optionally run local extraction for new raw items.

RSS ingestion, scheduled jobs, and deployment scripts are extension points, not required for the first generated skeleton.

## Configuration

Provide `.env.example` with:

- backend database URL.
- optional OpenAI API key.
- review confidence threshold.
- frontend API base URL.

The local default should work without external network calls.

## Quality Controls

The product depends on trust, so the skeleton must encode these safeguards early:

- Every viewpoint card must retain `source_url`.
- Every viewpoint card must retain `evidence_excerpt`.
- AI scores must be labeled as estimates.
- Paraphrases and media summaries must not be shown as direct quotes.
- Low-confidence or uncertain cards must enter review.
- Human review state must be represented in data, not only in UI.

## Testing Strategy

Backend tests should cover:

- health endpoint.
- people seed data loading.
- manual raw item submission.
- mock extraction output shape.
- review queue routing for low-confidence or uncertain cards.

Frontend tests can start light:

- component rendering for viewpoint cards.
- evidence/source visibility.
- review action controls.

End-to-end browser testing is useful after the first frontend implementation exists.

## Out Of Scope For First Skeleton

- Full RSS ingestion.
- Google Alerts automation.
- YouTube API integration.
- Production PostgreSQL deployment.
- Real OpenAI extraction quality tuning.
- User accounts.
- Search ranking.
- Notification system.

These are intentionally deferred so the generated project can remain coherent and locally runnable.

## Implementation Sequence

1. Create monorepo structure and root documentation.
2. Build backend models, database setup, seed data, and core API routes.
3. Add mock extraction service and prompt templates.
4. Build frontend pages against backend API or local fallback data.
5. Add scripts for seeding and manual ingestion.
6. Add basic tests and local run instructions.

## Open Decisions

The implementation should make conservative defaults:

- Use SQLite locally.
- Use mock extraction unless an API key is present.
- Use Chinese summaries because `product.md` specifically mentions `summary_zh`.
- Use seeded data for the top 20 target figures from the product document.
- Keep authentication out of scope until the review workflow has real users.
