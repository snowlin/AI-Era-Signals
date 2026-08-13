export type Person = {
  id: number;
  name: string;
  slug: string;
  organization: string;
  role_title: string;
  role_source_url: string;
  last_verified_at: string;
  tracking_keywords: string[];
  tier: string;
  primary_track: string;
  learning_tags: string[];
  region: string;
};

export type GenerationStepMeta = {
  provider: string;
  model: string;
  fallback_used: boolean;
  reason: string;
  requested_provider?: string;
  requested_model?: string;
  run_id?: string;
};

export type ViewpointCard = {
  id: number;
  raw_item_id: number;
  person_id: number;
  created_at: string;
  source_title: string;
  source_type:
    | "manual"
    | "rss"
    | "research_validation"
    | "community_discussion"
    | "media_analysis"
    | "policy_media"
    | "official_statement"
    | "social_post"
    | "unknown";
  source_published_at: string | null;
  signal_kind:
    | "person_viewpoint"
    | "research_validation"
    | "community_signal"
    | "media_interpretation"
    | "policy_context"
    | "official_statement";
  quote_type: "direct_quote" | "paraphrase" | "media_summary" | "uncertain";
  viewpoint: string;
  summary_zh: string;
  career_implication_zh: string;
  growth_implication_zh: string;
  product_implication_zh: string;
  technical_implication_zh: string;
  startup_implication_zh: string;
  resonance_reason_zh: string;
  five_dimension_judgment: Record<
    "career" | "learning" | "product" | "technical" | "startup",
    {
      score: number;
      judgment_zh: string;
      reason_zh: string;
      evidence_anchor: string;
    }
  > | Record<string, never>;
  next_actions: {
    action_type:
      | "verify_source"
      | "track_person"
      | "learning"
      | "product_experiment"
      | "technical_experiment"
      | "startup_watch"
      | "archive";
    priority: "low" | "medium" | "high";
    action_zh: string;
  }[];
  essence_analysis:
    | {
        timeless_conclusion_zh: string;
        human_nature_zh: string;
        underlying_mechanism_zh: string;
        stability_reason_zh: string;
        reuse_scenarios_zh: string[];
      }
    | Record<string, never>;
  knowledge_deposit_value:
    | {
        value_level: "none" | "low" | "medium" | "high";
        value_reason_zh: string;
        reusable_principle_zh: string;
        suggested_library:
          | "none"
          | "reading_inbox"
          | "pattern_library"
          | "decision_library"
          | "product_library"
          | "technical_library"
          | "startup_library";
        pattern_tags: string[];
      }
    | Record<string, never>;
  pattern_tags: string[];
  decision_notes: string;
  reusable_principle: string;
  knowledge_export_status: "not_exported" | "exported" | "needs_review";
  generation_meta: {
    score?: GenerationStepMeta;
    insight?: GenerationStepMeta;
    thought?: GenerationStepMeta;
  };
  career_relevance_score: number;
  growth_relevance_score: number;
  confidence_score: number;
  evidence_excerpt: string;
  source_url: string;
  review_status: "pending" | "approved" | "rejected";
  review_note: string;
  human_reviewed: boolean;
  person?: Person;
};

export type DailyReport = {
  generated_at: string;
  headline: string;
  top_cards: ViewpointCard[];
};

export type IdeaReviewRequest = {
  idea: string;
};

export type IdeaReviewPreliminaryJudgment =
  | "insufficient_evidence"
  | "partially_supported"
  | "partially_challenged"
  | "worth_tracking"
  | "not_relevant";

export type IdeaReviewMatchedSignal = {
  viewpoint_card_id: number;
  person_name: string;
  organization: string;
  viewpoint: string;
  summary_zh: string;
  evidence_excerpt: string;
  source_url: string;
  relevance_reason_zh: string;
};

export type IdeaReviewDimension = {
  score: number;
  judgment_zh: string;
};

export type IdeaReviewResponse = {
  idea: string;
  preliminary_judgment: IdeaReviewPreliminaryJudgment;
  summary_en: string;
  summary_zh: string;
  resonance_reason_zh: string;
  five_dimension_judgment: Record<"career" | "learning" | "product" | "technical" | "startup", IdeaReviewDimension>;
  matched_signals: IdeaReviewMatchedSignal[];
  evidence_gaps_zh: string[];
  next_actions_zh: string[];
  knowledge_deposit_value_zh: string;
  generation_meta: Record<string, unknown>;
};

export type User = {
  id: number;
  email: string;
  display_name: string;
  plan: string;
  custom_api_key_set: boolean;
  is_admin: boolean;
  email_verified: boolean;
  account_status: string;
  created_at: string;
  last_login_at: string | null;
};

export type TokenResponse = {
  access_token: string;
  token_type: string;
  user: User;
};

export type UserQuotaStatus = {
  plan_name: string;
  monthly_ai_quota: number;
  used_ai_quota: number;
  remaining_ai_quota: number;
  can_use_byok: boolean;
  is_exceeded: boolean;
};

export type UserSavedCard = {
  id: number;
  user_id: number;
  viewpoint_card_id: number;
  user_note: string;
  library_category: string;
  personal_tags: string[];
  resonance_reason_zh: string;
  created_at: string;
  updated_at: string;
};

export type UserSavedCardPayload = {
  viewpoint_card_id: number;
  user_note: string;
  library_category: string;
  personal_tags: string[];
  resonance_reason_zh: string;
};

export type AdminOverview = {
  total_users: number;
  active_users_7d: number;
  ai_calls_total: number;
  saved_cards_total: number;
  pending_review_cards: number;
};

export type AdminUserSummary = {
  id: number;
  email: string;
  display_name: string;
  plan: string;
  is_admin: boolean;
  email_verified: boolean;
  account_status: string;
  custom_api_key_set: boolean;
  created_at: string;
  last_login_at: string | null;
  last_active_at: string | null;
  usage_events_count: number;
  saved_cards_count: number;
  review_actions_count: number;
};

export type AuthActionResponse = {
  message: string;
  email: string | null;
  dev_verification_url: string;
  dev_verification_token: string;
  dev_reset_url: string;
  dev_reset_token: string;
};
