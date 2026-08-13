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

## 5. 账号邮箱验证与密码重置数据流

### 注册验证流

```text
用户提交注册表单
-> POST /auth/register
-> register_pending_user()
-> 创建 users.email_verified=false / account_status=pending_verification
-> 创建 email_auth_tokens(purpose=email_verification, token_hash, expires_at)
-> EmailService 发送验证邮件，开发模式返回 dev_verification_url
-> 用户点击 /auth/verify-email?token=...
-> POST /auth/verify-email
-> verify_email_token()
-> 标记 token.used_at
-> users.email_verified=true / account_status=active
-> 返回登录 token
```

### 忘记密码流

```text
用户提交注册邮箱
-> POST /auth/password-reset/request
-> request_password_reset()
-> 如果邮箱已注册且已验证，创建 password_reset token
-> EmailService 发送重置邮件，开发模式返回 dev_reset_url
-> 前端始终展示统一提示，避免泄露邮箱是否存在
-> 用户打开 /auth/reset-password?token=...
-> POST /auth/password-reset/confirm
-> reset_password_with_token()
-> 更新 password_hash
-> 标记 token.used_at
```

边界：

- 数据库只保存 token hash，不保存明文 token。
- 未验证账号不能通过 `/auth/login`。
- 开发模式链接只用于本地测试；生产环境必须配置真实邮件服务。

---

## 6. 个人候选信号收件箱数据流

个人候选信号收件箱路径：

```text
/review
```

相关文件：

- `frontend/src/app/review/page.tsx`
- `frontend/src/components/ReviewQueueClient.tsx`
- `frontend/src/components/PersonalKnowledgeActions.tsx`
- `frontend/src/components/ResonanceReviewPanel.tsx`
- `frontend/src/components/DataSourceStatus.tsx`
- `frontend/src/components/ViewpointCard.tsx`
- `frontend/src/lib/api.ts`
- `backend/app/api/routes.py`
- `backend/app/services/saved_cards.py`

### 候选队列读取

```text
登录用户点击候选信号收件箱
-> frontend/src/app/review/page.tsx
-> ReviewQueueClient 读取 localStorage token
-> getReviewQueueWithMeta(token)
-> frontend/src/lib/api.ts
-> GET /review-queue?token=...
-> backend/app/api/routes.py
-> _require_current_user
-> list_user_candidate_cards(db, user)
-> 查询 review_status=pending 且当前用户尚未保存的 ViewpointCard
-> 返回 ViewpointCardResponse[]
-> attachPeople()
-> DataSourceStatus 写入 backend/source meta 到前端 UI Store
-> ViewpointCard
-> ResonanceReviewPanel
-> PersonalKnowledgeActions
-> UI 展示可保存到个人知识库的候选卡片
```

### 个人保存写入流

后端个人保存 API：

```text
POST /user/saved-cards
```

```text
用户选择个人归类并填写共鸣原因
-> PersonalKnowledgeActions
-> saveViewpointCard(token, payload)
-> POST /user/saved-cards?token=...
-> 后端 _require_current_user
-> save_viewpoint_card_for_user()
-> 写入 user_saved_cards
-> 前端从个人候选列表移除已保存卡片
```

### AI 重新分析流

```text
用户点击 AI 重新分析
-> PersonalKnowledgeActions 打开提示词弹窗
-> 用户可直接确认，也可输入希望重点分析的角度
-> regenerateViewpointCard(card.id, analysisPrompt, token)
-> POST /viewpoints/{viewpoint_id}/regenerate?token=...
-> 后端记录 1 次共享 AI 分析额度（与 Idea 对比共用 monthly_ai_quota）
-> regenerate_viewpoint_card_ai_fields(..., analysis_prompt)
-> Thought Agent 在原文证据约束下按用户提示词重新分析
-> 返回更新后的 ViewpointCard
-> ReviewQueueClient 更新当前卡片展示，UserNav 刷新额度显示
```

边界：`analysis_prompt` 只代表用户希望关注的分析角度，不能替代来源事实；模型输出仍必须绑定 `raw_text`、`evidence_excerpt` 和来源链接。

失败流：

```text
未登录或保存失败
-> ReviewQueueClient / PersonalKnowledgeActions 展示错误或登录提示
-> 后端不写入 user_saved_cards
```

边界：

- `/review` 不是全站审核页，普通用户不能通过或拒绝全站信号。
- `/review` 也不是全量候选池；它只展示当前用户尚未保存到个人知识库的候选信号。
- 全站审核状态的写入路径在 `/admin/review`，详见第 16.4 节。

---

## 7. Daily Report 页面数据流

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

## 8. 手动录入数据流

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

## 9. RSS 抓取数据流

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
-> fetch_rss_feed() 使用每次独立匿名 HTTP opener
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
- 每次抓取请求都创建新的匿名 HTTP opener 和 cookie jar，不复用 cookie、cache 或登录状态；这不是绕过权限，只是避免历史会话污染抓取结果。
- `quality_filter.py` 是排查信息质量的关键层。
- `source-account-manifest.csv` 用于补充人物相关来源，避免只覆盖少数官方 RSS。

---

## 10. Pending RawItem 处理数据流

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

## 11. 已有卡片刷新数据流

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

## 12. Markdown Daily Report 数据流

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

## 13. 核心数据模型流向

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
- 通过 `source_type` 区分 `manual`、`rss`、`research_validation` 等来源类别；研究验证来源进入卡片时仍可被 UI 标识出来，避免和普通人物观点混淆。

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
- 保存 `signal_kind`，用于区分人物观点、研究验证、社区讨论、媒体分析、政策背景和官方发布；Signals / Review 页面可用该字段筛选。
- 前端 API 层会把旧卡片缺失的 thought 字段规范化为空字符串、空对象或空数组，防止旧数据造成 UI 崩溃。

