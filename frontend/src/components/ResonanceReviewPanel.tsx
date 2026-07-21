import type { ViewpointCard } from "@/lib/types";

type ResonanceReviewPanelProps = {
  card: ViewpointCard;
};

const dimensionLabels: Record<string, string> = {
  career: "职业",
  learning: "学习",
  product: "产品",
  technical: "技术",
  startup: "创业"
};

export function ResonanceReviewPanel({ card }: ResonanceReviewPanelProps) {
  const dimensionEntries = Object.entries(card.five_dimension_judgment).filter(
    ([, dimension]) => "score" in dimension && "judgment_zh" in dimension
  );
  const topDimensions = dimensionEntries
    .sort(([, left], [, right]) => Number(right.score) - Number(left.score))
    .slice(0, 3);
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
      : card.resonance_reason_zh || topDimensions.length > 0 || hasKnowledgeValue
        ? "可保存候选"
        : "暂时略过";

  return (
    <section className="resonance-review-panel" aria-label="Resonance review">
      <div className="resonance-review-heading">
        <p className="kicker">共鸣筛选</p>
        <h3>这条信号为什么可能对我有用？</h3>
        <strong>{recommendation}</strong>
      </div>

      <div className="resonance-summary-strip">
        <section>
          <h4>共鸣原因</h4>
          <p>{card.resonance_reason_zh || "No resonance generated yet. 先看证据和来源，再决定是否值得进入 AI-ROS。"}</p>
        </section>
        <section>
          <h4>五维判断</h4>
          {topDimensions.length > 0 ? (
            <ul className="dimension-review-list">
              {topDimensions.map(([key, dimension]) => (
                <li className="dimension-review-item" key={key}>
                  <div className="dimension-review-heading">
                    <span>{dimensionLabels[key] ?? key}</span>
                    <strong>{Math.round(Number(dimension.score) * 100)}%</strong>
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
