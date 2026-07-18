# Multi-source ingestion design

Date: 2026-07-18
Project: AI Era Signals

## Goal

Expand ingestion beyond curated RSS feeds so every tracked person can collect useful, reliable, attributable signals from official sources, news discovery, social platforms, video, research, and developer communities.

The system should not treat every fetched item as equally trustworthy. Google News, Reddit, X, Facebook, YouTube search, and similar discovery channels should find candidates. Original publishers, official accounts, paper databases, and verified media pages should provide evidence.

## Source tiers

### Tier 1: Official and primary sources

Use these when available. Items can be auto-processed if the person match and topic match are strong.

- Company official RSS/blog/newsroom.
- Person official blog or personal website.
- Verified YouTube channel owned by the person or organization.
- Official GitHub organization or repository.
- arXiv or Semantic Scholar when the person is an author or directly mentioned in the paper metadata.
- Public company or university pages.

### Tier 2: Reputable secondary sources

Use for news and interviews. Items can be auto-processed only after quality checks.

- Major media and technology publications.
- MIT/Stanford/university news.
- Conference pages and public transcripts.
- Podcast pages with stable episode URLs.
- GDELT or Google News results that resolve to reputable original publishers.

### Tier 3: Social and discussion sources

Use as discovery and weak evidence. Most items should enter review first.

- X posts and replies.
- Reddit posts and comments.
- Hacker News threads.
- Facebook public Page posts.
- Instagram hashtag or creator media.
- LinkedIn posts.
- TikTok videos.
- Mastodon statuses.

## Manual source account fields

Each tracked person should have a source account profile. The profile can start as a CSV and later move into a database table.

Recommended fields:

- `person_slug`
- `person_name`
- `organization`
- `official_site_url`
- `official_blog_feed_url`
- `google_alert_feed_url`
- `x_handle`
- `x_user_id`
- `youtube_channel_ids`
- `linkedin_profile_url`
- `facebook_page_id`
- `instagram_username`
- `reddit_username`
- `reddit_subreddits`
- `mastodon_instance`
- `mastodon_account_id`
- `tiktok_username`
- `github_owner`
- `arxiv_author_query`
- `semantic_scholar_author_id`
- `source_notes`
- `manual_review_required`

## Manual setup steps

1. Audit the people list.

   Open `/people` and confirm the 20 tracked people are still the intended scope. For each person, decide whether the person is a company leader, researcher, investor, educator, or public commentator. This matters because a CEO usually has official company/news sources, while a researcher may be better covered by papers, talks, and university pages.

2. Fill `docs/source-account-manifest.template.csv`.

   Add only URLs and handles you can verify manually. Leave uncertain cells blank. A blank cell is better than a wrong account because wrong handles will poison attribution.

3. Create Google Alerts RSS feeds.

   For each person, create alerts with these query shapes:

   - `"Person Name" AI career`
   - `"Person Name" AI work`
   - `"Person Name" AI jobs`
   - `"Person Name" AI learning`
   - `"Person Name" "Organization" AI`

   Set delivery to RSS where available, then paste the feed URL into `google_alert_feed_url`.

4. Collect YouTube channels.

   Prefer official person, company, university, or conference channels. Do not add random clipping channels as primary sources. Clipping channels can be discovered through YouTube search, but they should require review.

5. Collect X account data.

   Add `x_handle` and, when API access is available, resolve it to `x_user_id`. Do not rely on scraping X web pages. Use the X API or a compliant provider.

6. Collect Reddit sources.

   Add known usernames only when the identity is verified. Add topic subreddits such as AI, MachineLearning, artificial, singularity, technology, or career guidance only as discovery sources. Reddit content should default to review.

7. Collect Facebook, Instagram, LinkedIn, and TikTok identifiers.

   These platforms have stricter API and permission rules. Use public Page IDs, organization pages, business/creator accounts, or research API access. Do not treat login-only or scraped content as a stable product dependency.

8. Collect research and code identifiers.

   Add arXiv author queries, Semantic Scholar author IDs, GitHub owners, and official project repositories where relevant. These sources are useful for researchers and technical leaders but may not contain career implications unless a release changes work, jobs, learning, productivity, or skills.

9. Mark review requirements.

   Set `manual_review_required=true` for social platforms, discussion forums, unknown publishers, clipping channels, short videos, and any source where identity is not independently verified.

10. Run a small ingestion test.

   After implementation, run each new source category with a small limit first. Inspect the raw items before approving automation. A good first pass is 5 to 10 items per source type.

## API credentials needed

Add credentials only for source types you choose to enable.

- `YOUTUBE_API_KEY`
- `X_BEARER_TOKEN`
- `REDDIT_CLIENT_ID`
- `REDDIT_CLIENT_SECRET`
- `REDDIT_USER_AGENT`
- `META_ACCESS_TOKEN`
- `LINKEDIN_ACCESS_TOKEN`
- `TIKTOK_CLIENT_KEY`
- `TIKTOK_CLIENT_SECRET`
- `SEMANTIC_SCHOLAR_API_KEY`

No API key should be committed to the repository. Use local environment variables.

## Reliability rules

- Store both `discovery_source_url` and `original_source_url` when a source is an aggregator.
- Show the original publisher in the UI, not Google News or GDELT, when possible.
- Require exact person-name matching before attribution.
- Require an AI signal plus a career, work, job, learning, skill, productivity, or growth signal.
- Reject biography-only, profile-only, entertainment, meme, and low-information content.
- Deduplicate by canonical URL, normalized title, person, and publish date.
- Social and discussion items should enter review unless they come from a verified official account.

## Implementation shape

The next implementation step should add:

- A source registry module with URL templates, tier, platform, and review policy.
- A person source manifest loader.
- Fetchers per platform type: RSS, Google News/Alerts, GDELT, Reddit RSS/API, YouTube API/RSS, X API, Meta Graph API, LinkedIn API, TikTok Research API, Mastodon API, arXiv, Semantic Scholar, GitHub, and Hacker News.
- A normalization layer that outputs the same raw item shape for every source.
- Tests for URL generation, review routing, reliability tiering, and deduplication.

## Acceptance criteria

- Every tracked person can generate more than one discovery query.
- The system can distinguish discovery source from original source.
- Social content is never auto-approved unless it comes from a verified owned account.
- Ingestion can run with only RSS sources enabled, so API keys are optional.
- Missing API keys skip that platform with a clear message instead of failing the whole run.
- The review UI can explain why a source was trusted, downgraded, or rejected.