---

## 14. 前端 fallback 数据流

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

## 15. 当前缺失或薄弱的数据流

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

## 16. 管理员后台数据流需求

管理员后台第一版以只读观察流为主，同时允许安全账号协助和全站候选信号审核。账号协助只能触发系统邮件，不允许管理员直接设置用户密码。

### 16.1 总览数据流

```text
管理员访问 /admin
-> 前端读取本地登录 token
-> GET /admin/overview?token=...
-> 后端 _require_admin_user 校验角色
-> 聚合 users / usage_events / user_saved_cards / viewpoint_cards
-> 返回总用户数、7 日活跃、AI 调用次数、保存卡片数、待处理候选信号数
-> /admin 展示只读指标
```

### 16.2 用户列表数据流

```text
管理员选择用户列表
-> GET /admin/users?token=...
-> 后端按用户聚合 usage_events 和 user_saved_cards
-> 返回邮箱、昵称、套餐、注册时间、最近活跃、邮箱验证状态、AI 使用次数、保存卡片数、是否绑定个人 Key
-> 前端表格展示
```

用户列表不得返回：

- `password_hash`
- 完整 `custom_api_key`
- 其他用户的私人笔记全文，除非进入明确的用户详情只读视图并有权限说明

### 16.3 管理员账号协助数据流

```text
管理员在 /admin 用户列表点击账号协助
-> adminResendVerificationEmail() 或 adminSendPasswordResetEmail()
-> POST /admin/users/{user_id}/resend-verification-email?token=...
   或 POST /admin/users/{user_id}/password-reset-email?token=...
-> 后端 _require_admin_user 校验角色
-> 查询目标 user
-> 创建一次性 email_auth_tokens token_hash
-> EmailService 发送邮箱验证或密码重置邮件
-> 前端展示发送结果
```

边界：

- 生产模式不返回明文 token 或重置链接，只通过邮件发送。
- 开发模式可以返回 `dev_verification_url` 或 `dev_reset_url`，用于本地测试。
- 管理员不能直接设置用户密码，不能查看 `password_hash`，不能查看完整个人 API Key。

### 16.4 用户详情数据流

```text
管理员打开用户详情
-> GET /admin/users/{user_id}?token=...
-> 后端校验 admin
-> 查询目标 user
-> 聚合 quota / usage_events / user_saved_cards / review_actions
-> 返回只读详情
-> 前端展示用户活跃度、额度使用、知识库保存和候选信号处理摘要
```

第一版不允许从用户详情执行删除用户、封禁用户、修改套餐、清空知识库等写操作。

### 16.5 后台审核数据流

```text
管理员访问 /admin/review
-> 前端读取本地登录 token
-> GET /user/me?token=...
-> 前端确认 is_admin
-> GET /admin/review-queue?token=...&review_status=pending
-> 后端 _require_admin_user 校验角色
-> 查询 viewpoint_cards + raw_items + sources + people
-> 返回候选信号、证据摘录、来源链接、AI 判断和审核状态
-> 管理员打开来源核对
-> POST /viewpoints/{viewpoint_id}/review?token=...
-> 后端更新 review_status / human_reviewed / review_note
-> 写入 review_actions
-> 前端从当前审核列表移除已处理卡片
```

普通用户路径和后台审核路径必须分开：

- `/review`：个人候选信号收件箱，只展示当前用户尚未保存的候选信号，只允许保存到个人知识库。
- `/admin/review`：全站候选信号审核，只允许管理员访问。
- `/viewpoints/{viewpoint_id}/review`：全站状态写入接口，必须 admin-only。

---

## 17. 推荐阅读顺序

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

## 18. 一句话总结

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

---

## 19. Source Discovery 与 Topic Workspace 目标流

未来新增 Threads、GitHub、YouTube、Blog、Reddit、Paper、Podcast 等抓取源时，不再要求用户先提供完整白名单。系统应从主题出发，先发现候选来源，再进入观察和抓取。

通用来源发现流：

```text
用户配置主题方向
-> SeedTopic
-> DiscoveryQuery
-> CandidateItem
-> CandidateSource
-> SourceQualityScore
-> WatchSource
-> ScheduledIngestion
-> RawItem
-> 质量过滤
-> 主题化 AI 抽取
-> ViewpointCard / ThoughtCard
-> 候选信号收件箱
-> 用户保存到个人知识库
```

新增主题时，不应重建整套系统，而是新增 `TopicWorkspace` 配置：

```text
TopicWorkspace
-> seed_topics
-> source discovery rules
-> extraction prompt
-> judgment dimensions
-> card template
-> risk / Never Fake rules
```

当前 `AI Era Signals` 是第一个 workspace。未来健康、产品研究、投资研究、教育、行业趋势等主题应复用：

- 用户体系
- 来源发现
- 原始内容保存
- AI 抽取
- 候选信号收件箱
- 个人知识库
- 每日简报
- 后台管理与审核

边界：第一阶段只记录这个目标流，不立即重构为完整多 workspace 系统。后续新增来源时应优先采用 `source_discovery`、`seed_topics`、`candidate_sources`、`watch_sources` 等通用命名。










<!-- ai-development:start docs/data-flow.md -->
# 数据流

记录核心功能从用户操作到最终页面反馈的数据流。

待 AI 阅读项目后补充。
<!-- ai-development:end docs/data-flow.md -->
