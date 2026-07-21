# 数据流

本文档整理当前项目的主要数据流，重点回答：

- 数据从哪里来
- 经过哪些页面、函数、服务和 API
- 状态保存在哪里
- 最后如何回到 UI

当前项目是一个前后端分离的 AI 信号系统：

- 前端：Next.js App Router，主要通过 Server Component 拉取数据。
- 后端：FastAPI + SQLAlchemy + SQLite。
- AI 层：本地 Ollama 优先，也保留 OpenAI / mock fallback 能力。
- 状态层：后端 SQLite 保存真实业务状态，前端轻量 Store 只保存跨页面 UI 状态。

---

## 1. 总体数据流

```text
用户点击 / 访问页面
-> Next.js 页面
-> 前端 service: frontend/src/lib/api.ts
-> FastAPI API: backend/app/api/routes.py
-> 后端 service: backend/app/services/*
-> 数据库模型: backend/app/models.py
-> API response
-> 前端 types / fallback / attachPeople
-> Components
-> UI 展示
```

对应到用户给出的格式：

```text
用户点击
-> 页面
-> Hook
-> Service
-> API
-> Store
-> UI
```

当前项目实际情况是：

```text
用户点击
-> 页面: frontend/src/app/*
-> Hook: 基本没有自定义 Hook，仅 PrimaryNav 使用 usePathname 判断导航高亮
-> Service: frontend/src/lib/api.ts
-> API: backend/app/api/routes.py
-> Store: 前端 Store 保存 backend/source UI meta，后端 SQLite 是业务真实来源
-> UI: frontend/src/components/*
```

---

## 2. 应用启动数据流

### 入口

```text
用户运行 ./start.sh 或 ./start-ollama.sh
-> 启动 backend FastAPI
-> 启动 frontend Next.js
-> 浏览器访问 127.0.0.1:3000
```

### 后端启动

```text
backend/app/main.py
-> lifespan()
-> create_db()
-> ensure_sqlite_schema()
-> seed_database(db)
-> app.include_router(router)
```

说明：

- `create_db()` 创建数据库表。
- `ensure_sqlite_schema()` 给 SQLite 补齐后续新增字段。
- `seed_database(db)` 写入基础人物、来源等种子数据。
- API 路由统一挂载在 `backend/app/api/routes.py`。

### 前端启动

```text
frontend/src/app/layout.tsx
-> 渲染全局 Shell
-> 渲染 PrimaryNav
-> 根据路由进入对应页面
```

---

## 3. Signals 首页数据流

首页路径：

```text
/
```

相关文件：

- `frontend/src/app/page.tsx`
- `frontend/src/lib/api.ts`
- `frontend/src/components/PersonTabs.tsx`
- `frontend/src/components/ViewpointCard.tsx`
- `backend/app/api/routes.py`
- `backend/app/models.py`

### 用户筛选 / 点击人物 Tab

```text
用户访问首页或点击 PersonTabs
-> URL query 变化: person_id, q, quote_type
-> frontend/src/app/page.tsx 读取 searchParams
-> parseFilters(searchParams)
-> getPeople()
-> getViewpoints(filters)
-> frontend/src/lib/api.ts
-> GET /people
-> GET /viewpoints
-> backend/app/api/routes.py
-> 查询 Person / ViewpointCard
-> 返回 JSON
-> attachPeople()
-> PersonTabs + ViewpointCard
-> UI 展示信号卡片
```

### 当前状态来源

```text
URL query params
-> 当前筛选状态

SQLite database
-> 人物、原始材料、信号卡片的真实状态

fallback-data.ts
-> API 不可用时的兜底展示
```

### 注意点

- 首页通过 `DataSourceStatus` 把 backend/source meta 写入前端 UI Store。
- `searchParams` 是筛选状态的来源。
- `getViewpoints()` 默认只取 approved 信号。
- 如果后端不可达，前端会走 fallback 数据，这会让页面看起来仍然可展示，但数据不一定是真实后端结果。

---

## 4. People 页面数据流

People 页面路径：

```text
/people
```

相关文件：

- `frontend/src/app/people/page.tsx`
- `frontend/src/components/PersonTable.tsx`
- `frontend/src/lib/api.ts`
- `backend/app/api/routes.py`
- `backend/app/models.py`

### 用户点击 People 导航

