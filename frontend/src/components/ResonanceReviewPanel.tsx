"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Icon } from "@/components/Icon";
import { formatDimensionScore } from "@/lib/dimension-scoring";
import type { ViewpointCard } from "@/lib/types";

type ResonanceReviewPanelProps = {
  card: ViewpointCard;
  onRegenerateAction?: (formData: FormData) => Promise<void>;
  onRegenerate?: () => Promise<void>;
};

const dimensionLabels: Record<string, string> = {
  career: "职业",
  learning: "学习",
  product: "产品",
  technical: "技术",
  startup: "创业"
};

const dimensionOrder = ["career", "learning", "product", "technical", "startup"] as const;

export function ResonanceReviewPanel({ card, onRegenerateAction, onRegenerate }: ResonanceReviewPanelProps) {
  const [isPending, startTransition] = useTransition();
  const [isDirectRegenerating, setIsDirectRegenerating] = useState(false);
  const router = useRouter();

  async function handleDirectRegenerate() {
    if (!onRegenerate) return;
    setIsDirectRegenerating(true);
    try {
      await onRegenerate();
    } finally {
      setIsDirectRegenerating(false);
    }
  }

  const thoughtMeta = card.generation_meta.thought;
  const isModelGeneratedThought = Boolean(
    thoughtMeta &&
      (thoughtMeta.provider === "ollama" || thoughtMeta.provider === "openai") &&
      !thoughtMeta.fallback_used
  );
  const dimensionEntries = dimensionOrder.map((key) => [key, card.five_dimension_judgment[key]] as const).filter(
    ([, dimension]) => dimension && "score" in dimension && "judgment_zh" in dimension
  );
  const visibleDimensionEntries = isModelGeneratedThought ? dimensionEntries : [];
  const visibleResonanceReason = isModelGeneratedThought ? card.resonance_reason_zh.trim() : "";
  const visibleNextActions = isModelGeneratedThought ? card.next_actions : [];
  const knowledgeValue = isModelGeneratedThought ? card.knowledge_deposit_value : {};
  const hasKnowledgeValue = "value_level" in knowledgeValue && knowledgeValue.value_level !== "none";
  const evidenceRisks = [
    card.confidence_score < 0.5 ? "Source check needed: 置信度低，先核对原文再保存。" : "",
    card.quote_type === "uncertain" ? "Source check needed: 观点归因不清，不能直接当作人物立场。" : "",
    card.evidence_excerpt.length < 90 ? "Source check needed: 当前证据片段偏短，可能只是标题级信息。" : "",
    card.career_implication_zh.includes("Ollama 未生成") || card.growth_implication_zh.includes("Ollama 未生成")
      ? "Source check needed: 模型未生成有效职业/学习解读。"
      : ""
  ].filter(Boolean);
  const recommendation =
    evidenceRisks.length > 0
      ? "AI 建议：先核对来源"
      : visibleResonanceReason || visibleDimensionEntries.length > 0 || hasKnowledgeValue
        ? "AI 建议：可保存候选"
        : "AI 建议：大模型判断未生成";

  const badgeClass = recommendation.includes("核对")
    ? "badge-warning"
    : recommendation.includes("保存")
      ? "badge-success"
      : "badge-neutral";

  return (
    <section className="resonance-review-panel" aria-label="Resonance review">
      <div className="resonance-review-heading">
        <div>
          <p className="kicker">AI 深度分析</p>
          <h3>这条信号为什么可能对我有用？</h3>
        </div>
        <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
          {onRegenerate ? (
            <button
              type="button"
              disabled={isDirectRegenerating}
              onClick={handleDirectRegenerate}
              className="regenerate-btn"
              title="重新调用 AI 提取并推导共鸣原因与五维判断"
              style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
            >
              <Icon
                name="refresh"
                size={14}
                style={{
                  flex: "none",
                  animation: isDirectRegenerating ? "spin 1s linear infinite" : "none"
                }}
              />
              <span>{isDirectRegenerating ? "生成中..." : "重新生成 AI 判断"}</span>
            </button>
          ) : onRegenerateAction ? (
            <form
              action={(formData) => {
                startTransition(async () => {
                  await onRegenerateAction(formData);
                  router.refresh();
                });
              }}
            >
              <input type="hidden" name="viewpoint_id" value={card.id} />
              <button
                type="submit"
                disabled={isPending}
                className="regenerate-btn"
                title="重新调用 AI 提取并推导共鸣原因与五维判断"
                style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
              >
                <Icon
                  name="refresh"
                  size={14}
                  style={{
                    flex: "none",
                    animation: isPending ? "spin 1s linear infinite" : "none"
                  }}
                />
                <span>{isPending ? "生成中..." : "重新生成 AI 判断"}</span>
              </button>
            </form>
          ) : null}
          <span className={`ai-recommendation-badge ${badgeClass}`}>{recommendation}</span>
        </div>
      </div>

      <div className="resonance-summary-strip">
        <section>
          <h4>共鸣原因</h4>
          <p>{visibleResonanceReason || "大模型判断尚未生成。先看证据和来源，再决定是否值得保存。"}</p>
        </section>
        <section>
          <h4>五维判断</h4>
          {visibleDimensionEntries.length > 0 ? (
            <ul className="dimension-review-list">
              {visibleDimensionEntries.map(([key, dimension]) => (
                <li className="dimension-review-item" key={key}>
                  <div className="dimension-review-heading">
                    <span>{dimensionLabels[key] ?? key}</span>
                    <strong>{formatDimensionScore(dimension.score, dimension.judgment_zh)}</strong>
                  </div>
                  <p>{dimension.judgment_zh}</p>
                  {dimension.reason_zh ? <small>{dimension.reason_zh}</small> : null}
                </li>
              ))}
            </ul>
          ) : (
            <p>大模型判断尚未生成。这里不会展示本地模板分数。</p>
          )}
        </section>
        <section>
          <h4>下一步行动</h4>
          <p>{visibleNextActions[0]?.action_zh ?? "先打开原文核对来源，再决定保存或略过。"}</p>
        </section>
        <section>
          <h4>知识沉淀</h4>
          <p>{hasKnowledgeValue ? knowledgeValue.value_reason_zh : "暂无明确沉淀价值。适合先停留在共鸣筛选区。"}</p>
        </section>
      </div>

      <div className="resonance-risk-list">
        <h4>证据风险</h4>
        {evidenceRisks.length > 0 ? (
          <ul>
            {evidenceRisks.map((risk) => (
              <li key={risk}>{risk}</li>
            ))}
          </ul>
        ) : (
          <p>未发现明显证据风险。仍建议保存前打开原文做一次快速核对。</p>
        )}
      </div>
    </section>
  );
}
