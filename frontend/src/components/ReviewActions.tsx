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
  reviewNote: string;
  viewpointId: number;
};

export const initialReviewActionState: ReviewActionState = {
  status: "idle",
  message: null,
  viewpointId: null
};

export function ReviewActions({ action, sourceUrl, reviewNote, viewpointId }: ReviewActionsProps) {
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
      <label className="review-note-field">
        <span>审核备注</span>
        <textarea
          defaultValue={reviewNote}
          disabled={isSubmitting}
          name="review_note"
          placeholder="写下你为什么保存、为什么需要核对来源、或为什么跳过。"
          rows={3}
        />
      </label>
      {errorMessage ? (
        <p className="review-error" role="alert">
          {errorMessage}
        </p>
      ) : null}
      <div className="review-action-row">
        <button
          disabled={isSubmitting}
          name="review_status"
          onClick={() => setPendingStatus("approved")}
          type="submit"
          value="approved"
        >
          {isSubmitting && pendingStatus === "approved" ? "Approving..." : "Approve signal"}
        </button>
        <button
          className="source-check-action"
          disabled={isSubmitting}
          name="review_status"
          onClick={() => setPendingStatus("pending")}
          type="submit"
          value="pending"
        >
          {isSubmitting && pendingStatus === "pending" ? "Saving note..." : "Needs source check"}
        </button>
        <button
          disabled={isSubmitting}
          name="review_status"
          onClick={() => setPendingStatus("rejected")}
          type="submit"
          value="rejected"
        >
          {isSubmitting && pendingStatus === "rejected" ? "Skipping..." : "Skip"}
        </button>
        <a className="source-open-action" href={sourceUrl} target="_blank" rel="noreferrer">
          Open source
        </a>
      </div>
    </form>
  );
}
