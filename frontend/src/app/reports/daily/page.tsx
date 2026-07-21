import { DataSourceStatus } from "@/components/DataSourceStatus";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getDailyReportWithMeta } from "@/lib/api";

export default async function DailyReportPage() {
  const reportResult = await getDailyReportWithMeta();
  const report = reportResult.data;

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Daily report</p>
          <h1>{report.headline}</h1>
        </div>
        <p>Generated at {new Date(report.generated_at).toLocaleString()} from today's approved signal cards.</p>
      </section>
      <DataSourceStatus
        apiBaseUrl={reportResult.apiBaseUrl}
        backendStatus={reportResult.backendStatus}
        sourceMode={reportResult.sourceMode}
      />
      <section className="stack">
        {report.top_cards.map((card) => (
          <ViewpointCard key={card.id} card={card} />
        ))}
      </section>
    </>
  );
}
