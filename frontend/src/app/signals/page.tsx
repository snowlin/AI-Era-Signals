import { DataSourceStatus } from "@/components/DataSourceStatus";
import { PersonTabs } from "@/components/PersonTabs";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getPeopleWithMeta, getViewpoints, getViewpointsWithMeta, mergeDataSourceMeta } from "@/lib/api";
import type { ViewpointFilters } from "@/lib/api";

type SignalsPageProps = {
  searchParams?: Promise<Record<string, string | string[] | undefined>>;
};

const quoteTypeOptions = ["direct_quote", "paraphrase", "media_summary", "uncertain"] as const;

function firstParam(value: string | string[] | undefined): string {
  return Array.isArray(value) ? value[0] ?? "" : value ?? "";
}

function parseFilters(params: Record<string, string | string[] | undefined>): ViewpointFilters {
  const quoteType = firstParam(params.quote_type);
  return {
    q: firstParam(params.q),
    person_id: firstParam(params.person_id),
    quote_type: quoteTypeOptions.some((option) => option === quoteType)
      ? (quoteType as ViewpointFilters["quote_type"])
      : ""
  };
}

function countSignalsByPerson(cards: Awaited<ReturnType<typeof getViewpoints>>): Map<number, number> {
  const counts = new Map<number, number>();
  for (const card of cards) {
    counts.set(card.person_id, (counts.get(card.person_id) ?? 0) + 1);
  }
  return counts;
}

export default async function SignalsPage({ searchParams }: SignalsPageProps) {
  const filters = parseFilters((await searchParams) ?? {});
  const listFilters = {
    q: filters.q,
    quote_type: filters.quote_type
  };
  const [peopleResult, allMatchingViewpointsResult] = await Promise.all([
    getPeopleWithMeta(),
    getViewpointsWithMeta(listFilters)
  ]);
  const people = peopleResult.data;
  const allMatchingViewpoints = allMatchingViewpointsResult.data;
  const dataSource = mergeDataSourceMeta(peopleResult, allMatchingViewpointsResult);
  const signalCounts = countSignalsByPerson(allMatchingViewpoints);
  const requestedPersonId = filters.person_id ? Number(filters.person_id) : undefined;
  const activePersonId =
    requestedPersonId && people.some((person) => person.id === requestedPersonId)
      ? requestedPersonId
      : allMatchingViewpoints[0]?.person_id ?? people[0]?.id ?? 0;
  const viewpoints = allMatchingViewpoints.filter((card) => card.person_id === activePersonId);

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Opinion intelligence</p>
          <h1>Career signals from public AI viewpoints.</h1>
        </div>
        <p>
          Track how AI leaders talk about work, learning, productivity, and growth.
          Every card keeps the quote type, source evidence, and AI estimate labels visible.
        </p>
      </section>
      <DataSourceStatus
        apiBaseUrl={dataSource.apiBaseUrl}
        backendStatus={dataSource.backendStatus}
        sourceMode={dataSource.sourceMode}
      />
      <form className="filter-bar" action="/signals">
        <label>
          <span>Search</span>
          <input name="q" type="search" defaultValue={filters.q} placeholder="career, learning, source..." />
        </label>
        <label>
          <span>Quote type</span>
          <select name="quote_type" defaultValue={filters.quote_type}>
            <option value="">All quote types</option>
            {quoteTypeOptions.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
        <button type="submit">Apply</button>
      </form>
      <PersonTabs people={people} activePersonId={activePersonId} signalCounts={signalCounts} filters={filters} />
      <section className="stack">
        {viewpoints.length > 0 ? (
          viewpoints.map((card) => <ViewpointCard key={card.id} card={card} />)
        ) : (
          <p className="empty-state">No approved viewpoint cards match these filters.</p>
        )}
      </section>
    </>
  );
}
