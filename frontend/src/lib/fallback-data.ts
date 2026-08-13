import type { DailyReport, Person, ViewpointCard } from "./types";

export const fallbackPeople: Person[] = [
  {
    id: 1,
    name: "Sam Altman",
    slug: "sam-altman",
    organization: "OpenAI",
    role_title: "CEO",
    role_source_url: "https://openai.com/",
    last_verified_at: "2026-06-16T00:00:00Z",
    tracking_keywords: ["Sam Altman", "OpenAI career", "AI work"],
    tier: "tier_1",
    primary_track: "ai_product_strategy",
    learning_tags: ["product_judgment", "startup_judgment", "industry_strategy"],
    region: "global"
  },
  {
    id: 2,
    name: "Fei-Fei Li",
    slug: "fei-fei-li",
    organization: "Stanford University",
    role_title: "Professor",
    role_source_url: "https://profiles.stanford.edu/fei-fei-li",
    last_verified_at: "2026-06-16T00:00:00Z",
    tracking_keywords: ["Fei-Fei Li", "human-centered AI", "AI learning"],
    tier: "key_figure",
    primary_track: "foundation_theory",
    learning_tags: ["research_mindset", "technical_judgment", "career_growth"],
    region: "chinese_origin_global"
  }
];

export const fallbackViewpoints: ViewpointCard[] = [];

export const fallbackReviewCards: ViewpointCard[] = [];

export const fallbackDailyReport: DailyReport = {
  generated_at: "2026-06-16T09:00:00Z",
  headline: "No verified AI work signals are available while the backend is unreachable.",
  top_cards: fallbackViewpoints
};
