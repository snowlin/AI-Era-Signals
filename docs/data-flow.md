# 数据流

记录核心功能从用户操作到最终页面反馈的数据流。

## 1. 读信息：Signals

用户点击 `Read Signals` 或导航 `Signals`

↓

`frontend/src/app/signals/page.tsx`

↓

`getPeople()` + `getViewpoints(filters)`

↓

`frontend/src/lib/api.ts`

↓

`GET /people` + `GET /viewpoints`

↓

`backend/app/api/routes.py`

↓

SQLite: `people` + `viewpoint_cards`

↓

`PersonTabs` + `ViewpointCard`

↓

用户看到按人物聚合的已审核信号卡。

## 2. 验证想法：Ideas

用户点击 `Review Idea`

↓

`frontend/src/app/ideas/page.tsx`

↓

用户输入想法并点击 `Review idea`

↓

页面内状态：`idea` / `isSubmitting` / `error` / `result`

↓

`reviewIdea({ idea })`

↓

浏览器同源请求 `POST /api/ideas/review`

↓

`frontend/src/app/api/ideas/review/route.ts`

↓

Next.js 服务端转发到 FastAPI `POST /ideas/review`

↓

`backend/app/api/routes.py`

↓

`backend/app/services/idea_review.py`

↓

读取 `review_status == approved` 的 `ViewpointCard`

↓

本地规则先召回相关信号卡，形成 `matched_signals`

↓

如果 `matched_signals` 为空，直接返回 `insufficient_evidence`，不调用 Ollama。`generation_meta.provider` 为 `local_rules`，并带有 `skip_reason: no_matched_signals`

↓

如果 `matched_signals` 非空：

↓

`get_idea_thought_agent()`

↓

默认调用 Ollama `/api/chat` 生成 Thought Agent 结果；如果 Ollama 不可用，明确回退到 `local_rules`

↓

生成：

- `preliminary_judgment`
- `summary_en`
- `summary_zh`
- `resonance_reason_zh`
- `five_dimension_judgment`
- `matched_signals`
- `evidence_gaps_zh`
- `next_actions_zh`
- `knowledge_deposit_value_zh`
- `generation_meta`

↓

返回前端临时结果。

注意：Phase 1 不保存想法评审结果，`generation_meta.persisted` 必须是 `false`。如果 `generation_meta.provider` 是 `local_rules` 且 `fallback_used` 为 `true`，表示系统尝试过 Ollama 但失败后回退。

## 3. 人工审核

用户进入 `Review`

↓

`frontend/src/app/review/page.tsx`

↓

`getReviewQueue()`

↓

`GET /review-queue`

↓

`review.py:list_pending_review_cards`

↓

用户点击审核动作

↓

`POST /viewpoints/{id}/review`

↓

更新 `ViewpointCard.review_status` 与 `human_reviewed`

↓

后续 `/signals` 只读取 approved 卡片。
