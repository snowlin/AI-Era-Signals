import {
  fallbackDailyReport,
  fallbackPeople,
  fallbackReviewCards,
  fallbackViewpoints
} from "./fallback-data";
import { normalizeDimensionScore } from "./dimension-scoring";
import type { DailyReport, IdeaReviewRequest, IdeaReviewResponse, Person, ViewpointCard } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type ViewpointFilters = {
  q?: string;
  person_id?: string;
  quote_type?: ViewpointCard["quote_type"] | "";
  signal_kind?: ViewpointCard["signal_kind"] | "";
  created_from?: string;
  created_to?: string;
};

export type ReviewStatus = "approved" | "pending" | "rejected";

export type DataSourceMeta = {
  sourceMode: "backend" | "fallback";
  backendStatus: "ok" | "unreachable" | "error";
  apiBaseUrl: string;
};

export type DataResult<T> = DataSourceMeta & {
  data: T;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function normalizeString(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function normalizeRecord(value: unknown): Record<string, never> | Record<string, unknown> {
  return isRecord(value) ? value : {};
}

function normalizeStringList(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}

function normalizeFiveDimensionJudgment(value: unknown): ViewpointCard["five_dimension_judgment"] {
  const dimensions: Record<string, {
    score: number;
    judgment_zh: string;
    reason_zh: string;
    evidence_anchor: string;
  }> = {};
  for (const [key, dimension] of Object.entries(normalizeRecord(value))) {
    if (!isRecord(dimension)) {
      continue;
    }
    const judgment = normalizeString(dimension.judgment_zh).trim();
    if (!judgment) {
      continue;
    }
    dimensions[key] = {
      score: normalizeDimensionScore(dimension.score, judgment),
      judgment_zh: judgment,
      reason_zh: normalizeString(dimension.reason_zh).trim(),
      evidence_anchor: normalizeString(dimension.evidence_anchor).trim()
    };
  }
  return dimensions as ViewpointCard["five_dimension_judgment"];
}

function normalizeNextActions(value: unknown): ViewpointCard["next_actions"] {
  return Array.isArray(value)
    ? value.flatMap((item) => {
        if (!isRecord(item)) {
          return [];
        }
        const actionZh = normalizeString(item.action_zh).trim();
        if (!actionZh) {
          return [];
        }
        return [
          {
            action_type: normalizeActionType(item.action_type),
            priority: normalizeActionPriority(item.priority),
            action_zh: actionZh
          }
        ];
      })
    : [];
}

function normalizeActionType(value: unknown): ViewpointCard["next_actions"][number]["action_type"] {
  const actionTypes: ViewpointCard["next_actions"][number]["action_type"][] = [
    "verify_source",
    "track_person",
    "learning",
    "product_experiment",
    "technical_experiment",
    "startup_watch",
    "archive"
  ];
  return actionTypes.includes(value as ViewpointCard["next_actions"][number]["action_type"])
    ? (value as ViewpointCard["next_actions"][number]["action_type"])
    : "verify_source";
}

function normalizeActionPriority(value: unknown): ViewpointCard["next_actions"][number]["priority"] {
  const priorities: ViewpointCard["next_actions"][number]["priority"][] = ["low", "medium", "high"];
  return priorities.includes(value as ViewpointCard["next_actions"][number]["priority"])
    ? (value as ViewpointCard["next_actions"][number]["priority"])
    : "medium";
}

function normalizeKnowledgeDepositValue(value: unknown): ViewpointCard["knowledge_deposit_value"] {
  const record = normalizeRecord(value);
  if (!("value_level" in record)) {
    return {};
  }
  return record as ViewpointCard["knowledge_deposit_value"];
}

function normalizeEssenceAnalysis(value: unknown): ViewpointCard["essence_analysis"] {
  const record = normalizeRecord(value);
  const timelessConclusion = normalizeString(record.timeless_conclusion_zh).trim();
  if (!timelessConclusion) {
    return {};
  }
  return {
    timeless_conclusion_zh: timelessConclusion,
    human_nature_zh: normalizeString(record.human_nature_zh).trim(),
    underlying_mechanism_zh: normalizeString(record.underlying_mechanism_zh).trim(),
    stability_reason_zh: normalizeString(record.stability_reason_zh).trim(),
    reuse_scenarios_zh: normalizeStringList(record.reuse_scenarios_zh)
  };
}

function normalizeKnowledgeExportStatus(value: unknown): ViewpointCard["knowledge_export_status"] {
  return value === "not_exported" || value === "exported" || value === "needs_review" ? value : "needs_review";
}

function normalizeSourceType(value: unknown): ViewpointCard["source_type"] {
  const sourceTypes: ViewpointCard["source_type"][] = [
    "manual",
    "rss",
    "research_validation",
    "community_discussion",
    "media_analysis",
    "policy_media",
    "official_statement",
    "social_post",
    "unknown"
  ];
  return sourceTypes.includes(value as ViewpointCard["source_type"]) ? (value as ViewpointCard["source_type"]) : "unknown";
}

function normalizeSignalKind(value: unknown): ViewpointCard["signal_kind"] {
  const signalKinds: ViewpointCard["signal_kind"][] = [
    "person_viewpoint",
    "research_validation",
    "community_signal",
    "media_interpretation",
    "policy_context",
    "official_statement"
  ];
  return signalKinds.includes(value as ViewpointCard["signal_kind"])
    ? (value as ViewpointCard["signal_kind"])
    : "person_viewpoint";
}

function normalizeGenerationStepMeta(value: unknown): NonNullable<ViewpointCard["generation_meta"]["score"]> | undefined {
  if (!isRecord(value)) {
    return undefined;
  }
  const provider = normalizeString(value.provider).trim();
  if (!provider) {
    return undefined;
  }
  const meta: NonNullable<ViewpointCard["generation_meta"]["score"]> = {
    provider,
    model: normalizeString(value.model).trim(),
    fallback_used: Boolean(value.fallback_used),
    reason: normalizeString(value.reason).trim()
  };
  const requestedProvider = normalizeString(value.requested_provider).trim();
  const requestedModel = normalizeString(value.requested_model).trim();
  const runId = normalizeString(value.run_id).trim();
  if (requestedProvider) {
    meta.requested_provider = requestedProvider;
  }
  if (requestedModel) {
    meta.requested_model = requestedModel;
  }
  if (runId) {
    meta.run_id = runId;
  }
  return meta;
}

function normalizeGenerationMeta(value: unknown): ViewpointCard["generation_meta"] {
  const record = normalizeRecord(value);
  return {
    score: normalizeGenerationStepMeta(record.score),
    insight: normalizeGenerationStepMeta(record.insight),
    thought: normalizeGenerationStepMeta(record.thought)
  };
}

function normalizeViewpointCard(card: ViewpointCard): ViewpointCard {
  return {
    ...card,
    source_title: normalizeString(card.source_title),
    source_type: normalizeSourceType(card.source_type),
    signal_kind: normalizeSignalKind(card.signal_kind),
    source_published_at: normalizeString(card.source_published_at) || null,
    product_implication_zh: normalizeString(card.product_implication_zh),
    technical_implication_zh: normalizeString(card.technical_implication_zh),
    startup_implication_zh: normalizeString(card.startup_implication_zh),
    resonance_reason_zh: normalizeString(card.resonance_reason_zh),
    five_dimension_judgment: normalizeFiveDimensionJudgment(card.five_dimension_judgment),
    next_actions: normalizeNextActions(card.next_actions),
    essence_analysis: normalizeEssenceAnalysis(card.essence_analysis),
    knowledge_deposit_value: normalizeKnowledgeDepositValue(card.knowledge_deposit_value),
    pattern_tags: normalizeStringList(card.pattern_tags),
    decision_notes: normalizeString(card.decision_notes),
    reusable_principle: normalizeString(card.reusable_principle),
    knowledge_export_status: normalizeKnowledgeExportStatus(card.knowledge_export_status),
    review_note: normalizeString(card.review_note),
    generation_meta: normalizeGenerationMeta(card.generation_meta)
  };
}

function normalizeViewpointCards(cards: ViewpointCard[]): ViewpointCard[] {
  return Array.isArray(cards) ? cards.map(normalizeViewpointCard) : [];
}

function backendMeta(): DataSourceMeta {
  return {
    sourceMode: "backend",
    backendStatus: "ok",
    apiBaseUrl: API_BASE_URL
  };
}

function fallbackMeta(backendStatus: DataSourceMeta["backendStatus"]): DataSourceMeta {
  return {
    sourceMode: "fallback",
    backendStatus,
    apiBaseUrl: API_BASE_URL
  };
}

export function mergeDataSourceMeta(...items: DataSourceMeta[]): DataSourceMeta {
  const failedItem = items.find((item) => item.backendStatus !== "ok");
  if (failedItem) {
    return fallbackMeta(failedItem.backendStatus);
  }
  return backendMeta();
}

async function fetchJsonWithMeta<T>(path: string, fallback: T): Promise<DataResult<T>> {
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      cache: "no-store"
    });
    if (!response.ok) {
      return {
        data: fallback,
        ...fallbackMeta("error")
      };
    }
    return {
      data: (await response.json()) as T,
      ...backendMeta()
    };
  } catch {
    return {
      data: fallback,
      ...fallbackMeta("unreachable")
    };
  }
}

