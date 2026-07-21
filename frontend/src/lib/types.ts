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
};

export type ViewpointCard = {
  id: number;
  raw_item_id: number;
  person_id: number;
  created_at: string;
  quote_type: "direct_quote" | "paraphrase" | "media_summary" | "uncertain";
  viewpoint: string;
  summary_zh: string;
  career_implication_zh: string;
  growth_implication_zh: string;
  product_implication_zh: string;
  technical_implication_zh: string;
  startup_implication_zh: string;
  pattern_tags: string[];
  decision_notes: string;
  reusable_principle: string;
  knowledge_export_status: "not_exported" | "exported" | "needs_review";
  career_relevance_score: number;
  growth_relevance_score: number;
  confidence_score: number;
  evidence_excerpt: string;
  source_url: string;
  review_status: "pending" | "approved" | "rejected";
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
