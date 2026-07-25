start

# Comprehensive Guide: Building an AI Career Opinion Tracking System

This document synthesizes best practices for building an AI-powered opinion tracking system, merging robust AI pipeline architectures with a focused, vertical application for tracking career and growth signals.

## 0. Strategic Context: AI-ROS Module Positioning

This product is not an isolated news or opinion tracker. It is the first concrete module inside a longer-term personal AI research operating system:

> AI Research Operating System (AI-ROS)

Within AI-ROS, this project should be positioned as:

> AI Thinkers Signal Engine

Its job is to continuously transform public information from important AI figures into structured, verifiable, reusable knowledge assets.

The product should support the long-term AI-ROS pipeline:

```text
GitHub / Paper / Blog / Video / Podcast / Product / Interview / Social Source
->
Research Input
->
Verified Source Item
->
AI Thinker Signal
->
Career / Product / Startup / Technical / Learning Insight
->
Pattern Library
->
Decision Library
->
Personal AI Product Engineering Knowledge Base
```

This means the MVP should still start with career and growth signals, but the product direction must leave room for broader research outputs: product insight, technical judgment, agent design patterns, workflow patterns, and reusable decision rules.

## 1. Product Definition & Core Value

Rather than building a generic news aggregator, the goal is to create a vertical AI opinion tracker and career signal analysis product.

### First-Stage Product Direction: Resonance Cards

The first-stage product is primarily for personal use. It should help me turn reliable AI-era signals into a small number of high-value cards that create resonance and support judgment across career, learning, product, technical, and startup decisions.

The product should not optimize for the largest possible feed. It should optimize for a daily set of 3 to 5 cards that I actually want to read, think about, save, and revisit.

A strong first-stage card must answer:

* Where did this signal come from, and is the evidence reliable?


* What did the AI thinker, organization, or source actually say or imply?


* Why does this signal matter to my current career, learning, product, technical, or startup judgment?


* What judgment does it change or sharpen?


* What concrete action, experiment, learning task, or follow-up should it trigger?


* Is it worth saving as a reusable principle, product hypothesis, technical observation, career judgment, learning task, or startup insight?


* **Core Objective:** Track global AI key figures' public opinions on AI development, careers, work, learning, productivity, and personal growth.


* **Value Proposition:** Convert public opinions into structured resonance cards, career signals, learning signals, work signals, product signals, technical signals, startup signals, and risk warnings to help the primary user make better personal growth and AI-ROS decisions.


* **Target Audience:** The first-stage user is myself. Later users may include professionals, students, and developers looking to understand how AI impacts their specific careers, learning paths, product judgment, technical judgment, and startup judgment.


* **AI-ROS Value:** Convert trusted external knowledge into reusable personal R&D assets that improve AI product thinking, AI coding ability, architecture judgment, agent design, career decisions, and startup thinking.


* **Module Boundary:** This project is responsible for the AI thinkers and public-signal layer. It should not attempt to become the entire AI-ROS system in the MVP, but every extracted card should be designed so it can later flow into the larger knowledge base.



## 2. Target Figures & Data Sources

Start small with a highly curated list of influential figures and reliable data sources.

### The MVP Tracking List (Top 20)

Focus the initial build on these specific leaders:

* **Tier 1:** Sam Altman, Dario Amodei, Jensen Huang, Demis Hassabis, Satya Nadella, Sundar Pichai, Mustafa Suleyman, Mark Zuckerberg, Elon Musk.


* **Other Key Figures:** Andrew Ng, Andrej Karpathy, Ethan Mollick, Geoffrey Hinton, Yann LeCun, Fei-Fei Li, Aravind Srinivas, Ilya Sutskever, Reid Hoffman, Erik Brynjolfsson, David Autor.


* **Crucial Detail:** AI industry roles change frequently, so the system must record the `role_source_url` and `last_verified_at` for each person to ensure profile accuracy.



### Recommended Data Sources

Avoid complex web scrapers or high-risk APIs in the first version.

* RSS Feeds, Company Blogs, and Personal Blogs.


* Google Alerts and YouTube Search Results.


* Manual URL submissions.

* Research validation feeds such as selected journal RSS feeds from Wiley Online Library. These should be used to validate and enrich long-term AI-ROS knowledge, not as high-frequency people-opinion feeds. Do not crawl Wiley article pages, full text, or PDFs unless a proper TDM/API authorization is configured.



---

## 3. Technology Stack & Architecture

Use technologies that balance ease of development for beginners with production readiness.

* **Backend:** Python + FastAPI is recommended as it is highly suited for AI and data processing tasks.


* **Frontend:** Next.js for building the web interface.


