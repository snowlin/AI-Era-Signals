"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { DataSourceStatus } from "@/components/DataSourceStatus";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getReviewQueueWithMeta, getSavedCardsWithMeta } from "@/lib/api";
import type { DataSourceMeta } from "@/lib/api";
import type { ViewpointCard as ViewpointCardType } from "@/lib/types";

const emptyMeta: DataSourceMeta = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
  backendStatus: "ok",
  sourceMode: "backend"
};

function buildPersonalHeadline(savedCards: ViewpointCardType[], pendingCards: ViewpointCardType[]): string {
  if (savedCards.length > 0) {
    return `今天先复盘 ${savedCards.length} 条已保存知识卡片。`;
  }
  if (pendingCards.length > 0) {
    return `今天有 ${pendingCards.length} 条候选信号等待你筛选。`;
  }
  return "今天还没有新的个人 AI 信号。";
}

export function PersonalDailyReportClient() {
  const [token, setToken] = useState("");
  const [savedCards, setSavedCards] = useState<ViewpointCardType[]>([]);
  const [pendingCards, setPendingCards] = useState<ViewpointCardType[]>([]);
  const [dataSource, setDataSource] = useState<DataSourceMeta>(emptyMeta);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const savedToken = localStorage.getItem("ai_signals_token") ?? "";
    setToken(savedToken);
    if (!savedToken) {
      setIsLoading(false);
      return;
    }

    Promise.all([getSavedCardsWithMeta(savedToken), getReviewQueueWithMeta(savedToken)]).then(
      ([savedResult, pendingResult]) => {
        setSavedCards(savedResult.data);
        setPendingCards(pendingResult.data);
        setDataSource(savedResult.backendStatus === "ok" ? pendingResult : savedResult);
        setIsLoading(false);
      }
    );
  }, []);

  const topCards = useMemo(
    () => (savedCards.length > 0 ? savedCards : pendingCards).slice(0, 5),
    [pendingCards, savedCards]
  );
  const headline = buildPersonalHeadline(savedCards, pendingCards);

  if (isLoading) {
    return <p className="empty-state">正在加载你的个人每日简报...</p>;
  }

  if (!token) {
    return (
      <section className="empty-state" aria-label="Login required">
        <h2>请先登录后查看个人每日简报。</h2>
        <p>每日简报会基于你的保存、待筛选候选信号和个人知识库归类生成，不适合作为公开导航入口。</p>
      </section>
    );
  }

  return (
    <>
      <section className="library-filter-strip" aria-label="个人日报摘要">
        <span>范围: 当前登录用户</span>
        <span>已保存: {savedCards.length}</span>
        <span>待筛选: {pendingCards.length}</span>
      </section>
      <DataSourceStatus
        apiBaseUrl={dataSource.apiBaseUrl}
        backendStatus={dataSource.backendStatus}
        sourceMode={dataSource.sourceMode}
      />
      <section className="page-heading">
        <div>
          <p className="kicker">Personal Daily Brief · 个人每日简报</p>
          <h1>{headline}</h1>
        </div>
        <p>
          优先展示你已经保存的知识卡片；如果还没有保存内容，则展示等待你筛选的候选信号。
        </p>
      </section>
      <section className="stack">
        {topCards.length > 0 ? (
          topCards.map((card) => <ViewpointCard key={card.id} card={card} variant={savedCards.length > 0 ? "aiRos" : "reviewCompact"} />)
        ) : (
          <p className="empty-state">
            暂无个人简报内容。可以先去 <Link href="/review">候选信号收件箱</Link> 保存几条对你有用的信号。
          </p>
        )}
      </section>
    </>
  );
}
