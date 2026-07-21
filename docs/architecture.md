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