* **Database:** Use a relational database structure. SQLite is recommended for local prototyping, and PostgreSQL for the deployed version.


* **AI Orchestration:** OpenAI API (or other LLMs) for extracting and scoring viewpoints.



---

## 4. Core Data Unit: The Viewpoint Card

The system should process raw text into structured "Viewpoint Cards". This ensures every extracted opinion is verifiable and neatly categorized.

In the first-stage product experience, a high-quality Viewpoint Card should evolve into a "Resonance Card": a verified, AI-interpreted, human-reviewable card that explains why a signal matters to me personally and how it can be used.

### Resonance Card Layers

A Resonance Card should separate facts, interpretation, resonance, judgment, and action:

* **Source facts:** person, organization, source URL, source title, publish date, evidence excerpt, and source type.


* **Viewpoint summary:** the English signal, Chinese interpretation, and quote type (`direct_quote`, `paraphrase`, `media_summary`, or `uncertain`).


* **Resonance reason:** why this signal is worth my attention now.


* **Five-dimension judgment:** career, learning, product, technical, and startup implications. These should only be generated when the source evidence supports them.


* **Action and knowledge value:** the next action, experiment, learning task, follow-up, or reusable principle that the card can support.

### Key Fields for AI Extraction

* **Relevance Filtering:** The AI must first pass the data through a double-filter checking if it is relevant to AI *and* relevant to career/growth.


* **Quote Type:** To prevent misattribution, the AI must classify the quote as a `direct_quote`, `paraphrase`, `media_summary`, or `uncertain`.


* **AI Scoring:** The LLM generates a `career_relevance_score`, `growth_relevance_score`, and a `confidence_score`. These must be clearly labeled in the UI as AI estimates, not objective facts.


* **Localization/Insight:** Generate a summary (`summary_zh` if targeting Chinese users) that explicitly breaks down the core viewpoint, career implications, and growth implications.


* **Evidence:** Always retain an `evidence_excerpt` and the original source link for verification.


### AI-ROS Extension Fields

To support the broader personal R&D operating system, viewpoint cards should evolve into richer "AI Thought Cards" over time. These fields can be added incrementally after the MVP stabilizes:

* **product_implication_zh:** What this signal teaches about product strategy, user needs, product positioning, or product design.


* **technical_implication_zh:** What this signal teaches about architecture, AI engineering, agent design, RAG, MCP, workflow, or tool usage.


* **startup_implication_zh:** What this signal teaches about market opportunity, moat, pricing, distribution, or founder judgment.


* **pattern_tags:** Reusable patterns extracted from the item, such as `agent_pattern`, `workflow_pattern`, `prompt_pattern`, `architecture_pattern`, `memory_pattern`, `tool_calling_pattern`, or `product_pattern`.


* **decision_notes:** When to use, avoid, replace, or further investigate the idea described by the signal.


* **reusable_principle:** A short principle that can be reused in future product, coding, learning, or startup decisions.


* **knowledge_export_status:** Whether the card has been exported into a long-term knowledge base such as Markdown, Obsidian, Notion, or another AI-ROS store.



---

## 5. Development Roadmap: The 4-Week Plan

Adopt an agile, step-by-step approach to building the Minimum Viable Product (MVP).

### Week 1: Data Foundation



* Set up the SQLite database with `people`, `sources`, and `raw_items` tables.


* Manually add the 20 target figures and their tracking keywords.


* Write scripts to ingest data from RSS feeds or manual URLs.



### Week 2: AI Opinion Extraction



* Develop prompts for relevance filtering and viewpoint extraction.


* Extract quote types, evidence excerpts, and confidence scores.


* Test and refine prompts using 20 to 50 real source items.



### Week 3: Web Interface



* Build the FastAPI backend and basic web pages.


* Create the main viewpoint feed, person profile pages, and a daily report page.


* Implement a human review interface for low-confidence AI extractions.



### Week 4: Automation & Optimization



* Set up scheduled data ingestion and AI processing tasks.


* Generate daily Markdown reports automatically.


* Add search functionality, tag filtering, and deploy the application.


### Post-MVP: AI-ROS Alignment

After the core MVP is reliable, extend the product from a career signal tracker into an AI-ROS research module.

* Add an "AI Thought Card" layer on top of the current Viewpoint Card model.


* Generate product, technical, startup, and decision implications from verified source evidence.


* Extract reusable patterns from each signal and group them into a Pattern Library.


* Build a Decision Library that answers when an idea, tool, workflow, architecture, or product pattern should be used, avoided, replaced, or revisited.


* Export high-value cards into permanent notes for long-term personal knowledge management.


