# Dual Entry And Idea Review Design

Date: 2026-07-20

## 1. Product Goal

AI Era Signals should provide two clear product entry points:

1. Read Signals: source-first reading, review, and saving of AI thinker signals.
2. Review Idea: idea-first validation, where the user enters a thought and the system helps decide what evidence is needed.

This keeps the product aligned with AI-ROS:

```text
External source -> Resonance Card -> Knowledge asset
Personal idea -> Hypotheses -> Evidence plan -> Idea judgment
```

The first entry answers: "What should I pay attention to?"

The second entry answers: "Does my idea have enough evidence to continue?"

## 2. Target User

The first-stage user is the project owner.

The feature supports personal AI R&D judgment, including career, learning, product, technical, and startup decisions.

## 3. MVP Boundary

The MVP includes:

- A home page with two large entry buttons.
- A Read Signals entry that routes to a dedicated `/signals` feed.
- A Review Idea entry that routes to a new Ideas page.
- A first version of idea review that accepts one freeform idea.
- A model-generated structured review with evidence requirements and matched existing cards.

The MVP does not include:

- Full web search.
- Automatic scraping triggered by an idea.
- Background idea tracking.
- Final truth judgments.
- Automatic export to Pattern Library or Decision Library.

## 4. Never Fake

The system must not fake:

- Real source retrieval.
- Model generation.
- Human review.
- Evidence support.
- Source reliability.
- Final correctness.

If there is not enough evidence, the output must clearly say:

```text
Evidence insufficient.
证据不足。
```

## 5. User Experience

### Home Page

Use two large entry buttons:

```text
Read Signals
查看已抓取、已分析、可审核的 AI 人物信号。

Review Idea
输入一个想法，让系统拆解假设、匹配已有证据，并告诉你下一步该查什么。
```

Routes:

```text
/          Dual-entry home page
/signals
/ideas
```

The existing signal feed should move from `/` to `/signals`. The `/` route should become a lightweight entry page with no feed data loading.

### Ideas Page

The page should focus on one primary action:

```text
Enter idea -> Review idea
```

Input example:

```text
I think entry-level programming jobs will shrink, but AI workflow design roles will increase.
```

Output sections:

- Idea summary.
- Hypotheses.
- Evidence needed.
- Matched existing cards.
- Preliminary judgment.
- Next actions.
- Generation source.

## 6. Core Objects

### Idea

User-submitted thought or judgment.

Suggested fields:

```text
id
content
created_at
status
```

### Hypothesis

A smaller claim extracted from the idea.

Suggested fields:

```text
claim_zh
claim_en
dimension
evidence_needed
```

### Evidence Requirement

The kind of evidence needed to support or challenge a hypothesis.

Examples:

```text
AI leader public statements
Hiring trend data
Company blog or product announcement
Research paper or labor report
Existing ViewpointCard
```

### Matched Source

An existing `ViewpointCard` that may support, challenge, or contextualize the idea.

Suggested fields:

```text
viewpoint_card_id
relationship: supports | challenges | contextualizes | weak_match
reason_zh
```

### Idea Judgment Card

The generated review result.

Suggested fields:

```text
idea_summary_zh
hypotheses
evidence_needed
matched_cards
preliminary_judgment
next_actions
generation_meta
review_status
```

## 7. Data Flow

```text
User idea
-> Ideas page
-> POST /ideas/review
-> IdeaReviewService
-> IdeaReviewAgent
-> query existing ViewpointCards
-> generate Idea Judgment Card
-> frontend displays review result
-> user saves, skips, or sends to review
```

The first implementation should use existing `ViewpointCard` data before adding external search.

## 8. AI / Rules / Human Boundary

### AI Responsibilities

- Summarize the idea.
- Split the idea into hypotheses.
- Describe what evidence is needed.
- Match existing cards by semantic relevance.
- Produce a preliminary judgment.
- Generate next actions.

### Rule Responsibilities

- Require non-empty idea input.
- Limit idea length.
- Reject empty or obviously invalid requests.
- Label missing evidence as insufficient.
- Preserve `generation_meta`.
- Avoid treating fallback output as verified model output.

### Human Responsibilities

- Decide whether the idea matters.
- Verify original sources.
- Decide whether to save, skip, or continue research.
- Approve any long-term knowledge export.

## 9. Preliminary Judgment Labels

Use a small fixed set:

```text
insufficient_evidence
partially_supported
partially_challenged
worth_tracking
not_relevant
```

Do not use labels like `true` or `false` in the MVP.

## 10. AI Evaluation

### AI Task

Convert a user idea into a structured, evidence-aware review.

### Expected Output

The agent must return:

```text
idea_summary_zh
hypotheses
evidence_needed
matched_cards
preliminary_judgment
next_actions
confidence_reason
needs_review
generation_meta
```

### Failure Handling

If the model fails:

- Return a clear failure state.
- Do not fabricate evidence.
- Optionally provide local rule guidance, marked as fallback.
- Keep `needs_review = true`.

### Human Review Boundary

Any idea judgment with insufficient evidence, fallback generation, or weak matched sources must stay reviewable.

## 11. Implementation Strategy

Phase 1:

- Add dual-entry home page.
- Add `/ideas` page with form and result display.
- Add backend request/response schema.
- Implement idea review using existing `ViewpointCard` data only.
- Store or return `generation_meta`.

Phase 2:

- Persist ideas and idea judgment cards.
- Add review/save/skip actions.
- Add filters for idea history.

Phase 3:

- Add external search connectors.
- Add scheduled follow-up.
- Add export into Pattern Library or Decision Library.

## 12. Validation

Manual validation:

1. Open home page.
2. Confirm two entry buttons are visible.
3. Click Read Signals.
4. Confirm it opens the signal feed.
5. Click Review Idea.
6. Submit an idea.
7. Confirm the result says whether evidence is insufficient, partially supportive, or worth tracking.
8. Confirm source cards are shown only when they exist.
9. Confirm generation source is visible.

Automated validation:

- Backend service test for idea review.
- API test for `/ideas/review`.
- Frontend test for home page dual-entry copy.
- Frontend test for Ideas page output sections.

## 13. Rollback

Rollback is simple because Phase 1 should avoid destructive database migration.

If implementation fails:

- Remove `/ideas` page.
- Remove `/ideas/review` route.
- Restore home page to previous single-entry layout.
- Keep existing Signals, People, Review, and Daily routes unchanged.

## 14. Persistence Decision

Phase 1 should return Idea Judgment Cards ephemerally.

The system should persist an Idea Judgment Card only after the user clicks Save.

This keeps the first implementation smaller and prevents low-quality model drafts from becoming durable knowledge assets by default.
