"use client";

import { FormEvent, useEffect, useState } from "react";

import { reviewIdea } from "@/lib/api";
import type { IdeaReviewResponse } from "@/lib/types";

const judgmentLabels: Record<IdeaReviewResponse["preliminary_judgment"], string> = {
  insufficient_evidence: "证据不足",
  partially_supported: "部分支持",
  partially_challenged: "部分挑战",
  worth_tracking: "值得跟踪",
  not_relevant: "暂不相关"
};

const dimensionLabels: Record<keyof IdeaReviewResponse["five_dimension_judgment"], string> = {
  career: "职业",
  learning: "学习",
  product: "产品",
  technical: "技术",
  startup: "创业"
};

export default function IdeasPage() {
  const [idea, setIdea] = useState("");
  const [result, setResult] = useState<IdeaReviewResponse | null>(null);
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [token, setToken] = useState("");
  const [hasCheckedLogin, setHasCheckedLogin] = useState(false);

  useEffect(() => {
    const savedToken = localStorage.getItem("ai_signals_token") ?? "";
    setToken(savedToken);
    setHasCheckedLogin(true);
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedIdea = idea.trim();
    if (!trimmedIdea) {
      setError("Please enter an idea first. 请先输入一个想法。");
      setResult(null);
      return;
    }
    if (!token) {
      setError("请先登录后再使用 Idea 对比。");
      setResult(null);
      return;
    }
    setError("");
    setIsSubmitting(true);
    try {
      const nextResult = await reviewIdea(token, { idea: trimmedIdea });
      setResult(nextResult);
    } catch {
      setResult(null);
      setError("Idea review is unavailable. 后端想法验证暂时不可用。");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="idea-review-layout" aria-labelledby="idea-review-title">
      <div className="page-heading">
        <div>
          <p className="kicker">Idea-first review</p>
          <h1 id="idea-review-title">Review your idea against existing AI signals.</h1>
        </div>
        <p>输入一个想法，系统会先用已审核信号判断证据是否足够，再给出下一步查证方向。</p>
      </div>

      {hasCheckedLogin && !token ? (
        <section className="empty-state" aria-label="Login required">
          <h2>请先登录后再使用 Idea 对比。</h2>
          <p>Idea 对比会调用 AI 分析并消耗账号额度，需要先确认用户身份。</p>
        </section>
      ) : null}

      {hasCheckedLogin && token ? (
      <form className="idea-form" onSubmit={handleSubmit}>
        <label htmlFor="idea">
          <span>Your idea / 你的想法</span>
          <textarea
            id="idea"
            name="idea"
            value={idea}
            onChange={(event) => setIdea(event.target.value)}
            placeholder="Example: AI coding agents will make junior developers learn faster."
            rows={5}
          />
        </label>
        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Reviewing..." : "Review idea"}
        </button>
      </form>
      ) : null}

      {error ? <p className="error-state">{error}</p> : null}

      {result ? (
        <div className="idea-result-grid">
          <section className="idea-result-panel">
            <h2>Preliminary judgment</h2>
            <strong>{judgmentLabels[result.preliminary_judgment]}</strong>
            <p>{result.summary_en}</p>
            <p>{result.summary_zh}</p>
            <h3>Resonance reason</h3>
            <p>{result.resonance_reason_zh}</p>
          </section>

          <section className="idea-result-panel">
            <h2>Five-dimension judgment</h2>
            <ul>
              {Object.entries(result.five_dimension_judgment).map(([dimension, value]) => (
                <li key={dimension}>
                  <b>{dimensionLabels[dimension as keyof typeof dimensionLabels]} · {value.score}%</b>
                  <p>{value.judgment_zh}</p>
                </li>
              ))}
            </ul>
          </section>

          <section className="idea-result-panel">
            <h2>Matched signals</h2>
            {result.matched_signals.length > 0 ? (
              <ul>
                {result.matched_signals.map((signal) => (
                  <li key={signal.viewpoint_card_id}>
                    <a className="source-link" href={signal.source_url} target="_blank" rel="noreferrer">
                      {signal.person_name} · {signal.organization}
                    </a>
                    <p>{signal.relevance_reason_zh}</p>
                    <blockquote>{signal.evidence_excerpt}</blockquote>
                  </li>
                ))}
              </ul>
            ) : (
              <p>No matched approved signals yet. 暂无已审核匹配信号。</p>
            )}
          </section>

          <section className="idea-result-panel">
            <h2>Evidence gaps</h2>
            <ul>
              {result.evidence_gaps_zh.map((gap) => (
                <li key={gap}>{gap}</li>
              ))}
            </ul>
          </section>

          <section className="idea-result-panel">
            <h2>Next actions</h2>
            <ul>
              {result.next_actions_zh.map((action) => (
                <li key={action}>{action}</li>
              ))}
            </ul>
          </section>

          <section className="idea-result-panel">
            <h2>Knowledge deposit value</h2>
            <p>{result.knowledge_deposit_value_zh}</p>
            <p className="meta-line">
              {String(result.generation_meta.provider ?? "unknown")}
              {result.generation_meta.model ? ` · ${String(result.generation_meta.model)}` : ""}
              {result.generation_meta.fallback_used ? " · fallback" : ""}
            </p>
          </section>
        </div>
      ) : null}
    </section>
  );
}