* Support cross-research links between AI thinkers, GitHub projects, papers, products, workflows, agents, prompts, and architecture patterns.


* Add timeline views that show how a topic, tool, or AI thinker position changes over time.


* Keep the first version focused: these post-MVP requirements should be built only after source reliability, person matching, evidence display, review workflow, and local agent generation are dependable.



---

## 6. Quality Control & Human-in-the-Loop

Trust is the core of this product. The system must include strict quality safeguards.

* Always display the original source link and evidence excerpt.


* Never disguise an AI paraphrase or media summary as a direct quote.


* Include a `human_reviewed` mechanism where low-confidence items are sent to a manual review queue before being published.


## 7. AI-ROS Knowledge Quality Requirements

For the product to serve the broader AI-ROS direction, each generated insight must remain source-grounded and reusable.

* Do not generate product, startup, technical, or decision implications when the source evidence is too thin.


* If the AI agent fails, times out, or returns invalid output, the system must show an explicit "not generated" state instead of publishing plausible-looking fallback text.


* Every AI-generated insight should be traceable to `title`, `raw_text`, `evidence_excerpt`, `person`, `organization`, and `source_url`.


* Cards should separate factual evidence from interpretation. Evidence belongs near the original source; interpretation belongs in clearly labeled AI-generated fields.


* Human review should be required before exporting a card into the long-term knowledge base.


* A card is useful for AI-ROS only if it answers at least one of these questions:

  * What did this AI thinker actually say or imply?
  * What does it change about career, learning, product, engineering, or startup judgment?
  * What reusable pattern or principle can be extracted?
  * When should this idea be used, avoided, or revisited?
  * How does this item connect to other thinkers, projects, papers, products, or workflows?







<!-- ai-development:start PROJECT.md -->
# PROJECT

用于记录产品规划、需求说明、系统边界和需求变化。

本文件是 IPSI-G 的产品承载文档：先把想法变成产品，把产品变成系统，通过闸门后，才允许 AI 写代码。

## Idea

### 一句话想法

待补充。

### 价值判断

待补充。

## Product

### 产品定位

待补充。

### 目标用户

待补充。

### 用户动作

待补充。

### 不做什么

待补充。

### MVP 边界

待补充。

### Never Fake 清单

- 待补充。

## System

### 核心对象

待补充。

### 数据来源

待补充。

### AI / 规则 / 人工边界

| 角色 | 负责什么 | 不负责什么 |
| --- | --- | --- |
| AI | 待补充 | 待补充 |
| 规则 | 待补充 | 待补充 |
| 人工 | 待补充 | 待补充 |

### 状态流转

待补充。

### 失败处理

待补充。

### 数据流

待补充。

## Data

### 是否涉及数据设计

待补充。

### 数据来源

待补充。

### 数据所有权

待补充。

### 核心字段和语义

| 字段 | 类型 | 含义 | 是否必填 | 约束 |
| --- | --- | --- | --- | --- |
| 待补充 | 待补充 | 待补充 | 待补充 | 待补充 |

### 状态流转规则

待补充。

### 数据质量规则

| 维度 | 规则 | 验证方式 |
| --- | --- | --- |
| 准确性 | 待补充 | 待补充 |
| 完整性 | 待补充 | 待补充 |
| 一致性 | 待补充 | 待补充 |
| 及时性 | 待补充 | 待补充 |
| 唯一性 | 待补充 | 待补充 |
| 有效性 | 待补充 | 待补充 |

### 数据生命周期

待补充。

### 数据迁移和回滚

待补充。

### 异常数据处理

待补充。

### Data Never Fake 清单

- 待补充。

## UI/UX

### 是否涉及用户界面

待补充。

### UI Draft First

| 项目 | 内容 |
| --- | --- |
| 是否需要先出 UI 草图 | 待补充 |
| 前置 Gate 状态 | Idea / Product / System / 待补充 |
| MVP 闭环 | 待补充 |
| 核心用户动作 | 待补充 |
| 系统数据流是否已确认 | 待补充 |
| 草图形式 | 线框图 / 低保真 UI 图 / ASCII 布局 / Mermaid 流程 / 可预览原型 / 待补充 |
| 草图位置 | 待补充 |
| 用户确认状态 | 未确认 |
| 跳过原因 | 待补充 |

### 目标用户

待补充。

### 核心用户动作

待补充。

### 页面区域

待补充。

### 主要组件

待补充。

### 信息层级

待补充。

### 交互流程

待补充。

### 页面状态

