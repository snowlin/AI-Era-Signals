# 项目地图

更新时间：2026-07-18

本文件记录 AI Era Signals 当前代码结构、入口、页面、组件、API、数据模型和核心数据流。它的作用是帮助人和 AI 快速接管项目，避免项目逐渐变成黑盒。

## 1. 项目入口

### 根入口

- `start.sh`
  - 一键启动后端 FastAPI 和前端 Next.js。
  - 读取根目录 `.nvmrc`，通过 nvm 固定使用 Node.js `v22.13.1`。
  - 会检查 `backend/.venv` 和 `frontend/node_modules`。
  - 默认后端地址：`http://localhost:8000`
  - 默认前端地址：`http://localhost:3000`

- `start-ollama.sh`
  - 本地 Ollama 相关启动脚本。

### 后端入口

- `backend/app/main.py`
  - 创建 FastAPI app。
  - 在 `lifespan` 中调用 `create_db()` 建表/轻量迁移。
  - 调用 `seed_database()` 写入默认人物和默认来源。
  - 挂载 `app.api.routes.router`。

- `backend/app/api/routes.py`
  - 后端 HTTP API 的主路由文件。

- `backend/app/database.py`
  - SQLAlchemy engine、`SessionLocal`、`Base`、`get_db()`。
  - `create_db()` 负责创建表，并调用 `ensure_sqlite_schema()` 给旧 SQLite 表补新字段。

### 前端入口

- `frontend/src/app/layout.tsx`
  - Next.js App Router 根布局。
  - 引入全局样式 `globals.css`。
  - 渲染品牌入口和 `PrimaryNav`。

- `frontend/src/app/page.tsx`
  - 首页 Signals 页面。
  - 读取 URL 查询参数，调用 `getPeople()` 和 `getViewpoints()`。
  - 通过 `PersonTabs` 按人物聚合展示卡片。

### CLI / 脚本入口

- `scripts/seed_backend.py`
  - 建表并写入种子数据。

- `scripts/manual_ingest.py`
  - 手动提交一条 raw item。

- `scripts/rss_ingest.py`
  - 从 RSS、Google News RSS、GDELT、Reddit RSS、arXiv、GitHub Atom、Semantic Scholar 等来源抓取候选内容。
  - 通过人物名称匹配后写入 raw item 并生成卡片。

- `scripts/process_pending_items.py`
  - 处理待处理 raw items。
  - 支持刷新已有卡片洞察、通过 `thought_card_service.py` 只回填 AI-ROS thought 字段、筛选低质量 raw items。

- `scripts/generate_daily_report.py`
  - 从 approved cards 生成本地 Markdown 日报。

## 2. 页面目录

前端使用 Next.js App Router。

- `frontend/src/app/layout.tsx`
  - 全局 shell：品牌、主导航、页面容器。

- `frontend/src/app/page.tsx`
  - `/`
  - Signals 首页。
  - 支持搜索、quote type 过滤、人物 tab 聚合。

- `frontend/src/app/people/page.tsx`
  - `/people`
  - 展示 20 个追踪人物、组织、角色、角色来源链接、验证时间、关键词。

- `frontend/src/app/review/page.tsx`
  - `/review`
  - 展示需要人工复核的卡片。
  - 通过 Server Action 提交 approve/reject，并在提交后刷新 Review、Signals、Daily 页面缓存。

- `frontend/src/app/reports/daily/page.tsx`
  - `/reports/daily`
  - 展示当天 approved cards 生成的日报页面。
  - 当前只取本地当天时间范围内的 approved cards。

- `frontend/src/app/globals.css`
  - 全局样式、布局、卡片、导航、表格、响应式规则。

## 3. Components

- `frontend/src/components/PrimaryNav.tsx`
  - 主导航。
  - 是 client component。
  - 使用 `usePathname()` 判断当前 tab，并设置 `aria-current="page"`。

