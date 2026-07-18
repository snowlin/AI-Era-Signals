import { ViewpointCard } from "@/components/ViewpointCard";
import { getDailyReport } from "@/lib/api";

export default async function DailyReportPage() {
  const report = await getDailyReport();

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Daily report</p>
          <h1>{report.headline}</h1>
        </div>
        <p>Generated at {new Date(report.generated_at).toLocaleString()} from today's approved signal cards.</p>
      </section>
      <section className="stack">
        {report.top_cards.map((card) => (
          <ViewpointCard key={card.id} card={card} />
        ))}
      </section>
    </>
  );
}
