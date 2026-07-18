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

* **Core Objective:** Track global AI key figures' public opinions on AI development, careers, work, learning, productivity, and personal growth.


* **Value Proposition:** Convert public opinions into structured career signals, learning signals, work signals, and risk warnings to help users make personal growth decisions.


* **Target Audience:** Professionals, students, and developers looking to understand how AI impacts their specific careers and learning paths.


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
