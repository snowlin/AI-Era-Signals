import { PersonTable } from "@/components/PersonTable";
import { getPeople } from "@/lib/api";

export default async function PeoplePage() {
  const people = await getPeople();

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
      <PersonTable people={people} />
    </>
  );
}
