import Link from "next/link";
import { DataSourceStatus } from "@/components/DataSourceStatus";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getDailyReportWithMeta, getReviewQueueWithMeta } from "@/lib/api";

export default async function DailyReportPage() {
  const [reportResult, reviewQueueResult] = await Promise.all([
    getDailyReportWithMeta(),
    getReviewQueueWithMeta()
  ]);
  const report = reportResult.data;
  const pendingCount = reviewQueueResult.data.length;

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Daily Report · 每日精选简报</p>
          <h1>{report.headline}</h1>
        </div>
        <p suppressHydrationWarning>
          汇总已审核的最新 AI 观点与趋势信号。生成时间: {new Date(report.generated_at).toLocaleString("zh-CN")}。
          {pendingCount > 0 ? (
            <span>
              {" "}目前有 <strong>{pendingCount}</strong> 条待审核候选信号，可前往 <Link href="/review" style={{ textDecoration: "underline" }}>Review 队列</Link> 审核。
            </span>
          ) : null}
        </p>
      </section>
      <DataSourceStatus
        apiBaseUrl={reportResult.apiBaseUrl}
        backendStatus={reportResult.backendStatus}
        sourceMode={reportResult.sourceMode}
      />
      <section className="stack">
        {report.top_cards.length > 0 ? (
          report.top_cards.map((card) => <ViewpointCard key={card.id} card={card} />)
        ) : (
          <p className="empty-state">
            暂无已审核的观点卡片。请前往 <Link href="/review">Review 队列</Link> 审核并批准最新抓取的动态信号。
          </p>
        )}
      </section>
    </>
  );
}