```text
用户点击 People
-> frontend/src/components/PrimaryNav.tsx
-> usePathname() 判断当前导航高亮
-> 路由进入 /people
-> frontend/src/app/people/page.tsx
-> getPeopleWithMeta()
-> frontend/src/lib/api.ts
-> GET /people
-> backend/app/api/routes.py
-> select(Person).order_by(Person.id)
-> PersonResponse[]
-> DataSourceStatus 写入 backend/source meta 到前端 UI Store
-> PersonTable
-> UI 展示人物、组织、角色、验证来源
```

### 状态说明

- `usePathname()` 只负责导航高亮，不负责业务数据。
- 人物数据来自后端 `Person` 表。
- People 页面会显示真实后端数据还是 fallback 数据。
- 人物表里的 `role_url` / `verified_at` 是后续判断人物来源可靠性的基础。

---

## 5. Review 页面数据流

Review 页面路径：

```text
/review
```

相关文件：

- `frontend/src/app/review/page.tsx`
- `frontend/src/components/ReviewActions.tsx`
- `frontend/src/components/DataSourceStatus.tsx`
- `frontend/src/components/ViewpointCard.tsx`
- `frontend/src/lib/api.ts`
- `backend/app/api/routes.py`
- `backend/app/services/review.py`

### 当前 Review 队列读取

```text
用户点击 Review
-> frontend/src/app/review/page.tsx
-> getReviewQueueWithMeta()
-> frontend/src/lib/api.ts
-> GET /review-queue
-> backend/app/api/routes.py
-> list_pending_review_cards(db)
-> 查询 review_status=pending 的 ViewpointCard
-> 返回 ViewpointCardResponse[]
-> attachPeople()
-> DataSourceStatus 写入 backend/source meta 到前端 UI Store
-> ViewpointCard
-> ReviewActions
-> UI 展示待审核卡片
```

### Review 审核写入流

后端审核 API：

```text
POST /viewpoints/{viewpoint_id}/review
```

当前前端已经通过 Server Action 接入：

```text
用户点击 Approve / Reject
-> ReviewActions 设置按钮 loading
-> Store.reviewSubmittingIds 加入 card id
-> reviewAction(previousState, formData)
-> reviewViewpointCard(viewpointId, reviewStatus)
-> POST /viewpoints/{viewpoint_id}/review
-> review_viewpoint_card()
-> 更新 ViewpointCard.review_status
-> human_reviewed = true
-> revalidatePath("/review")
-> revalidatePath("/")
-> revalidatePath("/reports/daily")
-> approved 卡片进入 Signals / Daily
-> rejected 卡片不再进入主展示
```

失败流：

```text
POST 失败
-> reviewAction 返回 error state
-> ReviewActions 显示 role="alert" 错误提示
-> Store.reviewError 记录错误文本
-> Store.reviewSubmittingIds 移除 card id
```

边界：

- loading/error 是前端 UI 状态。
- 后端仍然是审核状态的唯一真实来源。

---

## 6. Daily Report 页面数据流

Daily 页面路径：

```text
/reports/daily
```

相关文件：

- `frontend/src/app/reports/daily/page.tsx`
- `frontend/src/lib/api.ts`
- `frontend/src/components/ViewpointCard.tsx`
- `backend/app/api/routes.py`

### 用户点击 Daily

```text
用户点击 Daily
-> frontend/src/app/reports/daily/page.tsx
-> getDailyReport()
-> getTodayDateRange()
-> getViewpoints({ created_from, created_to })
-> GET /viewpoints
-> 后端按时间范围查询 approved ViewpointCard
-> buildDailyReportHeadline(cards)
-> 生成 DailyReport 对象
-> Daily 页面渲染 headline / generated_at / top cards
```

### 重要说明

- Daily 页面不是后端独立报告接口，而是前端基于 `/viewpoints` 结果组装。
- 日期范围由 `frontend/src/lib/api.ts` 的 `getTodayDateRange()` 生成。
- 如果没有当天 approved cards，页面可能展示空状态或 fallback。

---

## 7. 手动录入数据流

相关入口：

- API：`POST /raw-items/manual`
- CLI：`scripts/manual_ingest.py`

相关文件：

- `backend/app/api/routes.py`
- `backend/app/schemas.py`
- `backend/app/services/ingestion.py`
- `backend/app/services/extraction.py`
- `backend/app/services/insight_agent.py`
- `backend/app/services/thought_card_service.py`
- `backend/app/services/thought_agent.py`
- `backend/app/models.py`

### API 手动录入

