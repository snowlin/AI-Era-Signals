import {
  fallbackDailyReport,
  fallbackPeople,
  fallbackReviewCards,
  fallbackViewpoints
} from "./fallback-data";
import type { DailyReport, IdeaReviewRequest, IdeaReviewResponse, Person, ViewpointCard } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type ViewpointFilters = {
  q?: string;
  person_id?: string;
  quote_type?: ViewpointCard["quote_type"] | "";
  created_from?: string;
  created_to?: string;
};

async function fetchJson<T>(path: string, fallback: T): Promise<T> {
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      cache: "no-store"
    });
    if (!response.ok) {
      return fallback;
    }
    return (await response.json()) as T;
  } catch {
    return fallback;
  }
}

async function postJson<TResponse, TRequest>(path: string, payload: TRequest): Promise<TResponse> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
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
  return (await response.json()) as TResponse;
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
    const createdAt = new Date(card.created_at).getTime();
    const matchesCreatedFrom = filters?.created_from
      ? createdAt >= new Date(filters.created_from).getTime()
      : true;
    const matchesCreatedTo = filters?.created_to ? createdAt < new Date(filters.created_to).getTime() : true;
    return matchesQuery && matchesPerson && matchesQuoteType && matchesCreatedFrom && matchesCreatedTo;
  });
}

export async function getPeople(): Promise<Person[]> {
  return fetchJson<Person[]>("/people", fallbackPeople);
}

export async function getViewpoints(filters?: ViewpointFilters): Promise<ViewpointCard[]> {
  const people = await getPeople();
  const fallback = attachPeople(fallbackViewpoints, people);
  const cards = await fetchJson<ViewpointCard[]>(`/viewpoints${buildQueryString(filters)}`, fallback);
  return filterFallbackCards(attachPeople(cards, people), filters);
}

export async function getReviewQueue(): Promise<ViewpointCard[]> {
  const people = await getPeople();
  const cards = await fetchJson<ViewpointCard[]>("/review-queue", fallbackReviewCards);
  return attachPeople(cards, people);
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
  const cards = await getViewpoints(getTodayDateRange());
  return {
    ...fallbackDailyReport,
    headline: buildDailyReportHeadline(cards),
    generated_at: new Date().toISOString(),
    top_cards: cards.slice(0, 3)
  };
}

export async function reviewIdea(payload: IdeaReviewRequest): Promise<IdeaReviewResponse> {
  return postJson<IdeaReviewResponse, IdeaReviewRequest>("/ideas/review", payload);
}