- `frontend/src/components/DataSourceStatus.tsx`
  - 是 client component。
  - 展示 Backend / Source / API 状态。
  - 把页面返回的 source meta 写入轻量 UI Store。

- `frontend/src/components/ReviewActions.tsx`
  - 是 client component。
  - 接收 Review Server Action。
  - 展示 approve/reject 的 loading 状态和提交失败提示。

- `frontend/src/components/PersonTabs.tsx`
  - 首页人物 tab。
  - 保留搜索和 quote type 参数。
  - 显示每个人当前匹配到的 signal 数量。

- `frontend/src/components/ViewpointCard.tsx`
  - 核心卡片组件。
  - 展示 quote type、review status、人物信息、三个 score、英文 signal、证据、中文解读、职业/成长影响。
  - 已扩展 `AI-ROS decision layer`：共鸣原因、五维判断、下一步行动、知识沉淀价值。

- `frontend/src/components/ScorePill.tsx`
  - 显示 Career / Growth / Confidence 百分比。
  - 明确标注 `AI estimate`。

- `frontend/src/components/PersonTable.tsx`
  - `/people` 页面表格。
  - 人名链接到首页人物过滤。
  - 角色链接跳转到 `role_source_url`。

## 4. API

后端 API 均定义在 `backend/app/api/routes.py`。

- `GET /health`
  - 返回后端健康状态。

- `GET /people`
  - 返回追踪人物列表。
  - 响应模型：`PersonResponse`

- `GET /viewpoints`
  - 返回 `review_status = approved` 的卡片。
  - 支持查询参数：
    - `q`
    - `person_id`
    - `quote_type`
    - `created_from`
    - `created_to`
  - 响应模型：`ViewpointCardResponse`

- `GET /review-queue`
  - 返回 `review_status = pending` 的卡片。

- `POST /raw-items/manual`
  - 手动创建 raw item。
  - 后端会执行抽取、洞察生成、review 路由，并返回 `ManualRawItemResponse`。

- `POST /viewpoints/{viewpoint_id}/review`
  - 审核卡片。
  - 支持 `approved`、`rejected`。
  - `/review` 页面已通过 Server Action 接入这个接口。

前端 API 封装在 `frontend/src/lib/api.ts`。

- `getPeople()`
- `getViewpoints(filters?)`
- `getReviewQueue()`
- `getDailyReport()`

`fetchJson()` 使用 `NEXT_PUBLIC_API_BASE_URL`，默认 `http://localhost:8000`。如果后端不可达，会使用 `fallback-data.ts` 中的本地 fallback。

## 5. Store

当前有一个轻量前端 UI Store。

- 文件：`frontend/src/lib/store.tsx`
- 实现方式：React Context + `useReducer`。
- 未引入 Redux、Zustand、Pinia 等额外依赖。
- Store 只保存跨页面 UI 状态，不保存业务数据列表。
- 当前保存：
  - `dataSource`
  - `reviewSubmittingIds`
  - `reviewError`
  - `globalNotice`
- 页面数据主要由 Next.js server components 直接调用 `frontend/src/lib/api.ts` 获取。
- 首页筛选状态保存在 URL query params 中：
  - `q`
  - `person_id`
  - `quote_type`
- Daily 页面当天范围在 `getDailyReport()` 内部生成，不写入全局状态。
- `Person[]`、`ViewpointCard[]`、`DailyReport` 不进入 Store，避免前端状态和后端数据库产生双重真实来源。

## 6. Hooks

当前没有独立 hooks 目录，但 Store 暴露了两个项目级 hook。

- `frontend/src/lib/store.tsx`
  - `useAppStore()`
  - `useAppDispatch()`

其他使用的 React/Next hook：

- `frontend/src/components/PrimaryNav.tsx`
  - `usePathname()`：用于导航高亮。
