import { DataSourceStatus } from "@/components/DataSourceStatus";
import { PersonTable } from "@/components/PersonTable";
import { getPeopleWithMeta } from "@/lib/api";

export default async function PeoplePage() {
  const peopleResult = await getPeopleWithMeta();
  const people = peopleResult.data;

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Tracking list</p>
          <h1>Verified people and role sources.</h1>
        </div>
        <p>
          Role metadata is part of the product surface because AI industry roles change
          quickly. Each person keeps a verification URL and timestamp.
        </p>
      </section>
      <DataSourceStatus
        apiBaseUrl={peopleResult.apiBaseUrl}
        backendStatus={peopleResult.backendStatus}
        sourceMode={peopleResult.sourceMode}
      />
      <PersonTable people={people} />
    </>
  );
}
