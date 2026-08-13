"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { DataSourceStatus } from "@/components/DataSourceStatus";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getSavedCardsWithMeta } from "@/lib/api";
import type { DataSourceMeta } from "@/lib/api";
import type { ViewpointCard as ViewpointCardType } from "@/lib/types";

const emptyMeta: DataSourceMeta = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
  backendStatus: "ok",
  sourceMode: "backend"
};

export function PersonalKnowledgeBaseClient() {
  const [token, setToken] = useState("");
  const [cards, setCards] = useState<ViewpointCardType[]>([]);
  const [dataSource, setDataSource] = useState<DataSourceMeta>(emptyMeta);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const savedToken = localStorage.getItem("ai_signals_token") ?? "";
    setToken(savedToken);
    if (!savedToken) {
      setIsLoading(false);
      return;
    }
    getSavedCardsWithMeta(savedToken).then((result) => {
      setCards(result.data);
      setDataSource(result);
      setIsLoading(false);
    });
  }, []);

  if (isLoading) {
    return <p className="empty-state">正在加载你的个人知识库...</p>;
  }

  if (!token) {
    return (
      <section className="empty-state" aria-label="Login required">
        <h2>请先登录后查看个人知识库。</h2>
        <p>知识库按用户保存和归类，不再展示所有人的共鸣判断。</p>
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
      <section className="library-filter-strip" aria-label="知识库范围">
        <span>范围: 我的知识库</span>
        <span>归属: 当前登录用户</span>
        <span>来源: 已保存候选信号</span>
      </section>
      <section className="stack">
        {cards.length > 0 ? (
          cards.map((card) => <ViewpointCard key={card.id} card={card} variant="aiRos" />)
        ) : (
          <p className="empty-state">
            你的知识库还没有保存的信号。请先进入 <Link href="/review">候选信号收件箱</Link> 筛选并保存。
          </p>
        )}
      </section>
    </>
  );
}
