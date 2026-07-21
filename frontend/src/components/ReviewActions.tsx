"use client";

import { useActionState, useEffect, useState } from "react";
import type { ReviewStatus } from "@/lib/api";
import { useAppDispatch, useAppStore } from "@/lib/store";

export type ReviewActionState = {
  status: "idle" | "success" | "error";
  message: string | null;
  viewpointId: number | null;
};

type ReviewActionsProps = {
  action: (previousState: ReviewActionState, formData: FormData) => Promise<ReviewActionState>;
  sourceUrl: string;
  viewpointId: number;
};

export const initialReviewActionState: ReviewActionState = {
  status: "idle",
  message: null,
  viewpointId: null
};

export function ReviewActions({ action, sourceUrl, viewpointId }: ReviewActionsProps) {
  const [pendingStatus, setPendingStatus] = useState<ReviewStatus | null>(null);
  const [state, formAction, isPending] = useActionState(action, initialReviewActionState);
  const appState = useAppStore();
  const dispatch = useAppDispatch();
  const isSubmitting = isPending || appState.reviewSubmittingIds.includes(viewpointId);
  const errorMessage = state.status === "error" && state.viewpointId === viewpointId ? state.message : null;

  useEffect(() => {
    if (isPending) {
      dispatch({ type: "reviewSubmissionStarted", payload: viewpointId });
      return;
    }
    dispatch({ type: "reviewSubmissionFinished", payload: viewpointId });
    setPendingStatus(null);
  }, [dispatch, isPending, viewpointId]);

  useEffect(() => {
    if (errorMessage) {
      dispatch({ type: "reviewSubmissionFailed", payload: errorMessage });
    }
  }, [dispatch, errorMessage]);

  return (
    <form action={formAction} className="review-actions">
      <input name="viewpoint_id" type="hidden" value={viewpointId} />
      {errorMessage ? (
        <p className="review-error" role="alert">
          {errorMessage}
        </p>
      ) : null}
      <button
        disabled={isSubmitting}
        name="review_status"
        onClick={() => setPendingStatus("approved")}
        type="submit"
        value="approved"
      >
        {isSubmitting && pendingStatus === "approved" ? "Approving..." : "Approve signal"}
      </button>
      <a className="source-check-action" href={sourceUrl} target="_blank" rel="noreferrer">
        Needs source check
      </a>
      <button
        disabled={isSubmitting}
        name="review_status"
        onClick={() => setPendingStatus("rejected")}
        type="submit"
        value="rejected"
      >
        {isSubmitting && pendingStatus === "rejected" ? "Skipping..." : "Skip"}
      </button>
    </form>
  );
}
