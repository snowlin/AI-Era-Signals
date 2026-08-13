"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";

import { DataSourceStatus } from "@/components/DataSourceStatus";
import { Pagination } from "@/components/Pagination";
import { ResonanceReviewPanel } from "@/components/ResonanceReviewPanel";
import { ViewpointCard } from "@/components/ViewpointCard";
import {
  adminReviewViewpointCard,
  batchAutoReviewCards,
  getAdminReviewQueueWithMeta,
  getCurrentUser,
  regenerateViewpointCard,
  type AdminReviewStatus,
  type DataSourceMeta,
  type ReviewStatus
} from "@/lib/api";
import { signalKindOptions } from "@/lib/signal-kind";
import { sourceDomainFromUrl } from "@/lib/source-domain";
import type { User, ViewpointCard as ViewpointCardType } from "@/lib/types";

const emptyMeta: DataSourceMeta = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
  backendStatus: "ok",
  sourceMode: "backend"
};

function statusLabel(status: AdminReviewStatus): string {
  if (status === "approved") {
    return "已通过";
  }
  if (status === "rejected") {
    return "已拒绝";
  }
  if (status === "pending") {
    return "待审核";
  }
  return "全部状态";
}

function AdminReviewControls({
  card,
  token,
  onReviewed
}: {
  card: ViewpointCardType;
  token: string;
  onReviewed: (cardId: number) => void;
}) {
  const [note, setNote] = useState(card.review_note);
  const [pendingStatus, setPendingStatus] = useState<ReviewStatus | null>(null);
  const [error, setError] = useState("");

  async function submitReview(reviewStatus: ReviewStatus) {
    setError("");
    setPendingStatus(reviewStatus);
    try {
      await adminReviewViewpointCard(token, card.id, reviewStatus, note);
      onReviewed(card.id);
    } catch {
      setError("审核提交失败，请确认管理员权限和后端服务状态。");
    } finally {
      setPendingStatus(null);
    }
  }

  return (
    <section className="review-actions" aria-label="管理员审核操作">
      <label className="review-note-field">
        <span>审核备注</span>
        <textarea
          value={note}
          onChange={(event) => setNote(event.target.value)}
          placeholder="记录来源核对结果、拒绝原因或需要继续观察的问题。"
          rows={3}
        />
      </label>
      {error ? (
        <p className="review-error" role="alert">
          {error}
        </p>
      ) : null}
      <div className="review-action-row">
        <button
          className="source-check-action"
          disabled={pendingStatus !== null}
          onClick={() => submitReview("pending")}
          type="button"
          title="保存备注并保留在待审核队列"
        >
          {pendingStatus === "pending" ? "提交中..." : "暂存待审"}
        </button>
        <button
          disabled={pendingStatus !== null}
          onClick={() => submitReview("approved")}
          type="button"
          value="approved"
        >
          {pendingStatus === "approved" ? "提交中..." : "通过"}
        </button>
        <button
          className="delete-action-btn"
          disabled={pendingStatus !== null}
          onClick={() => submitReview("rejected")}
          type="button"
        >
          {pendingStatus === "rejected" ? "提交中..." : "拒绝"}
        </button>
      </div>
    </section>
  );
}

