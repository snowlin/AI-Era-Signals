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
- `resonance_reason_zh`: Chinese explanation of why this signal resonates with the personal AI-ROS direction. Empty means no trusted resonance reason was generated.
- `five_dimension_judgment`: JSON object keyed by `career`, `learning`, `product`, `technical`, and `startup`. Each dimension contains `score`, `judgment_zh`, `reason_zh`, and `evidence_anchor`.
- `next_actions`: JSON array of recommended next actions. Allowed `action_type` values include `verify_source`, `track_person`, `learning`, `product_experiment`, `technical_experiment`, `startup_watch`, and `archive`.
- `knowledge_deposit_value`: JSON object describing whether the card should enter a long-term AI-ROS library. It contains `value_level`, `value_reason_zh`, `reusable_principle_zh`, `suggested_library`, and `pattern_tags`.
- `product_implication_zh`: Compatibility field derived from the Thought Agent for product implications. The v2 UI should prefer `five_dimension_judgment.product`.
- `technical_implication_zh`: Compatibility field derived from the Thought Agent for technical implications. The v2 UI should prefer `five_dimension_judgment.technical`.
- `startup_implication_zh`: Compatibility field derived from the Thought Agent for startup implications. The v2 UI should prefer `five_dimension_judgment.startup`.
- `pattern_tags`: reusable AI-ROS pattern labels from the Thought Agent. Allowed values are `agent_pattern`, `workflow_pattern`, `prompt_pattern`, `architecture_pattern`, `memory_pattern`, `tool_calling_pattern`, and `product_pattern`.
- `decision_notes`: notes about when to use, avoid, replace, or revisit the idea behind the card. Empty means no trusted decision note was generated.
- `reusable_principle`: short reusable principle for future product, coding, learning, or startup decisions. Empty means no trusted reusable principle was generated.
- `knowledge_export_status`: whether the card has been exported into a long-term knowledge base. `needs_review` means the card still needs human review before export, even when Thought Agent fields exist.
- `career_relevance_score`: AI estimate from 0 to 1.
- `growth_relevance_score`: AI estimate from 0 to 1.
- `confidence_score`: AI estimate of extraction confidence from 0 to 1.
- `evidence_excerpt`: short source excerpt supporting the card.
- `source_url`: original source URL for verification.
- `review_status`: `pending`, `approved`, or `rejected`.
- `human_reviewed`: whether a person has reviewed the card.
- `created_at`: timestamp when the viewpoint card was created.
- `updated_at`: timestamp when the viewpoint card was last updated.
