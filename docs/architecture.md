# 架构说明

更新时间：2026-07-18

本文档分析 AI Era Signals 当前架构：为什么这样设计、模块如何通信、状态如何流动、哪里耦合、哪里容易扩展。

## 1. 架构总览

AI Era Signals 当前是一个本地优先的 AI 信号追踪 MVP。

整体架构：

```text
Source feeds / manual input / scripts
->
FastAPI backend
->
SQLite database
->
Next.js frontend
->
Signals / People / Review / Daily UI
```

核心目标不是做通用新闻站，而是把 AI 关键人物公开内容转成可信、可复核、可扩展的结构化卡片。

当前技术选择：

- 后端：FastAPI + SQLAlchemy + SQLite
- 前端：Next.js App Router + React Server Components
- AI/Agent：本地 Ollama、OpenAI 可选、本地规则 fallback
- 数据单位：`RawItem` -> `ViewpointCard`
- 质量控制：review status + evidence excerpt + source URL

## 2. 为什么这样设计

### 2.1 先做垂直 MVP，而不是大平台

项目只追踪 AI key figures 的公开观点，避免一开始变成泛新闻聚合器。

原因：

- 信息来源复杂，先限制领域可以降低归因错误。
- 人物列表固定，便于做 source matching 和人工复核。
- 产品价值集中在 career / growth / AI-ROS thought layer，而不是新闻数量。

对应代码：

- `backend/app/seed_data.py` 维护默认人物和来源。
- `scripts/rss_ingest.py` 通过人物名称匹配 feed item。
- `backend/app/services/quality_filter.py` 在入库前筛掉低质量内容。

### 2.2 用 SQLite 做本地原型

当前默认使用 SQLite。

原因：

- 本地启动简单。
- 适合 Antigravity / Codex 本地迭代。
- 方便直接观察 `people`、`raw_items`、`viewpoint_cards`。

代价：

- 没有正式迁移系统，当前用 `ensure_sqlite_schema()` 做轻量补列。
- 多用户和生产并发不是当前设计目标。

### 2.3 后端服务层集中处理数据转化

前端不做抽取、不做质量判断、不直接写数据库。

主要数据转化集中在：

- `backend/app/services/ingestion.py`
- `backend/app/services/extraction.py`
- `backend/app/services/insight_agent.py`
- `backend/app/services/quality_filter.py`
- `backend/app/services/review.py`

这样设计的原因：

- 数据来源、抽取、评分、review 路由都和业务可信度有关，应该在后端集中处理。
- CLI 脚本和 HTTP API 可以复用同一套服务逻辑。
- 后续替换更强 agent 或增加 Pattern Library 时，不必重写前端页面。

### 2.4 前端保持薄展示层

前端主要负责：

- 从 `frontend/src/lib/api.ts` 获取数据。
- 根据 URL query params 做筛选状态表达。
- 用组件展示人物、卡片、review 队列、日报。

这样设计的原因：

- MVP 阶段不需要 Redux/Zustand 等重型全局 store。
- Server Components 直接取数，页面结构简单。
- URL query params 让筛选状态可分享、可刷新。
- 当前轻量 Store 只保存 backend/source meta、review 提交中标记、错误提示和全局通知，不保存业务数据列表。

### 2.5 Review 优先于自动发布

卡片有 `review_status` 和 `human_reviewed`。

后端只在 `/viewpoints` 返回 approved cards，pending cards 进入 `/review-queue`。

这样设计的原因：

- 来源归因和 AI 解读都可能出错。
- 不确定内容不能进入主 feed。
- 每张卡都保留 source URL 和 evidence excerpt，方便人工核查。

## 3. 模块如何通信

### 3.1 后端模块通信

```text
FastAPI route
->
Pydantic schema
->
SQLAlchemy Session
->
service layer
->
SQLAlchemy model
->
SQLite
```

主要调用关系：

```text
backend/app/main.py
->
backend/app/api/routes.py
->
backend/app/services/*
->
backend/app/models.py
->
backend/app/database.py
```

具体例子：

```text
POST /raw-items/manual
->
ManualRawItemCreate
->
ingest_manual_raw_item()
->
create_extraction_service()
-> MockExtractionService.extract()
-> ScoreAgent.score()
->
apply_extraction_result()
->
get_insight_agent().analyze()
->
thought_card_service.build_thought_card_fields()
->
ViewpointCard
```

### 3.2 前端模块通信

```text
Next.js page
->
frontend/src/lib/api.ts
->
FastAPI endpoint
->
frontend/src/lib/types.ts
->
React components
```

主要调用关系：