- `frontend/src/components/DataSourceStatus.tsx`
  - `useEffect()`：把页面获得的 backend/source meta 写入全局 UI Store。

其他页面大多是 server components，不使用客户端 hooks。

## 7. Utils

当前没有单独的 `utils/` 目录。工具函数分散在对应模块中。

### 前端工具函数

- `frontend/src/lib/api.ts`
  - `fetchJson()`
  - `attachPeople()`
  - `buildQueryString()`
  - `filterFallbackCards()`
  - `buildDailyReportHeadline()`
  - `getTodayDateRange()`

- `frontend/src/app/page.tsx`
  - `firstParam()`
  - `parseFilters()`
  - `countSignalsByPerson()`

- `frontend/src/components/PersonTabs.tsx`
  - `tabHref()`

- `frontend/src/components/PrimaryNav.tsx`
  - `isActivePath()`

### 后端工具函数

- `backend/app/services/extraction.py`
  - `ScoreInput`
  - `ScoreResult`
  - `LocalScoreAgent`
  - `OllamaScoreAgent`
  - `get_score_agent()`
  - `create_extraction_service()`
  - `clean_source_text()`
  - `normalize_abbreviations()`
  - `estimate_scores()`
  - `weighted_term_score()`
  - `clamp_score()`
  - `first_sentence()`

- `backend/app/services/quality_filter.py`
  - `assess_item_quality()`
  - `source_reliability()`
  - `low_value_reason_for()`

- `backend/app/services/insight_agent.py`
  - `_compact()`
  - `_word_count()`
  - `_title_anchor()`
  - `_extract_ollama_content()`
  - `_parse_json_object()`
  - `_required_string()`

- `backend/app/services/thought_agent.py`
  - `LocalThoughtAgent`
  - `OllamaThoughtAgent`
  - `get_thought_agent()`
  - `infer_pattern_tags()`
  - `sanitize_pattern_tags()`

- `scripts/rss_ingest.py`
  - feed URL 构造、RSS/Atom/JSON 解析、人物匹配、来源处理等工具函数。

## 8. 数据模型

核心模型定义在 `backend/app/models.py`。

### Person

追踪人物。

关键字段：

- `name`
- `slug`
- `organization`
- `role_title`
- `role_source_url`
- `last_verified_at`
- `tracking_keywords`
- `tier`

关系：

- 一个 person 有多个 `raw_items`
- 一个 person 有多个 `viewpoint_cards`

### Source

来源记录。

关键字段：

- `name`
- `source_type`
- `url`
- `reliability_note`

关系：

- 一个 source 有多个 `raw_items`

### RawItem

抓取或手动提交的原始内容。

关键字段：

- `source_id`
- `person_id`
- `title`
- `source_url`
- `published_at`
- `raw_text`
- `status`

常见状态：

- `new`
- `processing`
- `processed`
- `not_relevant`
- `needs_review`
- `failed`

### ViewpointCard

结构化观点卡片，也是当前前端展示的核心数据单位。

关键字段：

- `quote_type`
- `viewpoint`
- `summary_zh`
- `career_implication_zh`
- `growth_implication_zh`
- `product_implication_zh`
- `technical_implication_zh`
- `startup_implication_zh`
- `pattern_tags`
- `decision_notes`
- `reusable_principle`
- `knowledge_export_status`
- `career_relevance_score`
- `growth_relevance_score`
- `confidence_score`
- `evidence_excerpt`
- `source_url`
- `review_status`
- `human_reviewed`

### Pydantic Schemas

定义在 `backend/app/schemas.py`。

- `PersonResponse`
- `ManualRawItemCreate`
- `ViewpointCardResponse`
- `RawItemResponse`
- `ManualRawItemResponse`
- `ReviewRequest`
- `ReviewResponse`

前端对应类型定义在 `frontend/src/lib/types.ts`。

## 9. 当前数据流

### 启动数据流

