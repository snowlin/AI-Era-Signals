from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "src" / "lib" / "api.ts"
REVIEW_PAGE = ROOT / "src" / "app" / "review" / "page.tsx"
REVIEW_ACTIONS = ROOT / "src" / "components" / "ReviewActions.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_api_exposes_review_write_helper():
    source = API.read_text()
    assert 'export type ReviewStatus = "approved" | "pending" | "rejected";' in source
    assert "export async function reviewViewpointCard(" in source
    assert "export async function getReviewQueueWithMeta()" in source
    assert 'method: "POST"' in source
    assert "JSON.stringify({ review_status: reviewStatus, review_note: reviewNote })" in source
    assert "const payload = (await response.json()) as { viewpoint_card: ViewpointCard };" in source
    assert "return normalizeViewpointCard(payload.viewpoint_card);" in source


def test_review_page_posts_approve_and_reject_actions():
    source = REVIEW_PAGE.read_text()
    assert 'import { revalidatePath } from "next/cache";' in source
    assert 'import { ReviewActions } from "@/components/ReviewActions";' in source
    assert 'import { getReviewQueueWithMeta, reviewViewpointCard } from "@/lib/api";' in source
    assert 'async function reviewAction(_previousState: ReviewActionState, formData: FormData)' in source
    assert '"use server";' in source
    assert 'const reviewNote = String(formData.get("review_note") ?? "");' in source
    assert 'await reviewViewpointCard(viewpointId, reviewStatus, reviewNote);' in source
    assert 'revalidatePath("/review");' in source
    assert 'revalidatePath("/");' in source
    assert 'revalidatePath("/reports/daily");' in source
    assert "<ReviewActions" in source
    assert "action={reviewAction}" in source
    assert "viewpointId={card.id}" in source
    assert "sourceUrl={card.source_url}" in source
    assert "<form action={reviewAction}" not in source


def test_review_actions_component_tracks_loading_and_errors():
    source = REVIEW_ACTIONS.read_text()
    assert '"use client";' in source
    assert 'import { useActionState, useEffect, useState } from "react";' in source
    assert 'import { useAppDispatch, useAppStore } from "@/lib/store";' in source
    assert "export type ReviewActionState" in source
    assert "useActionState(action, initialReviewActionState)" in source
    assert 'type: "reviewSubmissionStarted"' in source
    assert 'type: "reviewSubmissionFinished"' in source
    assert 'type: "reviewSubmissionFailed"' in source
    assert 'role="alert"' in source
    assert "Approving..." in source
    assert "Keeping for check..." in source
    assert "Skipping..." in source
    assert "Approve signal" in source
    assert "Save to AI-ROS" not in source
    assert "Keep for source check" in source
    assert "Skip" in source
    assert 'name="review_note"' in source
    assert "审核备注" in source
    assert "写下你为什么通过" in source
    assert "disabled={isSubmitting}" in source
    assert 'name="viewpoint_id"' in source
    assert 'name="review_status"' in source
    assert 'value="approved"' in source
    assert 'value="pending"' in source
    assert 'value="rejected"' in source
    assert "sourceUrl" in source


def test_review_action_buttons_look_clickable():
    source = CSS.read_text()
    assert ".review-actions button" in source
    assert "cursor: pointer" in source
    assert '.review-actions button[value="approved"]' in source
    assert "background: var(--accent-strong)" in source
    assert '.review-actions button[value="rejected"]' in source
    assert "color: var(--red)" in source
    assert ".review-note-field" in source
    assert ".review-note-field textarea" in source
    assert ".source-check-action" in source
    assert ".review-actions button:not(:disabled):hover" in source
    assert ".review-actions button:focus-visible" in source