```text
frontend/src/app/page.tsx
->
getPeople()
getViewpoints()
->
PersonTabs
ViewpointCard
```

```text
frontend/src/app/reports/daily/page.tsx
->
getDailyReport()
->
getViewpoints(today range)
->
ViewpointCard
```

### 3.3 CLI 与后端服务通信

CLI 脚本不通过 HTTP 调后端，而是直接复用后端 Python 服务和数据库 session。

```text
scripts/*.py
->
sys.path includes backend
->
create_db()
->
SessionLocal()
->
backend/app/services/*
```

这种设计的好处：

- 本地任务简单。
- RSS ingest、manual ingest、daily report、pending processing 共用后端逻辑。
- 不需要后台服务常驻也能跑数据任务。

代价：

- CLI 和后端运行时共享同一套 Python app 内部结构。
- 如果服务层函数签名频繁变化，脚本也要同步调整。

## 4. 状态如何流动

### 4.1 Raw item 状态

`RawItem.status` 表示原始内容处理状态。

常见流动：

```text
new
->
processing
->
processed
```

低质量或不相关：

```text
new / processing
->
not_relevant
```

需要人工复核：

```text
processing
->
needs_review
```

处理失败：

```text
processing
->
failed
```

状态由 `backend/app/services/ingestion.py` 和 `backend/app/services/quality_filter.py` 驱动。

### 4.2 Viewpoint card 状态

`ViewpointCard.review_status` 控制卡片是否进入主 feed。

```text
pending
->
approved
->
首页 Signals / Daily
```

```text
pending
->
rejected
->
不进入主 feed
```

后端行为：

- `/viewpoints` 只返回 `approved`。
- `/review-queue` 返回 `pending`。
- `/viewpoints/{id}/review` 修改 review 状态并设置 `human_reviewed = true`。

### 4.3 前端页面状态

当前有轻量全局 UI Store，但不保存业务数据列表。

页面状态来自：

- URL query params：`q`、`person_id`、`quote_type`
- API 返回数据：people、viewpoints、review queue
- Daily 内部计算的当天时间范围
- `frontend/src/lib/store.tsx`：backend/source meta、review 提交中标记、错误提示、全局通知

首页状态流：

```text
searchParams
->
parseFilters()
->
getViewpoints({ q, quote_type })
->
countSignalsByPerson()
->
activePersonId
->
ViewpointCard list
```

### 4.4 Agent 状态

Agent 本身不持久化运行状态。

每次处理时：

```text
InsightInput
->
Ollama / OpenAI / LocalInsightAgent
->
InsightResult
->
career_implication_zh / growth_implication_zh / needs_review
```

如果 Ollama 不可用：

- 写入明确的未生成文案。
- `needs_review = true`
- 卡片进入 Review。

## 5. 当前耦合点

### 5.1 `ingestion.py` 是业务编排中心，职责偏多

文件：`backend/app/services/ingestion.py`

它同时负责：

- 创建 raw item。
- 调用 extraction。
- 调用 insight agent。
- 决定 review status。
- 创建和刷新 ViewpointCard。
- 处理 pending raw items。
- 筛选已有 raw items。

AI-ROS thought fields 已经拆成两层：

- `backend/app/services/thought_card_service.py`：组装 `RawItem`、extraction result、career/growth insight，并把 agent 结果映射成 `ViewpointCard` 字段。
- `backend/app/services/thought_agent.py`：真正生成共鸣原因、五维判断、下一步行动、知识沉淀价值，并派生旧的 product / technical / startup 兼容字段。

`ingestion.py` 只负责调用和写入结果。

影响：

- 目前 MVP 可接受，因为业务链路集中、容易追踪。
- Thought Card 生成已经从 ingestion 中移出。真实 Thought Agent 会基于已有 `RawItem` 证据生成 v2 决策卡片结构；证据不足或模型不可用时，字段为空并标记 `needs_review`，避免 UI 展示假洞察。
- 后续如果继续加入多阶段 processing、Pattern Library、Decision Library，`ingestion.py` 仍可能继续膨胀。

建议：

- 短期保留 ingestion 的编排职责。
- 下一次服务拆分优先考虑：
  - `viewpoint_query_service.py`
  - `processing_service.py`
  - `card_refresh_service.py`

### 5.2 Route 层直接写查询逻辑

文件：`backend/app/api/routes.py`

`GET /viewpoints` 在 route 中直接拼 SQLAlchemy query。

影响：

- 当前查询简单，直接写在 route 可读。
- 后续如果搜索字段、排序、分页、person 聚合、AI-ROS tags 过滤增加，route 会变厚。

建议：

- 后续提取 `list_approved_viewpoint_cards()` 到 service 或 query module。