```text
./start.sh
->
backend/.venv/bin/python -m uvicorn app.main:app
->
backend/app/main.py lifespan
->
create_db()
->
ensure_sqlite_schema()
->
seed_database()
->
FastAPI ready

frontend Next.js dev server
->
frontend/src/app/layout.tsx
->
页面 server component
->
frontend/src/lib/api.ts
->
FastAPI API
```

### RSS 抓取数据流

```text
scripts/rss_ingest.py
->
collect_feed_urls()
->
load_feed_items()
->
matches_person()
->
assess_item_quality()
->
ingest_manual_raw_item()
->
create_extraction_service()
-> MockExtractionService.extract()
-> ScoreAgent.score()
->
get_insight_agent().analyze()
->
thought_card_service.build_thought_card_fields()
->
ViewpointCard
->
processed / needs_review / not_relevant
```

### 手动提交数据流

```text
POST /raw-items/manual
->
ManualRawItemCreate
->
ingest_manual_raw_item()
->
RawItem(status="processing")
->
create_extraction_service()
-> MockExtractionService.extract(raw_text)
-> ScoreAgent.score()
->
apply_extraction_result()
->
InsightAgent.analyze()
->
thought_card_service.build_thought_card_fields()
->
ViewpointCard
->
review_status = approved 或 pending
```

### 首页 Signals 数据流

```text
frontend/src/app/page.tsx
->
parseFilters(searchParams)
->
getPeople()
->
getViewpoints({ q, quote_type })
->
GET /people
GET /viewpoints
->
attachPeople()
->
countSignalsByPerson()
->
PersonTabs
->
ViewpointCard[]
```

首页最终按 `activePersonId` 过滤展示单个人的卡片。

### People 页面数据流

```text
frontend/src/app/people/page.tsx
->
getPeopleWithMeta()
->
GET /people
->
DataSourceStatus
->
PersonTable
```

### Review 页面数据流

```text
frontend/src/app/review/page.tsx
->
getReviewQueueWithMeta()
->
GET /review-queue
->
DataSourceStatus
->
ViewpointCard
->
ReviewActions
```

ReviewActions 负责 loading/error UI；后端数据库仍是 review 状态的真实来源。

### Daily 页面数据流

```text
frontend/src/app/reports/daily/page.tsx
->
getDailyReport()
->
getTodayDateRange()
->
getViewpoints({ created_from, created_to })
->
GET /viewpoints?created_from=...&created_to=...
->
buildDailyReportHeadline(cards)
->
top_cards = cards.slice(0, 3)
->
ViewpointCard[]
```

Daily 只展示当天 created_at 范围内的 approved cards。

### Review 状态流

```text
ViewpointCard(review_status="pending")
->
GET /review-queue
->
人工查看来源和证据
->
Review page Server Action
->
POST /viewpoints/{id}/review
->
review_status = approved / rejected / pending
human_reviewed = true
->
approved cards 进入首页和 Daily
```

## 10. 当前架构边界

- 后端负责数据模型、数据处理、质量筛选、洞察生成、review 路由。
- 前端负责读取 API、展示筛选、人物聚合、证据展示、AI-ROS thought layer 展示。
- 当前没有认证系统。
- 当前没有前端全局状态管理。
- 当前没有自定义 hooks 层。
- 当前没有独立 utils 目录。
- 当前没有真正的前端 Review 提交动作。
- 当前 AI-ROS thought layer 已有独立 Thought Agent v2，优先生成共鸣原因、五维判断、下一步行动、知识沉淀价值；长期知识库导出和 Pattern Library / Decision Library 仍是后续工作。



<!-- ai-development:start docs/project-map.md -->
# 项目地图

记录项目入口、目录职责、核心模块和重要文件。

## 项目入口

