# Essence Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add essence analysis generation and AI-ROS display for long-lived conclusions.

**Architecture:** Store `essence_analysis` as a JSON field on `ViewpointCard`. Generate and sanitize it in `thought_agent.py`, pass it through `thought_card_service.py`, normalize it in the frontend API layer, and render it in AI-ROS cards.

**Tech Stack:** FastAPI, SQLAlchemy, SQLite JSON column, Pydantic, Next.js App Router, TypeScript.

## Global Constraints

- Do not fake factual source reliability.
- Empty object `{}` means essence analysis was not generated.
- UI must label the output as AI-generated analysis, not objective fact.
- No new dependencies.

---

### Task 1: Backend Field And Thought Agent

**Files:**
- Modify: `backend/app/models.py`
- Modify: `backend/app/database.py`
- Modify: `backend/app/schemas.py`
- Modify: `backend/app/services/thought_agent.py`
- Modify: `backend/app/services/thought_card_service.py`
- Modify: `backend/app/services/ingestion.py`
- Modify: `backend/app/prompts/thought_agent.txt`
- Test: `backend/tests/test_models.py`
- Test: `backend/tests/test_api.py`
- Test: `backend/tests/test_thought_agent.py`
- Test: `backend/tests/test_services.py`

**Interfaces:**
- Produces: `essence_analysis: dict[str, object]`
- Produces: `sanitize_essence_analysis(value: object) -> dict[str, object]`

- [ ] Write failing tests for model column, API response, local Thought Agent generation, Ollama JSON parsing, and default empty fields.
- [ ] Implement minimal backend field, migration, schema, agent sanitizer, local generation, and service mapping.
- [ ] Run backend tests where dependencies are available.

### Task 2: Frontend Normalize And Display

**Files:**
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/api.ts`
- Modify: `frontend/src/components/ViewpointCard.tsx`
- Test: `frontend/tests/test_data_source_status.py`
- Test: `frontend/tests/test_ai_ros_information_architecture.py`

**Interfaces:**
- Consumes: `ViewpointCard.essence_analysis`
- Renders: `本质分析`

- [ ] Write failing frontend static tests for type, normalization, and AI-ROS display.
- [ ] Implement TypeScript type, API normalization, and AI-ROS card section.
- [ ] Run TypeScript and Next build.