### 5.3 前端 API fallback 混合了网络层和本地降级逻辑

文件：`frontend/src/lib/api.ts`

`fetchJsonWithMeta()` 在请求失败时返回 fallback，同时携带 `sourceMode` 和 `backendStatus`。

影响：

- 本地开发体验好，后端不可达时页面不崩。
- Signals、People、Review、Daily 可以区分“真实后端数据”和“本地 fallback 数据”。
- `DataSourceStatus` 会把当前页面的 source meta 写入轻量前端 Store。

建议：

- 新增关键页面时继续复用 `DataSourceStatus`。

### 5.4 CLI 直接 import 后端内部模块

文件：`scripts/*.py`

脚本通过 `sys.path` 加入 `backend`，直接 import app 模块。

影响：

- 本地任务简单。
- 但脚本和后端内部结构耦合。

建议：

- MVP 保持。
- 若部署成长期自动化任务，改成 backend package console scripts 或后台 job runner。

### 5.5 前后端类型需要手动同步

文件：

- `backend/app/schemas.py`
- `frontend/src/lib/types.ts`

影响：

- 字段新增时需要同时改后端 schema 和前端 TS type。
- AI-ROS thought layer 已经体现这种同步成本。

建议：

- 短期用测试守住。
- 后续可以从 OpenAPI 生成前端类型。

## 6. 容易扩展的地方

### 6.1 数据源扩展容易

入口：

- `scripts/rss_ingest.py`
- `docs/source-account-manifest.csv`

原因：

- feed URL 构造函数集中。
- 人物匹配和质量筛选在入库前。
- 新来源可以先走 raw item，再复用后续抽取链路。

适合扩展：

- YouTube channel RSS
- Google Alerts RSS
- GitHub Atom
- arXiv
- Semantic Scholar
- 后续 X / LinkedIn / Facebook / TikTok API

### 6.2 Agent provider 扩展容易

入口：

- `backend/app/services/insight_agent.py`
- `backend/app/services/thought_agent.py`

原因：

- 已有 `InsightAgent` Protocol。
- 当前实现包含 `LocalInsightAgent`、`OpenAIInsightAgent`、`OllamaInsightAgent`。
- `get_insight_agent()` 通过 settings 选择 provider。
- 新增 `ThoughtAgent` Protocol，当前实现包含 `LocalThoughtAgent`、`OllamaThoughtAgent`。

适合扩展：

- 更快的本地 Ollama 模型。
- Separate career/growth agent and product/technical/startup agent。

### 6.3 UI 页面扩展容易

前端结构清晰：

- 页面在 `frontend/src/app/*`
- 组件在 `frontend/src/components/*`
- API 在 `frontend/src/lib/api.ts`
- 类型在 `frontend/src/lib/types.ts`

适合扩展：

- `/patterns`
- `/decisions`
- `/timeline`
- `/sources`
- `/viewpoints/[id]`

### 6.4 Review 流程容易完善

后端已有：

- `GET /review-queue`
- `POST /viewpoints/{id}/review`

前端已有：

- `/review`
- `ViewpointCard`
- `ReviewActions`
- Server Action
- approve/reject loading 状态
- 提交失败提示
- `reviewViewpointCard()` API helper

当前已经能从 `/review` 写入后端审核状态，并在提交中或失败时给用户明确反馈。下一步可以补充批量审核。

### 6.5 AI-ROS thought layer 已有字段基础

`ViewpointCard` 已有：

- product implication
- technical implication
- startup implication
- pattern tags
- decision notes
- reusable principle
- export status

这使后续从 Viewpoint Card 升级到 AI Thought Card 不需要先重做数据库大结构。

## 7. 架构观察

### [GOOD] 后端服务层可被 API 和 CLI 复用

- 文件：`backend/app/services/ingestion.py`
- 观察：HTTP API 和脚本都复用同一套 ingestion / processing 服务。
- 价值：减少重复逻辑，方便本地批处理。
- 代价：脚本与后端内部模块存在耦合。

### [GOOD] 主 feed 只暴露 approved cards

- 文件：`backend/app/api/routes.py`
- 观察：`GET /viewpoints` 从 `ViewpointCard.review_status == "approved"` 开始查询。
- 价值：默认保护用户不看到未审核或低可信内容。
- 代价：如果 Review 前端没完善，主页面可能长期为空。

### [MEDIUM] `ingestion.py` 未来容易变成过大的业务中心