| 状态 | 呈现方式 |
| --- | --- |
| 加载 | 待补充 |
| 空状态 | 待补充 |
| 错误 | 待补充 |
| 成功 | 待补充 |
| 禁用 | 待补充 |
| 编辑 | 待补充 |
| 确认 / 撤销 | 待补充 |

### 参考设计系统

待补充。

### 中国用户适配

待补充。

### 颜色策略

待补充。

### 组件来源

待补充。

### UI Never Fake 清单

- 待补充。

## Security

### 是否涉及安全边界

待补充。

### 信任边界

待补充。

### 认证 / 授权 / 角色

待补充。

### 敏感数据

待补充。

### 用户输入与输出处理

待补充。

### 外部 API / Webhook / 依赖

待补充。

### AI / Agent / RAG 安全边界

待补充。

### 审计与告警

待补充。

### 参考安全标准

| 标准 | 是否适用 | 说明 |
| --- | --- | --- |
| OWASP Top 10:2025 | 待补充 | Web 应用安全风险 |
| OWASP ASVS 5.0.0 | 待补充 | 应用安全验证 |
| OWASP API Security Top 10 2023 | 待补充 | API 安全风险 |
| OWASP Top 10 for LLM Applications 2025 | 待补充 | AI / LLM 应用安全风险 |
| NIST SSDF SP 800-218 | 待补充 | 安全开发流程 |

### 安全风险清单

| 风险 | 影响 | 防护方式 | 验证方式 |
| --- | --- | --- | --- |
| 待补充 | 待补充 | 待补充 | 待补充 |

### Security Never Fake 清单

- 不伪造认证状态。
- 不伪造授权结果。
- 不伪造支付、审核、风控、加密、审计或安全扫描结果。
- 不在代码、日志、测试快照或文档中暴露真实密钥和真实个人信息。

## Performance

### 是否涉及性能敏感路径

待补充。

### 受影响用户路径

待补充。

### 核心性能指标

待补充。

### 性能预算

| 指标 | 预算 | 说明 |
| --- | --- | --- |
| LCP | <= 2.5s | Web 前端首屏加载 |
| INP | <= 200ms | Web 前端交互响应 |
| CLS | <= 0.1 | Web 前端视觉稳定性 |
| 接口 P95 | 待补充 | 后端响应时间 |
| 错误率 | 待补充 | 服务可靠性 |

### 前端性能风险

待补充。

### 后端性能风险

待补充。

### AI / 模型调用性能风险

待补充。

### 可观测性

待补充。

### 性能验证方式

待补充。

## AI Evaluation

### 是否涉及 AI 行为

待补充。

### AI 任务定义

待补充。

### 输入样例

| 类型 | 样例 | 期望处理 |
| --- | --- | --- |
| 正常样例 1 | 待补充 | 待补充 |
| 正常样例 2 | 待补充 | 待补充 |
| 正常样例 3 | 待补充 | 待补充 |
| 边界样例 | 待补充 | 待补充 |
| 失败 / 恶意样例 | 待补充 | 待补充 |

### 期望输出标准

待补充。

### 评价方式

待补充。

### 通过标准

待补充。

### 失败处理

待补充。

### 人工审核边界

待补充。

### Prompt / 模型 / 参数 / 数据集版本

待补充。

## Dependency

### 是否涉及依赖变化

待补充。

### 依赖清单

| 依赖 | 版本 | 用途 | 替代方案 | 维护状态 | 安全 / 许可证风险 |
| --- | --- | --- | --- | --- | --- |
| 待补充 | 待补充 | 待补充 | 待补充 | 待补充 | 待补充 |

### 版本锁定策略

待补充。

### 体积 / 安装 / 冷启动影响

待补充。

### 移除成本

待补充。

## Cost

### 是否涉及持续费用

待补充。

### 成本来源

待补充。

### 计费单位

待补充。

### 调用频率和预算

| 资源 | 频率 | 单次成本 | 月度上限 | 控制方式 |
| --- | --- | --- | --- | --- |
| 待补充 | 待补充 | 待补充 | 待补充 | 待补充 |

### 成本可见性

待补充。

### 价值判断

待补充。

## Compatibility

### 目标环境

待补充。

### 最低版本

| 类型 | 最低版本 | 说明 |
| --- | --- | --- |
| macOS | 待补充 | 待补充 |
| Linux | 待补充 | 待补充 |
| Windows / WSL | 待补充 | 待补充 |
| Node.js | 待补充 | 待补充 |
| Python | 待补充 | 待补充 |
| 浏览器 | 待补充 | 待补充 |

### 路径 / Shell / 权限差异

待补充。

### 编码 / 换行 / 时区差异

待补充。

### 不支持环境的提示

待补充。

## Implementation

### 第一阶段 MVP 闭环