```text
外部调用 POST /raw-items/manual
-> ManualRawItemCreate
-> ingest_manual_raw_item()
-> 创建 RawItem(status=processing)
-> create_extraction_service()
-> MockExtractionService.extract()
-> get_score_agent()
-> LocalScoreAgent / OllamaScoreAgent
-> career_relevance_score / growth_relevance_score / confidence_score
-> apply_extraction_result()
-> get_insight_agent().analyze()
-> thought_card_service.build_thought_card_fields()
-> 创建 ViewpointCard
-> 更新 RawItem.status
-> ManualRawItemResponse
```

### AI Agent 接入点

```text
apply_extraction_result()
-> score fields 已由 extraction 阶段的 Score Agent 生成
-> get_insight_agent()
-> LocalInsightAgent / OllamaInsightAgent / OpenAIInsightAgent
-> analyze()
-> career_impact_zh
-> growth_impact_zh
-> thought_card_service.build_thought_card_fields()
-> LocalThoughtAgent / OllamaThoughtAgent
-> resonance reason / five dimension judgment / next actions / knowledge deposit value
```

说明：

- 当前职业影响、成长影响由 insight agent 生成或由本地规则兜底。
- 当前 career / growth / confidence 三个评分由 `ScoreAgent` 生成。生产配置使用 `OllamaScoreAgent`；本地测试可以使用 `LocalScoreAgent`；Ollama 不可用或返回无效 JSON 时，评分会降为低置信度，让卡片进入 Review。
- AI-ROS v2 字段由 `thought_card_service.py` 组装，并交给独立 `thought_agent.py` 生成：共鸣原因、五维判断、下一步行动、知识沉淀价值。
- product / technical / startup / pattern / decision 字段仍保留为兼容字段，前端应优先展示 v2 结构。
- `thought_agent.py` 只消费已经进入 `RawItem` 的来源内容，不直接抓取 GitHub、RSS、Reddit、论文或视频平台。
- 当来源证据太薄、Ollama 不可用或模型返回无效 JSON 时，AI-ROS 字段保持为空，并把 `knowledge_export_status` 标记为 `needs_review`，前端不会把占位文案当真实洞察展示。
- 如果 Ollama 不可用，`OllamaInsightAgent` 会返回明确的不可用说明，并标记 `needs_review=True`。
- 这比固定假值更容易排查，因为 UI 能看到是模型不可用还是内容质量不足。

---

## 8. RSS 抓取数据流

相关入口：

- `scripts/rss_ingest.py`

相关文件：

- `docs/source-account-manifest.csv`
- `scripts/rss_ingest.py`
- `backend/app/services/quality_filter.py`
- `backend/app/services/ingestion.py`
- `backend/app/models.py`

### RSS / 来源清单抓取

```text
开发者运行 scripts/rss_ingest.py
-> collect_feed_urls()
-> 读取 CURATED_FEED_URLS
-> 读取 docs/source-account-manifest.csv
-> load_feed_items()
-> parse_feed_items()
-> matches_person()
-> assess_item_quality()
-> useful / needs_review / rejected
-> ingest_manual_raw_item()
-> RawItem
-> Extraction
-> Insight Agent
-> Thought Agent
-> ViewpointCard
```

### 质量过滤位置

```text
抓回来的原始内容
-> assess_item_quality()
-> 判断可靠性、有效性、有用性
-> 不合格内容不进入正式展示
```

说明：

- RSS 只是来源入口，不等于可靠内容。
- `quality_filter.py` 是排查信息质量的关键层。
- `source-account-manifest.csv` 用于补充人物相关来源，避免只覆盖少数官方 RSS。

---

## 9. Pending RawItem 处理数据流

相关入口：

- `scripts/process_pending_items.py`

相关文件：

- `scripts/process_pending_items.py`
- `backend/app/services/ingestion.py`
- `backend/app/services/extraction.py`
- `backend/app/services/insight_agent.py`
- `backend/app/models.py`

### 队列处理

```text
开发者运行 scripts/process_pending_items.py
-> create_db()
-> 可选 seed_database()
-> process_pending_raw_items()
-> 查询 RawItem(status=new 或 failed)
-> RawItem.status=processing
-> create_extraction_service()
-> MockExtractionService.extract()
-> Score Agent 生成三个评分
-> apply_extraction_result()
-> Insight Agent 分析
-> Thought Agent 生成 AI-ROS v2 fields 或保持空字段
-> 创建或更新 ViewpointCard
-> RawItem.status=processed / needs_review / not_relevant / failed
-> db.commit()
```

### 异常处理

```text
处理单条 RawItem 报错
-> RawItem.status=failed
-> 写入 error_message
-> 继续处理下一条
```

