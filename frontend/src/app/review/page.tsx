import { ViewpointCard } from "@/components/ViewpointCard";
import { getReviewQueue } from "@/lib/api";

export default async function ReviewPage() {
  const cards = await getReviewQueue();

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Human review</p>
          <h1>Low-confidence cards wait here.</h1>
        </div>
        <p>
          Uncertain attribution and low-confidence extraction should be checked before
          reaching the main signal feed.
        </p>
      </section>
      <section className="stack">
        {cards.map((card) => (
          <div className="review-frame" key={card.id}>
            <ViewpointCard card={card} />
            <div className="review-actions">
              <button disabled>Approve</button>
              <button disabled>Reject</button>
            </div>
          </div>
        ))}
      </section>
    </>
  );
}
