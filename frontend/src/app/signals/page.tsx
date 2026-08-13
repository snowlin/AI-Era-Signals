import { DataSourceStatus } from "@/components/DataSourceStatus";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getPeopleWithMeta, getViewpoints, getViewpointsWithMeta, mergeDataSourceMeta } from "@/lib/api";
import type { ViewpointFilters } from "@/lib/api";
import { inferIndustryCategory, industryOptions, parseIndustryCategory } from "@/lib/industry";
import { parseSignalKind, signalKindOptions } from "@/lib/signal-kind";
import { sourceDomainFromUrl } from "@/lib/source-domain";

export const dynamic = "force-dynamic";
export const revalidate = 0;

type SignalsPageProps = {
  searchParams?: Promise<Record<string, string | string[] | undefined>>;
};

function firstParam(value: string | string[] | undefined): string {
  return Array.isArray(value) ? value[0] ?? "" : value ?? "";
}

function parseFilters(params: Record<string, string | string[] | undefined>): ViewpointFilters {
  const signalKind = firstParam(params.signal_kind);
  return {
    q: firstParam(params.q),
    person_id: firstParam(params.person_id),
    industry: parseIndustryCategory(firstParam(params.industry)),
    source_domain: firstParam(params.source_domain),
    signal_kind: parseSignalKind(signalKind)
  };
}

function filterLabel(value: string | undefined, fallback: string): string {
  return value?.trim() || fallback;
}

function selectedPersonName(people: Awaited<ReturnType<typeof getPeopleWithMeta>>["data"], personId: string | undefined): string {
  const id = personId ? Number(personId) : 0;
  return people.find((person) => person.id === id)?.name ?? "全部人物";
}

function selectedOptionLabel<T extends { value: string; label: string }>(options: T[], value: string | undefined): string {
  return options.find((option) => option.value === value)?.label ?? options[0]?.label ?? "全部";
}

function selectedSignalKindLabel(value: ViewpointFilters["signal_kind"]): string {
  return selectedOptionLabel(signalKindOptions, value ?? "");
}

function selectedIndustryLabel(value: string | undefined): string {
  return selectedOptionLabel(industryOptions, value ?? "");
}

function buildActiveFilterSummary(
  people: Awaited<ReturnType<typeof getPeopleWithMeta>>["data"],
  filters: ViewpointFilters
): string {
  const entries = [
    `人物: ${selectedPersonName(people, filters.person_id)}`,
    `行业: ${selectedIndustryLabel(filters.industry)}`,
    `信号: ${selectedSignalKindLabel(filters.signal_kind)}`,
    `来源: ${filterLabel(filters.source_domain, "全部来源")}`
  ];
  if (filters.q) {
    entries.push(`关键词: ${filters.q}`);
  }
  return entries.join(" · ");
}

export default async function SignalsPage({ searchParams }: SignalsPageProps) {
  const filters = parseFilters((await searchParams) ?? {});
  const listFilters = {
    q: filters.q,
    signal_kind: filters.signal_kind
  };
  const [peopleResult, allMatchingViewpointsResult] = await Promise.all([
    getPeopleWithMeta(),
    getViewpointsWithMeta(listFilters)
  ]);
  const people = peopleResult.data;
  const allMatchingViewpoints = allMatchingViewpointsResult.data;
  const dataSource = mergeDataSourceMeta(peopleResult, allMatchingViewpointsResult);
  const sourceScopedViewpoints = allMatchingViewpoints.filter((card) => {
    const matchesPerson = filters.person_id ? card.person_id === Number(filters.person_id) : true;
    const matchesIndustry = filters.industry ? inferIndustryCategory(card).value === filters.industry : true;
    const matchesSource = filters.source_domain ? sourceDomainFromUrl(card.source_url) === filters.source_domain : true;
    return matchesPerson && matchesIndustry && matchesSource;
  });
  const sourceDomains = Array.from(new Set(allMatchingViewpoints.map((card) => sourceDomainFromUrl(card.source_url))))
    .filter(Boolean)
    .sort();
  const viewpoints = sourceScopedViewpoints;
  const activeFilterSummary = buildActiveFilterSummary(people, filters);

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Signals</p>
          <h1>公开精选 AI 时代信号。</h1>
        </div>
        <p>
          未登录也可以快速阅读来源可查的公开信号。登录后可保存到个人知识库，继续生成你的每日简报和长期决策资产。
        </p>
      </section>
      <DataSourceStatus
        apiBaseUrl={dataSource.apiBaseUrl}
        backendStatus={dataSource.backendStatus}
        sourceMode={dataSource.sourceMode}
      />
      <form className="filter-bar signals-filter-bar" action="/signals">
        <div className="filter-primary-row">
          <label>
            <span>人物</span>
            <select name="person_id" defaultValue={filters.person_id}>
              <option value="">全部人物</option>
              {people.map((person) => (
                <option key={person.id} value={person.id}>
                  {person.name}
                </option>
              ))}
            </select>
          </label>
        <label>
          <span>行业分类</span>
          <select name="industry" defaultValue={filters.industry}>
            {industryOptions.map((option) => (
              <option key={option.value || "all"} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>信号类型</span>
          <select name="signal_kind" defaultValue={filters.signal_kind}>
            {signalKindOptions.map((option) => (
              <option key={option.value || "all"} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>来源分类</span>
          <select name="source_domain" defaultValue={filters.source_domain}>
            <option value="">全部来源</option>
            {sourceDomains.map((domain) => (
              <option key={domain} value={domain}>
                {domain}
              </option>
            ))}
          </select>
        </label>
        </div>
        <div className="filter-search-row">
          <label>
            <span>关键词搜索（可选）</span>
            <input name="q" type="search" defaultValue={filters.q} placeholder="搜索人物、公司、职业、学习、来源..." />
          </label>
          <button type="submit">应用筛选</button>
        </div>
      </form>
      <section className="active-filter-strip" aria-label="当前筛选">
        <span>当前筛选</span>
        <strong>{activeFilterSummary}</strong>
      </section>
      <section className="stack">
        {viewpoints.length > 0 ? (
          viewpoints.map((card) => <ViewpointCard key={card.id} card={card} variant="signalSummary" />)
        ) : (
          <p className="empty-state">No public viewpoint cards match these filters.</p>
        )}
      </section>
    </>
  );
}
