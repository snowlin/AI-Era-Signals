"use client";

import { useTransition } from "react";
import { useRouter } from "next/navigation";
import { formatDimensionScore } from "@/lib/dimension-scoring";
import type { ViewpointCard } from "@/lib/types";

type ResonanceReviewPanelProps = {
  card: ViewpointCard;
  onRegenerateAction?: (formData: FormData) => Promise<void>;
};

const dimensionLabels: Record<string, string> = {
  career: "职业",
  learning: "学习",
  product: "产品",
  technical: "技术",
  startup: "创业"
};

const dimensionOrder = ["career", "learning", "product", "technical", "startup"] as const;

export function ResonanceReviewPanel({ card, onRegenerateAction }: ResonanceReviewPanelProps) {
  const [isPending, startTransition] = useTransition();
  const router = useRouter();

  const dimensionEntries = dimensionOrder.map((key) => [key, card.five_dimension_judgment[key]] as const).filter(
    ([, dimension]) => dimension && "score" in dimension && "judgment_zh" in dimension
  );
  const knowledgeValue = card.knowledge_deposit_value;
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
      ? "先核对来源"
      : card.resonance_reason_zh || dimensionEntries.length > 0 || hasKnowledgeValue
        ? "可保存候选"
        : "暂时略过";

  return (
    <section className="resonance-review-panel" aria-label="Resonance review">
      <div className="resonance-review-heading">
        <div>
          <p className="kicker">共鸣筛选</p>
          <h3>这条信号为什么可能对我有用？</h3>
        </div>
        <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
          {onRegenerateAction ? (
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
              >
                {isPending ? "✨ 生成中..." : "🤖 重新生成 AI 判断"}
              </button>
            </form>
          ) : null}
          <strong>{recommendation}</strong>
        </div>
      </div>

      <div className="resonance-summary-strip">
        <section>
          <h4>共鸣原因</h4>
          <p>{card.resonance_reason_zh || "No resonance generated yet. 先看证据和来源，再决定是否值得进入 AI-ROS。"}</p>
        </section>
        <section>
          <h4>五维判断</h4>
          {dimensionEntries.length > 0 ? (
            <ul className="dimension-review-list">
              {dimensionEntries.map(([key, dimension]) => (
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
            <p>No resonance generated yet. 五维判断尚未生成。</p>
          )}
        </section>
        <section>
          <h4>下一步行动</h4>
          <p>{card.next_actions[0]?.action_zh ?? "先打开原文核对来源，再决定保存或略过。"}</p>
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
