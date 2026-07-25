import Link from "next/link";

import type { Person } from "@/lib/types";

type PersonTableProps = {
  people: Person[];
};

export function PersonTable({ people }: PersonTableProps) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Organization</th>
            <th>Role</th>
            <th>Verified</th>
            <th>Tier</th>
            <th>Tracking keywords</th>
          </tr>
        </thead>
        <tbody>
          {people.map((person) => (
            <tr key={person.id}>
              <td>
                <Link href={`/signals?person_id=${person.id}`} aria-label={`View viewpoints from ${person.name}`}>
                  <strong>{person.name}</strong>
                </Link>
              </td>
              <td>{person.organization}</td>
              <td>
                <a href={person.role_source_url} target="_blank" rel="noreferrer">
                  {person.role_title}
                </a>
              </td>
              <td>{new Date(person.last_verified_at).toLocaleDateString()}</td>
              <td>{person.tier}</td>
              <td>{person.tracking_keywords.join(", ")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