说明：

- 这里是批处理入口，适合定时任务或手动刷新。
- 每条原始内容有独立状态，便于定位失败原因。

---

## 10. 已有卡片刷新数据流

相关入口：

- `scripts/process_pending_items.py --refresh-existing-cards`
- `scripts/process_pending_items.py --refresh-thought-fields`
- `scripts/process_pending_items.py --backfill-missing-thought-fields`
- `scripts/process_pending_items.py --screen-existing-raw-items`

### 刷新完整 insight

```text
运行 --refresh-existing-cards
-> refresh_existing_card_insights()
-> 读取已有 ViewpointCard
-> 重新执行 extraction / insight agent
-> thought_card_service.build_thought_card_fields()
-> 更新分数、职业影响、成长影响
-> AI-ROS v2 字段由 Thought Agent 生成；未生成时保持为空并标记 needs_review
-> db.commit()
```

### 只刷新 AI-ROS thought fields

```text
运行 --refresh-thought-fields
-> refresh_existing_thought_card_fields()
-> 读取已有 ViewpointCard
-> thought_card_service.build_thought_card_fields()
-> Thought Agent 只刷新共鸣原因、五维判断、下一步行动、知识沉淀价值和兼容字段
-> 保留 career_impact_zh / growth_impact_zh
-> db.commit()
```

### 只回填缺失的 AI-ROS thought fields

```text
运行 --backfill-missing-thought-fields
-> refresh_existing_thought_card_fields(missing_only=True)
-> 优先选择旧版默认状态或缺少 v2 thought 字段的 ViewpointCard
-> Thought Agent 生成有效字段时才写回
-> 如果 Agent 不可用或没有生成内容，保留旧字段，等待下次重跑
-> db.commit()
```

### 重新筛选已有 RawItem

```text
运行 --screen-existing-raw-items
-> screen_existing_raw_items()
-> assess_item_quality()
-> 更新 RawItem.status / ViewpointCard.review_status
-> db.commit()
```

---

## 11. Markdown Daily Report 数据流

相关入口：

- `scripts/generate_daily_report.py`

相关文件：

- `scripts/generate_daily_report.py`
- `backend/app/services/reports.py`
- `backend/app/models.py`

### 生成 Markdown 报告

```text
开发者运行 scripts/generate_daily_report.py
-> build_daily_markdown_report()
-> 查询 approved ViewpointCard
-> 按日期和人物组织内容
-> 生成 Markdown 文本
-> 写入本地报告文件
```

说明：

- 这是离线报告流。
- 和前端 `/reports/daily` 页面不是同一个入口。
- 两者都依赖 approved ViewpointCard。

---

## 12. 核心数据模型流向

### Person

```text
seed_database()
-> Person 表
-> GET /people
-> People 页面 / PersonTabs / attachPeople
```

用途：

- 定义追踪人物。
- 提供组织、角色、来源链接。
- 用于 RSS 内容和人物的匹配。

### Source

```text
seed_database()
-> Source 表
-> RawItem.source_id
-> 追踪来源类型和可靠性
```

用途：

- 表示信息来源。
- 支持后续扩展到 X、Reddit、YouTube、LinkedIn 等来源。

### RawItem

```text
RSS / manual input
-> RawItem
-> quality_filter
-> extraction
-> insight agent
-> ViewpointCard
```

用途：

- 保存原始抓取内容。
- 保存处理状态。
- 保存失败原因。

### ViewpointCard

```text
RawItem
-> Extraction result
-> Insight Agent result
-> ViewpointCard
-> GET /viewpoints / GET /review-queue
-> frontend/src/lib/api.ts normalizeViewpointCards()
-> Signals / Review / Daily UI
```

用途：

- 是前端主要展示对象。
- 保存英文信号、证据、中文解读、分数、审核状态、AI-ROS 思考层字段。
- 前端 API 层会把旧卡片缺失的 thought 字段规范化为空字符串、空对象或空数组，防止旧数据造成 UI 崩溃。

---

## 13. 前端 fallback 数据流

相关文件：

- `frontend/src/lib/api.ts`
- `frontend/src/lib/fallback-data.ts`

### API 不可达时

```text
前端请求 API
-> fetchJson()
-> 请求失败
-> 返回 fallbackPeople / fallbackViewpoints / fallbackDailyReport
-> UI 继续渲染
```

风险：