export function AdminReviewQueueClient() {
  const [token, setToken] = useState("");
  const [user, setUser] = useState<User | null>(null);
  const [cards, setCards] = useState<ViewpointCardType[]>([]);
  const [dataSource, setDataSource] = useState<DataSourceMeta>(emptyMeta);
  const [isLoading, setIsLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [signalKind, setSignalKind] = useState("");
  const [reviewStatus, setReviewStatus] = useState<AdminReviewStatus>("pending");
  const [platform, setPlatform] = useState("");
  const [page, setPage] = useState(1);
  const [isBatchRunning, setIsBatchRunning] = useState(false);
  const [batchMessage, setBatchMessage] = useState("");
  const [batchSizeLimit, setBatchSizeLimit] = useState<number | "all">(50);
  const [batchStats, setBatchStats] = useState<{
    processed: number;
    auto_approved: number;
    auto_rejected: number;
    requires_human: number;
  } | null>(null);
  const stopLoopRef = useRef(false);

  const PAGE_SIZE = 20;

  useEffect(() => {
    setPage(1);
  }, [query, reviewStatus, signalKind, platform]);

  useEffect(() => {
    async function loadAdminReviewQueue() {
      const savedToken = localStorage.getItem("ai_signals_token") ?? "";
      setToken(savedToken);
      if (!savedToken) {
        setIsLoading(false);
        return;
      }
      const currentUser = await getCurrentUser(savedToken);
      setUser(currentUser);
      if (!currentUser?.is_admin) {
        setIsLoading(false);
        return;
      }
      const result = await getAdminReviewQueueWithMeta(savedToken, {
        q: query,
        signal_kind: signalKind as ViewpointCardType["signal_kind"] | "",
        review_status: reviewStatus
      });
      setCards(result.data);
      setDataSource(result);
      setIsLoading(false);
    }

    loadAdminReviewQueue();
  }, [query, reviewStatus, signalKind]);

  async function handleBatchAutoReview() {
    if (!token || isBatchRunning) return;
    setIsBatchRunning(true);
    setBatchMessage("");
    stopLoopRef.current = false;

    let cumulative = { processed: 0, auto_approved: 0, auto_rejected: 0, requires_human: 0 };
    const chunkSize = typeof batchSizeLimit === "number" ? batchSizeLimit : 50;

    try {
      while (!stopLoopRef.current) {
        const res = await batchAutoReviewCards(token, chunkSize, 0.7);
        if (res.processed === 0) {
          if (cumulative.processed === 0) {
            setBatchMessage("目前无待审核卡片。");
          }
          break;
        }

        cumulative = {
          processed: cumulative.processed + res.processed,
          auto_approved: cumulative.auto_approved + res.auto_approved,
          auto_rejected: cumulative.auto_rejected + res.auto_rejected,
          requires_human: cumulative.requires_human + res.requires_human
        };
        setBatchStats(cumulative);

        const queueResult = await getAdminReviewQueueWithMeta(token, {
          q: query,
          signal_kind: signalKind as ViewpointCardType["signal_kind"] | "",
          review_status: reviewStatus
        });
        setCards(queueResult.data);
        setPage(1);

        if (batchSizeLimit !== "all" || (res.auto_approved === 0 && res.auto_rejected === 0) || res.processed < chunkSize) {
          if (batchSizeLimit === "all" && res.auto_approved === 0 && res.auto_rejected === 0) {
            setBatchMessage(
              `AI 重新分析完成。待审池中剩余的卡片皆需人工复核。本次累计自动通过 ${cumulative.auto_approved} 条，自动下架 ${cumulative.auto_rejected} 条，留存 ${cumulative.requires_human} 条待复核。`
            );
          } else {
            setBatchMessage(
              `批量 AI 重新分析完成：自动通过 ${cumulative.auto_approved} 条，自动下架 ${cumulative.auto_rejected} 条，留存 ${cumulative.requires_human} 条待人工复核。`
            );
          }
          break;
        }
      }
    } catch (err: unknown) {
      setBatchMessage(err instanceof Error ? err.message : "批量 AI 重新分析请求失败");
    } finally {
      setIsBatchRunning(false);
    }
  }

  function handleStopBatchLoop() {
    stopLoopRef.current = true;
    setBatchMessage("正在安全中断后续批量批次...");
  }

  const platforms = useMemo(
    () => Array.from(new Set(cards.map((card) => sourceDomainFromUrl(card.source_url)))).filter(Boolean).sort(),
    [cards]
  );

  const filteredCards = platform
    ? cards.filter((card) => sourceDomainFromUrl(card.source_url) === platform)
    : cards;

  const totalPages = Math.ceil(filteredCards.length / PAGE_SIZE);
  const paginatedCards = useMemo(() => {
    const start = (page - 1) * PAGE_SIZE;
    return filteredCards.slice(start, start + PAGE_SIZE);
  }, [filteredCards, page]);

  function removeReviewedCard(cardId: number) {
    setCards((currentCards) => currentCards.filter((card) => card.id !== cardId));
  }

  function updateCard(updatedCard: ViewpointCardType) {
    setCards((currentCards) =>
      currentCards.map((card) => (card.id === updatedCard.id ? updatedCard : card))
    );
  }

  if (isLoading) {
    return <p className="empty-state">正在检查管理员权限并加载后台审核队列...</p>;
  }

  if (!token) {
    return (
      <section className="empty-state">
        <h2>请先登录管理员账号。</h2>
        <p>后台审核队列包含未发布候选信号，不能在未登录状态下展示。</p>
      </section>
    );
  }

  if (!user?.is_admin) {
    return (
      <section className="empty-state">
        <h2>普通用户无权访问后台管理。</h2>
        <p>个人用户可以进入候选信号收件箱，把有共鸣的内容保存到自己的知识库。</p>
      </section>
    );
  }

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">后台审核队列 (Admin Review)</p>
          <h1>审核候选信号，决定是否进入公开精选。</h1>
        </div>
        <p>
          先核对来源、证据摘录和人物归因，再决定通过、拒绝或暂存待审。
          <Link href="/admin"> 返回管理员后台</Link>
        </p>
      </section>

      <DataSourceStatus
        apiBaseUrl={dataSource.apiBaseUrl}
        backendStatus={dataSource.backendStatus}
        sourceMode={dataSource.sourceMode}
      />

      <section style={{ margin: "16px 0", display: "flex", flexDirection: "column", gap: "12px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "14px", flexWrap: "wrap" }}>
          <label style={{ fontSize: "0.86rem", fontWeight: 700, color: "var(--ink)", display: "inline-flex", alignItems: "center", gap: "6px" }}>
            <span>单次批处理规模:</span>
            <select
              value={batchSizeLimit}
              disabled={isBatchRunning}
              onChange={(e) => {
                const val = e.target.value;
                setBatchSizeLimit(val === "all" ? "all" : parseInt(val, 10));
              }}
              style={{
                padding: "8px 12px",
                borderRadius: "var(--radius-sm)",
                border: "1px solid var(--line)",
                backgroundColor: "var(--panel)",
                color: "var(--ink)",
                fontWeight: 600
              }}
            >
              <option value={20}>20 条/次</option>
              <option value={50}>50 条/次</option>
              <option value={100}>100 条/次</option>
              <option value="all">🚀 连续处理全部 (Loop All)</option>
            </select>
          </label>

          <button
            type="button"
            disabled={isBatchRunning}
            onClick={handleBatchAutoReview}
            style={{
              padding: "10px 18px",
              backgroundColor: "var(--accent-strong)",
              color: "#ffffff",
              border: "none",
              borderRadius: "var(--radius-sm)",
              fontWeight: 700,
              cursor: isBatchRunning ? "not-allowed" : "pointer",
              boxShadow: "var(--shadow-sm)",
              display: "inline-flex",
              alignItems: "center",
              gap: "8px",
              fontSize: "0.9rem"
            }}
          >
            🤖 {isBatchRunning ? "AI 重新分析中..." : "一键 AI 重新分析并分流"}
          </button>

          {isBatchRunning && (
            <button
              type="button"
              onClick={handleStopBatchLoop}
              style={{
                padding: "10px 16px",
                backgroundColor: "var(--red-light)",
                color: "var(--red)",
                border: "1px solid rgba(184, 67, 49, 0.3)",
                borderRadius: "var(--radius-sm)",
                fontWeight: 700,
                cursor: "pointer",
                fontSize: "0.88rem"
              }}
            >
              ⏹️ 停止处理
            </button>
          )}
        </div>

        {batchMessage && (
          <div
            style={{
              padding: "10px 14px",
              backgroundColor: "var(--panel)",
              border: "1px solid var(--accent)",
              borderRadius: "var(--radius-sm)",
              color: "var(--accent-strong)",
              fontSize: "0.88rem",
              fontWeight: 600
            }}
          >
            ✨ {batchMessage}
          </div>
        )}

        {batchStats && (
          <div className="batch-stats-dashboard" aria-label="AI 批量重新分析统计数据">
            <div className="stat-badge-item badge-total">
              <span className="stat-badge-label">📦 累计分析总数</span>
              <span className="stat-badge-value">{batchStats.processed}</span>
            </div>
            <div className="stat-badge-item badge-approved">
              <span className="stat-badge-label">🟩 自动通过上架</span>
              <span className="stat-badge-value">{batchStats.auto_approved}</span>
            </div>
            <div className="stat-badge-item badge-rejected">
              <span className="stat-badge-label">🔴 自动下架过滤</span>
              <span className="stat-badge-value">{batchStats.auto_rejected}</span>
            </div>
            <div className="stat-badge-item badge-human">
              <span className="stat-badge-label">🟡 留存需人工复核</span>
              <span className="stat-badge-value">{batchStats.requires_human}</span>
            </div>
          </div>
        )}
      </section>

      <section className="review-filter-bar" aria-label="后台审核筛选器">
        <label>
          <span>关键词</span>
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="搜索标题、证据、人物或来源..."
          />
        </label>
        <label>
          <span>审核状态</span>
          <select value={reviewStatus} onChange={(event) => setReviewStatus(event.target.value as AdminReviewStatus)}>
            <option value="pending">待审核</option>
            <option value="approved">已通过</option>
            <option value="rejected">已拒绝</option>
            <option value="">全部状态</option>
          </select>
        </label>
        <label>
          <span>信号类型</span>
          <select value={signalKind} onChange={(event) => setSignalKind(event.target.value)}>
            <option value="">全部信号</option>
            {signalKindOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>来源分类</span>
          <select value={platform} onChange={(event) => setPlatform(event.target.value)}>
            <option value="">全部来源 ({cards.length})</option>
            {platforms.map((domain) => (
              <option key={domain} value={domain}>
                {domain}
              </option>
            ))}
          </select>
        </label>
        <p className="review-filter-count">
          {statusLabel(reviewStatus)}：{filteredCards.length}
        </p>
      </section>

      <section className="stack">
        {paginatedCards.length > 0 ? (
          paginatedCards.map((card) => (
            <div className="review-signal-card" key={card.id}>
              <section className="review-source-section" aria-label="Source signal">
                <ViewpointCard card={card} variant="adminReview" />
              </section>
              <section className="review-judgment-section" aria-label="AI model judgment">
                <ResonanceReviewPanel
                  card={card}
                  onRegenerate={async () => {
                    const updatedCard = await regenerateViewpointCard(card.id, "", token);
                    if (updatedCard) {
                      updateCard(updatedCard);
                    }
                  }}
                />
              </section>
              <AdminReviewControls card={card} token={token} onReviewed={removeReviewedCard} />
            </div>
          ))
        ) : (
          <p className="empty-state">后台审核队列中暂无符合当前筛选条件的信号卡片。</p>
        )}
      </section>

      <Pagination
        currentPage={page}
        totalPages={totalPages}
        totalItems={filteredCards.length}
        pageSize={PAGE_SIZE}
        onPageChange={setPage}
      />
    </>
  );
}
