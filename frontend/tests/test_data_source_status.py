from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "src" / "lib" / "api.ts"
DIMENSION_SCORING = ROOT / "src" / "lib" / "dimension-scoring.ts"
STORE = ROOT / "src" / "lib" / "store.tsx"
LAYOUT = ROOT / "src" / "app" / "layout.tsx"
STATUS_COMPONENT = ROOT / "src" / "components" / "DataSourceStatus.tsx"
HOME_PAGE = ROOT / "src" / "app" / "page.tsx"
SIGNALS_PAGE = ROOT / "src" / "app" / "signals" / "page.tsx"
PEOPLE_PAGE = ROOT / "src" / "app" / "people" / "page.tsx"
REVIEW_PAGE = ROOT / "src" / "app" / "review" / "page.tsx"
REVIEW_QUEUE_CLIENT = ROOT / "src" / "components" / "ReviewQueueClient.tsx"
DAILY_PAGE = ROOT / "src" / "app" / "reports" / "daily" / "page.tsx"
DAILY_CLIENT = ROOT / "src" / "components" / "PersonalDailyReportClient.tsx"
CSS = ROOT / "src" / "app" / "globals.css"


def test_api_exposes_data_source_metadata_contract():
    source = API.read_text()
    assert 'sourceMode: "backend" | "fallback"' in source
    assert 'backendStatus: "ok" | "unreachable" | "error"' in source
    assert "fetchJsonWithMeta" in source
    assert "normalizeViewpointCard" in source
    assert "normalizeViewpointCards" in source
    assert 'sourceMode: "backend"' in source
    assert 'sourceMode: "fallback"' in source
    assert "getViewpointsWithMeta" in source
    assert "getDailyReportWithMeta" in source


def test_api_normalizes_legacy_viewpoint_card_fields():
    source = API.read_text()
    scoring_source = DIMENSION_SCORING.read_text()
    assert "function normalizeRecord(value: unknown): Record<string, never> | Record<string, unknown>" in source
    assert 'import { normalizeDimensionScore } from "./dimension-scoring";' in source
    assert "score: normalizeDimensionScore(dimension.score, judgment)" in source
    assert "function scoreFromDimensionJudgment(judgment: string): number | null" in scoring_source
    assert "export function normalizeDimensionScore(value: unknown, judgment: string): number" in scoring_source
    assert "scoreFromDimensionJudgment(judgment)" in scoring_source
    assert "score >= OVERCONFIDENT_SCORE_THRESHOLD" in scoring_source
    assert "return 0.9;" in scoring_source
    assert "return 0.78;" in scoring_source
    assert "return 0.62;" in scoring_source
    assert "return 0.35;" in scoring_source
    assert "five_dimension_judgment: normalizeFiveDimensionJudgment(card.five_dimension_judgment)" in source
    assert "next_actions: normalizeNextActions(card.next_actions)" in source
    assert "essence_analysis: normalizeEssenceAnalysis(card.essence_analysis)" in source
    assert "knowledge_deposit_value: normalizeKnowledgeDepositValue(card.knowledge_deposit_value)" in source
    assert "function normalizeSignalKind" in source
    assert "signal_kind: normalizeSignalKind(card.signal_kind)" in source
    assert "payload.viewpoint_card ? normalizeViewpointCard(payload.viewpoint_card) : null" in source
    assert "normalizeViewpointCard(body.viewpoint_card)" in source


def test_lightweight_app_store_tracks_only_ui_metadata():
    source = STORE.read_text()
    assert '"use client";' in source
    assert "export type AppState" in source
    assert "dataSource: DataSourceMeta" in source
    assert "reviewSubmittingIds: number[]" in source
    assert "reviewError: string | null" in source
    assert "globalNotice: string | null" in source
    assert "useReducer(appStoreReducer" in source
    assert "export function useAppStore()" in source
    assert "export function useAppDispatch()" in source
    assert "ViewpointCard[]" not in source
    assert "Person[]" not in source
    assert "DailyReport" not in source


def test_layout_wraps_pages_with_app_store_provider():
    source = LAYOUT.read_text()
    assert 'import { AppStoreProvider } from "@/lib/store";' in source
    assert "<AppStoreProvider>" in source
    assert "</AppStoreProvider>" in source


def test_data_source_status_bridges_page_meta_into_store():
    source = STATUS_COMPONENT.read_text()
    assert '"use client";' in source
    assert 'import { useAppDispatch, useAppStore } from "@/lib/store";' in source
    assert "function isDataSourceDebugEnabled()" in source
    assert 'process.env.NEXT_PUBLIC_DEBUG_DATA_SOURCE === "true"' in source
    assert 'process.env.NEXT_PUBLIC_DEBUG === "true"' in source
    assert "useEffect(" in source
    assert 'type: "dataSourceUpdated"' in source
    assert "if (!isDataSourceDebugEnabled())" in source
    assert "return null;" in source
    assert "data-source-status" in source
    assert "Backend" in source
    assert "Source" in source


def test_key_pages_render_data_source_status():
    signals_source = SIGNALS_PAGE.read_text()
    daily_source = DAILY_PAGE.read_text()
    daily_client_source = DAILY_CLIENT.read_text()
    assert 'import { DataSourceStatus } from "@/components/DataSourceStatus";' in signals_source
    assert "<DataSourceStatus" in signals_source
    assert "<PersonalDailyReportClient />" in daily_source
    assert 'import { DataSourceStatus } from "@/components/DataSourceStatus";' in daily_client_source
    assert "<DataSourceStatus" in daily_client_source


def test_people_and_review_pages_render_data_source_status():
    people_source = PEOPLE_PAGE.read_text()
    review_source = REVIEW_PAGE.read_text()
    review_client_source = REVIEW_QUEUE_CLIENT.read_text()
    assert 'import { DataSourceStatus } from "@/components/DataSourceStatus";' in people_source
    assert "getPeopleWithMeta()" in people_source
    assert "<DataSourceStatus" in people_source
    assert "<ReviewQueueClient />" in review_source
    assert 'import { DataSourceStatus } from "@/components/DataSourceStatus";' in review_client_source
    assert "getReviewQueueWithMeta(savedToken)" in review_client_source
    assert "<DataSourceStatus" in review_client_source


def test_data_source_status_has_visible_fallback_style():
    source = CSS.read_text()
    assert ".data-source-status" in source
    assert ".source-fallback" in source
    assert "--red" in source
