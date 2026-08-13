import type { Person } from "@/lib/types";
import type { ViewpointFilters } from "@/lib/api";

type PersonTabsProps = {
  people: Person[];
  activePersonId: number;
  signalCounts: Map<number, number>;
  filters: ViewpointFilters;
};

function tabHref(person: Person, filters: ViewpointFilters): string {
  const params = new URLSearchParams();
  params.set("person_id", String(person.id));
  if (filters.q) {
    params.set("q", filters.q);
  }
  if (filters.industry) {
    params.set("industry", filters.industry);
  }
  if (filters.source_domain) {
    params.set("source_domain", filters.source_domain);
  }
  if (filters.signal_kind) {
    params.set("signal_kind", filters.signal_kind);
  }
  return `/signals?${params.toString()}`;
}

export function PersonTabs({ people, activePersonId, signalCounts, filters }: PersonTabsProps) {
  return (
    <nav className="person-tabs" aria-label="Tracked people">
      {people.map((person) => {
        const count = signalCounts.get(person.id) ?? 0;
        return (
          <a
            key={person.id}
            href={tabHref(person, filters)}
            aria-current={person.id === activePersonId ? "page" : undefined}
          >
            <span>{person.name}</span>
            <em>{count}</em>
          </a>
        );
      })}
    </nav>
  );
}
