start

# Comprehensive Guide: Building an AI Career Opinion Tracking System

This document synthesizes best practices for building an AI-powered opinion tracking system, merging robust AI pipeline architectures with a focused, vertical application for tracking career and growth signals.

## 1. Product Definition & Core Value

Rather than building a generic news aggregator, the goal is to create a vertical AI opinion tracker and career signal analysis product.

* **Core Objective:** Track global AI key figures' public opinions on AI development, careers, work, learning, productivity, and personal growth.


* **Value Proposition:** Convert public opinions into structured career signals, learning signals, work signals, and risk warnings to help users make personal growth decisions.


* **Target Audience:** Professionals, students, and developers looking to understand how AI impacts their specific careers and learning paths.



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



---

## 6. Quality Control & Human-in-the-Loop

Trust is the core of this product. The system must include strict quality safeguards.

* Always display the original source link and evidence excerpt.


* Never disguise an AI paraphrase or media summary as a direct quote.


* Include a `human_reviewed` mechanism where low-confidence items are sent to a manual review queue before being published.