- 用户可能误以为 fallback 是真实抓取数据。
- 调试数据质量时，必须先确认后端是否可达。
- Daily 页出现 backend unreachable 文案时，通常说明页面没有拿到真实后端数据。

建议：

- UI 应明确区分真实数据和 fallback 数据。
- 关键页面可以展示 backend status / source mode。

---

## 14. 当前缺失或薄弱的数据流

### 1. Review 写入错误提示还比较薄

```text
Review UI
-> Approve / Reject
-> POST /viewpoints/{id}/review
-> 更新数据库
```

当前写入闭环已经接通，但如果后端不可达或接口返回错误，前端还没有友好的错误状态展示。

### 2. 前端 Store 只保存 UI 状态

当前状态来源分层：

- URL query
  - 首页筛选状态。
- Server Component 数据请求
  - 页面首屏数据。
- 后端 SQLite
  - 真实业务状态。
- fallback-data
  - 后端不可达时的兜底数据。
- `frontend/src/lib/store.tsx`
  - backend/source meta、review 提交中标记、错误提示、全局通知。

Store 不保存 `Person[]`、`ViewpointCard[]`、`DailyReport`，避免前端和后端出现两个真实数据源。

### 3. Hook 层很薄

当前没有业务自定义 Hook。

这意味着数据流比较直接，但页面逻辑和数据请求都依赖 `frontend/src/lib/api.ts`。

### 4. 来源抓取和质量判断需要持续增强

当前抓取流程已经有：

```text
source manifest
-> RSS / feed parsing
-> person matching
-> quality filter
-> ingestion
```

但 X、Reddit、YouTube、Facebook、LinkedIn 等平台的数据接入需要凭证、限流处理和更明确的可靠性分层。

### 5. AI Agent 失败时使用可复核回退

当前 Score / Insight / Thought 三层都优先调用 `BACKEND_OLLAMA_MODEL`。如果 Ollama 或云模型不可达：

```text
Ollama Score Agent 失败
-> LocalScoreAgent 生成本地分数
-> 保持 confidence 不被错误写成 0.1
-> Thought Agent 仍可继续判断

Ollama Insight Agent 失败
-> LocalInsightAgent 生成职业/成长草稿
-> review_status 仍进入人工复核

Ollama Thought Agent 失败
-> LocalThoughtAgent 生成 AI-ROS 待复核草稿
-> 共鸣原因 / 五维判断 / 下一步行动可展示
-> knowledge_export_status 保持 needs_review
```

这个设计避免模型调用失败时把 UI 变成空白，也避免把本地规则草稿冒充为已确认的大模型结论。

### 6. 生成来源元数据

每张 `ViewpointCard` 现在会保存 `generation_meta`，用于说明关键 AI 字段的生成来源：

```text
ScoreAgent
-> career_relevance_score / growth_relevance_score / confidence_score
-> generation_meta.score

InsightAgent
-> career_implication_zh / growth_implication_zh
-> generation_meta.insight

ThoughtAgent
-> resonance_reason_zh / five_dimension_judgment / next_actions / knowledge_deposit_value
-> generation_meta.thought
```

每一段 meta 至少包含：

```text
provider
model
fallback_used
reason
```

当 Ollama / OpenAI 失败并降级到本地规则时，会记录：

```text
provider = local
fallback_used = true
requested_provider = ollama 或 openai
requested_model = 原计划使用的模型
```

前端 `ViewpointCard` 会展示“生成来源”，让用户能区分模型生成、本地规则生成和 fallback 结果。

---

## 15. 推荐阅读顺序

如果要理解整个数据流，建议按下面顺序读代码：

```text
1. backend/app/models.py
2. backend/app/api/routes.py
3. backend/app/services/ingestion.py
4. backend/app/services/insight_agent.py
5. backend/app/services/quality_filter.py
6. frontend/src/lib/api.ts
7. frontend/src/app/page.tsx
8. frontend/src/components/ViewpointCard.tsx
9. scripts/rss_ingest.py
10. scripts/process_pending_items.py
```

---

## 16. 一句话总结

当前项目的主数据流是：

```text
来源内容
-> RawItem
-> 质量过滤
-> 抽取
-> 本地 AI Agent 分析
-> ViewpointCard
-> 审核状态
-> Signals / People / Review / Daily 页面展示
```

前端现在更像是数据库内容的阅读和筛选界面；真正的数据生产、筛选、AI 解读和审核状态管理，主要发生在后端 service 和 SQLite 数据库里。



<!-- ai-development:start docs/data-flow.md -->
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
<!-- ai-development:end docs/data-flow.md -->
