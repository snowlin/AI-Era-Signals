import { revalidatePath } from "next/cache";

import { DataSourceStatus } from "@/components/DataSourceStatus";
import { ResonanceReviewPanel } from "@/components/ResonanceReviewPanel";
import { ReviewActions } from "@/components/ReviewActions";
import type { ReviewActionState } from "@/components/ReviewActions";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getReviewQueueWithMeta, reviewViewpointCard } from "@/lib/api";
import type { ReviewStatus } from "@/lib/api";

async function reviewAction(_previousState: ReviewActionState, formData: FormData): Promise<ReviewActionState> {
  "use server";

  const viewpointId = Number(formData.get("viewpoint_id"));
  const reviewStatus = formData.get("review_status") as ReviewStatus;
  const reviewNote = String(formData.get("review_note") ?? "");
  try {
    await reviewViewpointCard(viewpointId, reviewStatus, reviewNote);
    revalidatePath("/review");
    revalidatePath("/");
    revalidatePath("/reports/daily");
    return {
      status: "success",
      message: null,
      viewpointId
    };
  } catch (error) {
    return {
      status: "error",
      message: error instanceof Error ? error.message : "Review request failed.",
      viewpointId
    };
  }
}

export default async function ReviewPage() {
  const cardsResult = await getReviewQueueWithMeta();
  const cards = cardsResult.data;

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Resonance review</p>
          <h1>共鸣筛选，而不是冷冰冰审批。</h1>
        </div>
        <p>
          Check whether a signal is reliable, personally resonant, and useful enough
          to enter your AI-ROS.
        </p>
      </section>
      <DataSourceStatus
        apiBaseUrl={cardsResult.apiBaseUrl}
        backendStatus={cardsResult.backendStatus}
        sourceMode={cardsResult.sourceMode}
      />
      <section className="stack">
        {cards.map((card) => (
          <div className="review-signal-card" key={card.id}>
            <section className="review-source-section" aria-label="Source signal">
              <ViewpointCard card={card} variant="review" />
            </section>
            <section className="review-judgment-section" aria-label="AI-ROS judgment">
              <ResonanceReviewPanel card={card} />
            </section>
            <ReviewActions
              action={reviewAction}
              reviewNote={card.review_note}
              sourceUrl={card.source_url}
              viewpointId={card.id}
            />
          </div>
        ))}
      </section>
    </>
  );
}
