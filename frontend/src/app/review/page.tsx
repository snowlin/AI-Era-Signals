import { ReviewQueueClient } from "@/components/ReviewQueueClient";

export default function ReviewPage() {
  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Candidate Inbox</p>
          <h1>候选信号收件箱</h1>
        </div>
        <p>挑选值得保存的 AI 信号。</p>
      </section>
      <ReviewQueueClient />
    </>
  );
}