待补充。

### 修改范围

待补充。

### 验证方式

待补充。

### TDD 策略

| 项目 | 内容 |
| --- | --- |
| 是否需要 TDD | 待补充 |
| 失败测试描述 | 待补充 |
| Red 验证命令 | 待补充 |
| Green 验证命令 | 待补充 |
| 跳过 TDD 的原因 | 待补充 |

### AI-XP 短反馈循环

| 项目 | 内容 |
| --- | --- |
| 当前闭环 | 待补充 |
| 验证命令 | 待补充 |
| 是否进行小重构 | 待补充 |
| 小重构目标 | 待补充 |
| 二次验证结果 | 待补充 |
| 本次学习点 | 待补充 |
| 黑盒风险 | 待补充 |

### 回滚方式

待补充。

### 完成标准

待补充。

## Documentation

### 是否需要同步文档

待补充。

### 需要更新的文档

| 文档 | 是否需要更新 | 原因 |
| --- | --- | --- |
| PROJECT.md | 待补充 | 待补充 |
| docs/project-map.md | 待补充 | 待补充 |
| docs/architecture.md | 待补充 | 待补充 |
| docs/data-flow.md | 待补充 | 待补充 |
| docs/decision-log.md | 待补充 | 待补充 |
| docs/learning-notes.md | 待补充 | 待补充 |
| README.md | 待补充 | 待补充 |

### 文档事实来源

待补充。

## Verification

### 验证预算

| 项目 | 内容 |
| --- | --- |
| 预算级别 | Light / Targeted / Full / 待补充 |
| 选择原因 | 待补充 |
| 风险匹配说明 | 待补充 |

### 验证命令

| 检查 | 命令 | 结果 |
| --- | --- | --- |
| Lint | 待补充 | 待补充 |
| Type Check | 待补充 | 待补充 |
| Unit Test | 待补充 | 待补充 |
| Integration / E2E Test | 待补充 | 待补充 |
| Build | 待补充 | 待补充 |
| Manual Verification | 待补充 | 待补充 |

### 未执行检查

待补充。

### 剩余风险

待补充。

## Release / Rollback

### 是否涉及发布

待补充。

### 发布范围

待补充。

### 环境差异

待补充。

### 发布步骤

待补充。

### 回滚方案

待补充。

### 不可逆变化

待补充。

### 发布后观察指标

待补充。

### 停止条件

待补充。

## IPSI-G Gate 状态

| Gate | 是否通过 | 证据 |
| --- | --- | --- |
| Idea Gate | 未确认 | 待补充 |
| Product Gate | 未确认 | 待补充 |
| System Gate | 未确认 | 待补充 |
| Implementation Gate | 未确认 | 待补充 |

## Gate 激活清单

| Gate | 状态 | 原因 |
| --- | --- | --- |
| IPSI-G | 激活 | 默认激活，用于防止产品和系统未定义时过早实现 |
| UI/UX | 未确认 | 待补充 |
| Data | 未确认 | 待补充 |
| Security | 未确认 | 待补充 |
| Performance | 未确认 | 待补充 |
| AI Evaluation | 未确认 | 待补充 |
| Dependency | 未确认 | 待补充 |
| Cost | 未确认 | 待补充 |
| Compatibility | 未确认 | 待补充 |
| TDD | 未确认 | 待补充 |
| AI-XP Feedback | 未确认 | 待补充 |
| Documentation | 未确认 | 待补充 |
| Verification | 激活 | 默认激活，用于交付前验证 |
| Release / Rollback | 未确认 | 待补充 |

## 扩展 Gate 状态

| Gate | 是否通过 | 证据 |
| --- | --- | --- |
| UI/UX Gate | 未确认 | 待补充 |
| Data Gate | 未确认 | 待补充 |
| Security Gate | 未确认 | 待补充 |
| Performance Gate | 未确认 | 待补充 |
| AI Evaluation Gate | 未确认 | 待补充 |
| Dependency Gate | 未确认 | 待补充 |
| Cost Gate | 未确认 | 待补充 |
| Compatibility Gate | 未确认 | 待补充 |
| TDD Gate | 未确认 | 待补充 |
| AI-XP Feedback Gate | 未确认 | 待补充 |
| Documentation Gate | 未确认 | 待补充 |
| Verification Gate | 未确认 | 待补充 |
| Release / Rollback Gate | 未确认 | 待补充 |

## 需求变化记录

| 日期 | 变化内容 | 原因 | 影响范围 |
| --- | --- | --- | --- |
| 待补充 | 待补充 | 待补充 | 待补充 |

<!-- ai-development:end PROJECT.md -->
