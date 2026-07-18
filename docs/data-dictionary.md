# Data Dictionary

## people

- `id`: stable person record identifier.
- `name`: public figure name.
- `slug`: stable URL-friendly identifier.
- `organization`: current primary organization.
- `role_title`: current public role.
- `role_source_url`: source used to verify the role.
- `last_verified_at`: date the role was last checked.
- `tracking_keywords`: search terms used during ingestion.
- `tier`: curation priority.
- `created_at`: timestamp when the person record was created.
- `updated_at`: timestamp when the person record was last updated.

## sources

- `id`: stable source record identifier.
- `name`: human-readable source name.
- `source_type`: source category such as `rss`, `company_blog`, `personal_blog`, `youtube_search`, `google_alert`, or `manual`.
- `url`: canonical source URL.
- `reliability_note`: short note about source quality or limitations.
- `created_at`: timestamp when the source record was created.
- `updated_at`: timestamp when the source record was last updated.

## raw_items

- `id`: stable raw item record identifier.
- `source_id`: source record that produced the item.
- `person_id`: target figure associated with the item.
- `title`: source item title.
- `source_url`: original URL for verification.
- `published_at`: source publication timestamp when available.
- `raw_text`: unprocessed text captured from the source.
- `status`: processing state for ingestion and extraction.
- `created_at`: timestamp when the raw item was created.
- `updated_at`: timestamp when the raw item was last updated.
- `status = new`: item was stored but not processed.
- `status = processing`: extraction is running.
- `status = processed`: extraction produced at least one card.
- `status = not_relevant`: item failed the AI plus career or growth relevance filter.
- `status = needs_review`: item produced a card that needs human review.
- `status = failed`: extraction failed.

## viewpoint_cards

- `id`: stable viewpoint card record identifier.
- `raw_item_id`: raw item that produced the card.
- `person_id`: target figure associated with the viewpoint.
- `quote_type`: attribution and wording category.
- `quote_type = direct_quote`: exact quote from the source.
- `quote_type = paraphrase`: rewritten viewpoint attributed to the source.
- `quote_type = media_summary`: summary from a media or transcript source.
- `quote_type = uncertain`: attribution or wording is uncertain.
- `viewpoint`: structured statement of the extracted opinion.
- `summary_zh`: Chinese summary of the core viewpoint.
- `career_implication_zh`: Chinese explanation of career implications.
- `growth_implication_zh`: Chinese explanation of growth or learning implications.
- `product_implication_zh`: Chinese explanation of product strategy, positioning, user need, or product design implications.
- `technical_implication_zh`: Chinese explanation of architecture, AI engineering, agent, workflow, RAG, MCP, or tool-calling implications.
- `startup_implication_zh`: Chinese explanation of market, moat, pricing, distribution, or founder judgment implications.
- `pattern_tags`: reusable AI-ROS pattern labels such as `agent_pattern`, `workflow_pattern`, `prompt_pattern`, or `product_pattern`.
- `decision_notes`: notes about when to use, avoid, replace, or revisit the idea behind the card.
- `reusable_principle`: short reusable principle for future product, coding, learning, or startup decisions.
- `knowledge_export_status`: whether the card has been exported into a long-term knowledge base.
- `career_relevance_score`: AI estimate from 0 to 1.
- `growth_relevance_score`: AI estimate from 0 to 1.
- `confidence_score`: AI estimate of extraction confidence from 0 to 1.
- `evidence_excerpt`: short source excerpt supporting the card.
- `source_url`: original source URL for verification.
- `review_status`: `pending`, `approved`, or `rejected`.
- `human_reviewed`: whether a person has reviewed the card.
- `created_at`: timestamp when the viewpoint card was created.
- `updated_at`: timestamp when the viewpoint card was last updated.