- `backend/app/main.py`：FastAPI 应用入口，挂载 `backend/app/api/routes.py`。
- `frontend/src/app/layout.tsx`：Next.js App Router 根布局，包含全局导航。
- `frontend/src/app/page.tsx`：产品首页，提供两个入口：读信息 `/signals` 与验证想法 `/ideas`。
- `start.sh`：本地开发启动脚本。

## 页面目录

- `frontend/src/app/page.tsx`：首页双入口，不直接加载信号数据。
- `frontend/src/app/signals/page.tsx`：信号流页面，承接原首页的信息流、筛选和人物 tab。
- `frontend/src/app/ideas/page.tsx`：想法验证页面，提交用户想法并展示临时评审结果。
- `frontend/src/app/people/page.tsx`：人物列表。
- `frontend/src/app/review/page.tsx`：人工审核队列。
- `frontend/src/app/reports/daily/page.tsx`：日报页面。

## Components

- `frontend/src/components/PrimaryNav.tsx`：主导航，当前包含 Signals、Ideas、People、Review、Daily。
- `frontend/src/components/PersonTabs.tsx`：人物筛选 tab，现在生成 `/signals?...` 链接。
- `frontend/src/components/ViewpointCard.tsx`：信号卡展示。
- `frontend/src/components/PersonTable.tsx`：人物表格。
- `frontend/src/components/ScorePill.tsx`：分数字段展示。

## API

- `GET /health`：后端健康检查。
- `GET /people`：读取追踪人物。
- `GET /viewpoints`：读取已审核信号卡，支持 query/person/quote_type/date 过滤。
- `GET /review-queue`：读取待人工审核卡片。
- `POST /raw-items/manual`：手动录入来源并抽取信号。
- `POST /viewpoints/{viewpoint_id}/review`：人工审核写入。
- `POST /ideas/review`：临时验证用户想法，不持久化结果。
- `POST /api/ideas/review`：Next.js BFF 代理路由，浏览器调用它，再由服务端转发到 FastAPI。

## Store

- 当前没有全局 Store。
- `/ideas` 使用页面内 `useState` 保存输入、loading、错误和临时结果。
- 信息流页面通过 Server Component 直接调用 `frontend/src/lib/api.ts`。

## Utils / Services

- `frontend/src/lib/api.ts`：前端 API client，包含 fallback 读取逻辑和 `reviewIdea()`；`reviewIdea()` 调用同源 `/api/ideas/review`。
- `frontend/src/app/api/ideas/review/route.ts`：Next.js Route Handler，只做 BFF 转发，不执行模型判断。
- `frontend/src/lib/types.ts`：前端共享类型。
- `backend/app/services/ingestion.py`：录入和处理 raw item。
- `backend/app/services/insight_agent.py`：职业/成长启示生成。
- `backend/app/services/idea_review.py`：想法验证服务，先用已审核 `ViewpointCard` 做证据召回，再由 Ollama Thought Agent 生成共鸣原因、五维判断、下一步行动和知识沉淀价值；失败时回退到本地规则。
- `backend/app/services/review.py`：人工审核状态变更。

## 数据模型

- `Person`：追踪人物。
- `Source`：来源。
- `RawItem`：原始抓取或手动录入内容。
- `ViewpointCard`：结构化 AI 信号卡。
- `IdeaReviewResult`：临时想法验证结果，不进入数据库，包含 `generation_meta` 用来区分 Ollama 生成与 local fallback。

## 当前数据流

- 读信息：用户进入 `/signals` -> 前端 `getPeople()` / `getViewpoints()` -> 后端 `/people` / `/viewpoints` -> SQLite -> UI。
- 验证想法：用户进入 `/ideas` -> 输入想法 -> `reviewIdea()` -> `POST /api/ideas/review` -> Next.js 转发到 FastAPI `POST /ideas/review` -> `idea_review.review_idea()` -> 读取 approved `ViewpointCard` -> Ollama Thought Agent 生成判断 -> 返回临时结果 -> UI。
<!-- ai-development:end docs/project-map.md -->
