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
