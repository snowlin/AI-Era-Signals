"use client";

import { useEffect, useMemo, useState } from "react";

import { DataSourceStatus } from "@/components/DataSourceStatus";
import { Pagination } from "@/components/Pagination";
import { PersonalKnowledgeActions } from "@/components/PersonalKnowledgeActions";
import { ResonanceReviewPanel } from "@/components/ResonanceReviewPanel";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getReviewQueueWithMeta } from "@/lib/api";
import { inferIndustryCategory, industryOptions } from "@/lib/industry";
import { signalKindOptions } from "@/lib/signal-kind";
import { sourceDomainFromUrl } from "@/lib/source-domain";
import type { DataSourceMeta } from "@/lib/api";
import type { ViewpointCard as ViewpointCardType } from "@/lib/types";

const emptyMeta: DataSourceMeta = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
  backendStatus: "ok",
  sourceMode: "backend"
};

export function ReviewQueueClient() {
  const [token, setToken] = useState("");
  const [cards, setCards] = useState<ViewpointCardType[]>([]);
  const [dataSource, setDataSource] = useState<DataSourceMeta>(emptyMeta);
  const [isLoading, setIsLoading] = useState(true);
  const [industry, setIndustry] = useState("");
  const [signalKind, setSignalKind] = useState("");
  const [platform, setPlatform] = useState("");
  const [page, setPage] = useState(1);

  const PAGE_SIZE = 15;

  useEffect(() => {
    setPage(1);
  }, [industry, signalKind, platform]);

  useEffect(() => {
    const savedToken = localStorage.getItem("ai_signals_token") ?? "";
    setToken(savedToken);
    if (!savedToken) {
      setIsLoading(false);
      return;
    }
    getReviewQueueWithMeta(savedToken).then((result) => {
      setCards(result.data);
      setDataSource(result);
      setIsLoading(false);
    });
  }, []);

  const platforms = useMemo(
    () => Array.from(new Set(cards.map((card) => sourceDomainFromUrl(card.source_url)))).filter(Boolean).sort(),
    [cards]
  );

  const filteredCards = cards.filter((card) => {
    const matchesIndustry = industry ? inferIndustryCategory(card).value === industry : true;
    const matchesSignalKind = signalKind ? card.signal_kind === signalKind : true;
    const matchesPlatform = platform ? sourceDomainFromUrl(card.source_url) === platform : true;
    return matchesIndustry && matchesSignalKind && matchesPlatform;
  });

  const totalPages = Math.ceil(filteredCards.length / PAGE_SIZE);
  const paginatedCards = useMemo(() => {
    const start = (page - 1) * PAGE_SIZE;
    return filteredCards.slice(start, start + PAGE_SIZE);
  }, [filteredCards, page]);

  function removeSavedCard(cardId: number) {
    setCards((currentCards) => currentCards.filter((card) => card.id !== cardId));
  }

  function updateRegeneratedCard(updatedCard: ViewpointCardType) {
    setCards((currentCards) => currentCards.map((card) => (card.id === updatedCard.id ? updatedCard : card)));
  }

  if (isLoading) {
    return <p className="empty-state">正在检查登录状态并加载你的待筛选候选信号...</p>;
  }

  if (!token) {
    return (
      <section className="empty-state" aria-label="Login required">
        <h2>请先登录后再查看候选信号收件箱。</h2>
        <p>候选信号包含未核对来源和个人知识库操作，不能在未登录状态下公开展示。</p>
      </section>
    );
  }

  return (
    <>
      <DataSourceStatus
        apiBaseUrl={dataSource.apiBaseUrl}
        backendStatus={dataSource.backendStatus}
        sourceMode={dataSource.sourceMode}
      />
      <section className="review-filter-bar" aria-label="候选信号收件箱筛选器">
        <label>
          <span>行业分类</span>
          <select value={industry} onChange={(event) => setIndustry(event.target.value)}>
            <option value="">全部行业 ({cards.length})</option>
            {industryOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label} ({cards.filter((card) => inferIndustryCategory(card).value === option.value).length})
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>信号类型</span>
          <select value={signalKind} onChange={(event) => setSignalKind(event.target.value)}>
            <option value="">全部信号 ({cards.length})</option>
            {signalKindOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label} ({cards.filter((card) => card.signal_kind === option.value).length})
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
                {domain} ({cards.filter((card) => sourceDomainFromUrl(card.source_url) === domain).length})
              </option>
            ))}
          </select>
        </label>
      </section>
      <section className="stack">
        {paginatedCards.length > 0 ? (
          paginatedCards.map((card) => (
            <div className="review-signal-card" key={card.id}>
              <section className="review-source-section" aria-label="Source signal">
                <ViewpointCard card={card} variant="reviewCompact" />
              </section>
              <section className="review-judgment-section" aria-label="AI model judgment">
                <ResonanceReviewPanel card={card} />
              </section>
              <PersonalKnowledgeActions
                card={card}
                token={token}
                onSaved={removeSavedCard}
                onRegenerated={updateRegeneratedCard}
              />
            </div>
          ))
        ) : (
          <p className="empty-state">候选信号收件箱中暂无符合当前筛选条件的信号卡片。</p>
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