- 文件：`backend/app/services/ingestion.py`
- 观察：原始内容处理、抽取、agent、review、刷新、筛选都在同一个文件。
- 风险：AI-ROS 扩展后会出现修改一个文件影响多条链路的问题。
- 建议：等引入 Pattern Library 或 Decision Library 时继续拆分长期知识库服务。
- 预计工作量：`[< 1 week]`

### [MEDIUM] 前端 fallback 会掩盖后端不可达

- 文件：`frontend/src/lib/api.ts`
- 观察：读取流已经引入 source metadata，Signals、People、Review、Daily 已通过 `DataSourceStatus` 写入全局 UI Store。
- 风险：后续新增页面如果不复用 `DataSourceStatus`，仍可能让用户混淆 backend 数据和 fallback 数据。
- 建议：新增关键页面时默认接入 `DataSourceStatus`。
- 预计工作量：`[< 1 day]`

### [LOW] 前后端类型手动同步

- 文件：`backend/app/schemas.py`、`frontend/src/lib/types.ts`
- 观察：字段需要手动维护两份。
- 风险：新增字段时容易漏改前端类型或 fallback。
- 建议：短期继续测试覆盖；中期考虑 OpenAPI 生成 TS 类型。
- 预计工作量：`[< 1 week]`

## 8. 当前架构边界

已经清楚的边界：

- 后端负责数据可信度、抽取、agent、review 路由、持久化。
- 前端负责展示、筛选、人物聚合、导航和卡片布局。
- CLI 负责本地批处理和数据导入。
- SQLite 是本地原型数据库，不是生产数据库目标。

还不清楚或未完成的边界：

- AI-ROS thought layer 已有独立生成层和 v2 决策卡片结构，但尚未接入 Pattern Library / Decision Library 的长期知识库写入。
- Pattern Library / Decision Library 尚未成为独立模块。
- 没有认证、权限、多用户和部署架构。

## 9. 下一步架构建议

优先级从高到低：

1. 给 `/viewpoints` 增加分页和更多筛选前，先把查询逻辑从 route 层移到 service。
2. 将 GitHub 深度抓取、论文抓取、视频抓取等继续放在 ingestion/source fetcher 层，不放进 `thought_card_service.py`。
3. 给 Review 增加批量审核。
4. 新增关键页面时默认接入 `DataSourceStatus`。
5. 当数据稳定后，再考虑 PostgreSQL、迁移工具和后台任务调度。



<!-- ai-development:start docs/architecture.md -->
# 架构说明

记录技术栈、项目分层、状态管理、接口层和架构边界。

## 为什么这样设计？

当前系统分成“来源信号”和“个人想法”两个入口：

- `/signals` 面向已抓取、已审核、可追溯的外部信息。
- `/ideas` 面向用户自己的想法，只做临时验证和证据提示。

这样可以避免把用户想法直接混进信号库，也避免把临时判断伪装成真实知识沉淀。

## 模块如何通信？

- 前端页面不直接访问数据库，只通过 `frontend/src/lib/api.ts` 调用后端。
- 浏览器端的 `/ideas` 不直接跨域请求 FastAPI，而是请求 Next.js 同源 BFF 路由 `/api/ideas/review`。
- Next.js BFF 路由只负责转发请求和统一错误边界，不调用 Ollama、不生成二次判断。
- 后端 API 层只负责请求/响应和依赖注入。
- 业务逻辑放在 `backend/app/services/*`。
- 数据模型集中在 `backend/app/models.py`，响应结构集中在 `backend/app/schemas.py`。

## 状态如何流动？

- `/signals` 是 Server Component，主要状态来自 URL query 和后端响应。
- `/ideas` 是 Client Component，页面内保存输入、loading、错误和临时结果。
- 人工审核结果写入数据库，想法验证结果不写入数据库。

## 哪些地方耦合？

- `frontend/src/lib/types.ts` 与 `backend/app/schemas.py` 需要手动保持字段一致。
- `/signals` 的人物筛选链接依赖 `PersonTabs` 生成 `/signals?...`。
- `idea_review.py` 当前依赖 `ViewpointCard` 的 approved 数据质量；如果审核不足，Ollama Thought Agent 也只能基于薄证据返回证据不足或弱判断。

## 哪些地方容易扩展？

- `backend/app/services/idea_review.py` 已分成证据召回和 Thought Agent 判断两段，后续可以把召回替换为 RAG / embedding，把生成模型替换为 OpenAI，但必须继续保留 `generation_meta`、fallback 标记和证据不足状态。
- `/ideas` 当前不持久化，未来可以新增 Save action，把通过人工确认的判断写入 AI-ROS 知识库。
- `/signals` 已从首页拆出，后续首页可以继续作为产品工作台，而不影响信息流筛选。
<!-- ai-development:end docs/architecture.md -->