async function fetchJson<T>(path: string, fallback: T): Promise<T> {
  const result = await fetchJsonWithMeta<T>(path, fallback);
  return result.data;
}

function attachPeople(cards: ViewpointCard[], people: Person[]): ViewpointCard[] {
  return cards.map((card) => ({
    ...card,
    person: card.person ?? people.find((person) => person.id === card.person_id)
  }));
}

function buildQueryString(filters?: ViewpointFilters): string {
  const params = new URLSearchParams();
  if (filters?.q) {
    params.set("q", filters.q);
  }
  if (filters?.person_id) {
    params.set("person_id", filters.person_id);
  }
  if (filters?.quote_type) {
    params.set("quote_type", filters.quote_type);
  }
  if (filters?.signal_kind) {
    params.set("signal_kind", filters.signal_kind);
  }
  if (filters?.created_from) {
    params.set("created_from", filters.created_from);
  }
  if (filters?.created_to) {
    params.set("created_to", filters.created_to);
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

function filterFallbackCards(cards: ViewpointCard[], filters?: ViewpointFilters): ViewpointCard[] {
  const query = filters?.q?.trim().toLowerCase();
  return cards.filter((card) => {
    const matchesQuery = query
      ? [
          card.viewpoint,
          card.summary_zh,
          card.career_implication_zh,
          card.growth_implication_zh,
          card.evidence_excerpt,
          card.source_url,
          card.person?.name,
          card.person?.organization
        ]
          .filter(Boolean)
          .some((value) => value?.toLowerCase().includes(query))
      : true;
    const matchesPerson = filters?.person_id ? card.person_id === Number(filters.person_id) : true;
    const matchesQuoteType = filters?.quote_type ? card.quote_type === filters.quote_type : true;
    const matchesSignalKind = filters?.signal_kind ? card.signal_kind === filters.signal_kind : true;
    const createdAt = new Date(card.created_at).getTime();
    const matchesCreatedFrom = filters?.created_from
      ? createdAt >= new Date(filters.created_from).getTime()
      : true;
    const matchesCreatedTo = filters?.created_to ? createdAt < new Date(filters.created_to).getTime() : true;
    return matchesQuery && matchesPerson && matchesQuoteType && matchesSignalKind && matchesCreatedFrom && matchesCreatedTo;
  });
}

export async function getPeople(): Promise<Person[]> {
  return fetchJson<Person[]>("/people", fallbackPeople);
}

export async function getPeopleWithMeta(): Promise<DataResult<Person[]>> {
  return fetchJsonWithMeta<Person[]>("/people", fallbackPeople);
}

export async function getViewpoints(filters?: ViewpointFilters): Promise<ViewpointCard[]> {
  const result = await getViewpointsWithMeta(filters);
  return result.data;
}

export async function getViewpointsWithMeta(filters?: ViewpointFilters): Promise<DataResult<ViewpointCard[]>> {
  const peopleResult = await getPeopleWithMeta();
  const fallback = attachPeople(fallbackViewpoints, peopleResult.data);
  const cardsResult = await fetchJsonWithMeta<ViewpointCard[]>(
    `/viewpoints${buildQueryString(filters)}`,
    fallback
  );
  return {
    data: filterFallbackCards(attachPeople(normalizeViewpointCards(cardsResult.data), peopleResult.data), filters),
    ...mergeDataSourceMeta(peopleResult, cardsResult)
  };
}

export async function getReviewQueue(): Promise<ViewpointCard[]> {
  const result = await getReviewQueueWithMeta();
  return result.data;
}

export async function getReviewQueueWithMeta(): Promise<DataResult<ViewpointCard[]>> {
  const peopleResult = await getPeopleWithMeta();
  const cardsResult = await fetchJsonWithMeta<ViewpointCard[]>("/review-queue", fallbackReviewCards);
  return {
    data: attachPeople(normalizeViewpointCards(cardsResult.data), peopleResult.data),
    ...mergeDataSourceMeta(peopleResult, cardsResult)
  };
}

export async function reviewViewpointCard(
  viewpointId: number,
  reviewStatus: ReviewStatus | "deleted",
  reviewNote: string
): Promise<ViewpointCard | null> {
  const response = await fetch(`${API_BASE_URL}/viewpoints/${viewpointId}/review`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ review_status: reviewStatus, review_note: reviewNote }),
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Review request failed with status ${response.status}`);
  }

  const payload = (await response.json()) as { viewpoint_card: ViewpointCard | null };
  return payload.viewpoint_card ? normalizeViewpointCard(payload.viewpoint_card) : null;
}

export async function regenerateViewpointCard(viewpointId: number): Promise<ViewpointCard | null> {
  const response = await fetch(`${API_BASE_URL}/viewpoints/${viewpointId}/regenerate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Regenerate request failed with status ${response.status}`);
  }

  const payload = (await response.json()) as { viewpoint_card: ViewpointCard | null };
  return payload.viewpoint_card ? normalizeViewpointCard(payload.viewpoint_card) : null;
}

function buildDailyReportHeadline(cards: ViewpointCard[]): string {
  if (cards.length === 0) {
    return "No approved AI work signals are available yet.";
  }

  const people = Array.from(
    new Set(cards.map((card) => card.person?.name ?? `Person #${card.person_id}`))
  );
  const names = people.slice(0, 2).join(" and ");
  const suffix = people.length > 2 ? ` and ${people.length - 2} more` : "";
  return `${cards.length} AI work signals from ${names}${suffix}.`;
}

function getTodayDateRange(): Pick<ViewpointFilters, "created_from" | "created_to"> {
  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const startOfTomorrow = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
  return {
    created_from: startOfToday.toISOString(),
    created_to: startOfTomorrow.toISOString()
  };
}

export async function getDailyReport(): Promise<DailyReport> {
  const report = await getDailyReportWithMeta();
  return report.data;
}

export async function getDailyReportWithMeta(): Promise<DataResult<DailyReport>> {
  let cardsResult = await getViewpointsWithMeta(getTodayDateRange());
  let cards = cardsResult.data;
  let isLatestFallback = false;

  if (cards.length === 0) {
    cardsResult = await getViewpointsWithMeta();
    cards = cardsResult.data;
    isLatestFallback = true;
  }

  const headline = cards.length === 0
    ? "No approved AI work signals are available yet."
    : isLatestFallback
    ? `${cards.length} Latest AI work signals from ${Array.from(new Set(cards.map((c) => c.person?.name ?? `Person #${c.person_id}`))).slice(0, 2).join(" and ")}.`
    : buildDailyReportHeadline(cards);

  return {
    data: {
      ...fallbackDailyReport,
      headline,
      generated_at: new Date().toISOString(),
      top_cards: cards.slice(0, 10)
    },
    ...mergeDataSourceMeta(cardsResult)
  };
}

export async function reviewIdea(payload: IdeaReviewRequest): Promise<IdeaReviewResponse> {
  const response = await fetch("/api/ideas/review", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload),
    cache: "no-store"
  });
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }
  return (await response.json()) as IdeaReviewResponse;
}
