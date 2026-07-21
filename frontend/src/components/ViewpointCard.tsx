import type { ViewpointCard as ViewpointCardType } from "@/lib/types";
import { ScorePill } from "./ScorePill";

type ViewpointCardProps = {
  card: ViewpointCardType;
  variant?: "default" | "reviewCompact" | "signalSummary" | "aiRos";
};

const placeholderThoughtPrefixes = ["AI-ROS 待深化", "AI-ROS 待判断", "AI-ROS 待提炼"];

function isPlaceholderThoughtText(value: string): boolean {
  const cleaned = value.trim();
  return placeholderThoughtPrefixes.some((prefix) => cleaned.startsWith(prefix));
}

function meaningfulThoughtText(value: string): string {
  return isPlaceholderThoughtText(value) ? "" : value.trim();
}

function generationLabel(label: string, meta: ViewpointCardType["generation_meta"]["score"]): string | null {
  if (!meta) {
    return null;
  }
  const fallback = meta.fallback_used ? "fallback" : "primary";
  const requested = meta.requested_provider ? ` from ${meta.requested_provider}` : "";
  const model = meta.model ? ` · ${meta.model}` : "";
  const run = meta.run_id ? ` · ${meta.run_id}` : "";
  return `${label}: ${meta.provider}${requested} · ${fallback}${model}${run}`;
}

function formatPublishedDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "未提供";
  }
  return new Intl.DateTimeFormat("en-CA", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit"
  }).format(date);
}

export function ViewpointCard({ card, variant = "default" }: ViewpointCardProps) {
  const dimensionLabels: Record<string, string> = {
    career: "职业",
    learning: "学习",
    product: "产品",
    technical: "技术",
    startup: "创业"
  };
  const dimensionEntries = Object.entries(card.five_dimension_judgment).filter(
    ([, dimension]) => "score" in dimension && "judgment_zh" in dimension
  );
  const knowledgeDeposit = card.knowledge_deposit_value;
  const hasKnowledgeDepositValue = "value_level" in knowledgeDeposit && knowledgeDeposit.value_level !== "none";
  const hasAiRosV2Layer =
    Boolean(meaningfulThoughtText(card.resonance_reason_zh)) ||
    dimensionEntries.length > 0 ||
    card.next_actions.length > 0 ||
    hasKnowledgeDepositValue;
  const meaningfulThoughtSections = [
    { title: "产品启发", value: meaningfulThoughtText(card.product_implication_zh) },
    { title: "技术启发", value: meaningfulThoughtText(card.technical_implication_zh) },
    { title: "创业启发", value: meaningfulThoughtText(card.startup_implication_zh) },
    { title: "可复用原则", value: meaningfulThoughtText(card.reusable_principle) },
    { title: "决策备注", value: meaningfulThoughtText(card.decision_notes) }
  ].filter((section) => section.value);
  const hasMeaningfulThoughtLayer = meaningfulThoughtSections.length > 0 || card.pattern_tags.length > 0;
  const generationEntries = [
    generationLabel("Score", card.generation_meta.score),
    generationLabel("Insight", card.generation_meta.insight),
    generationLabel("Thought", card.generation_meta.thought)
  ].filter((entry): entry is string => Boolean(entry));
  const sourceTitle = card.source_title.trim() || card.viewpoint;
  const publishedDate = card.source_published_at ? formatPublishedDate(card.source_published_at) : "未提供";
  const reviewNote = card.review_note.trim();

  function renderReviewCompactCard() {
    return (
      <article className="viewpoint-card viewpoint-card-review-compact">
        <header className="card-header">
          <div className="card-identity">
            <div className="card-tags">
              <span className={`quote-type quote-${card.quote_type}`}>{card.quote_type}</span>
              <span className="status-pill">{card.review_status}</span>
            </div>
            <p className="person-line">
              {card.person?.name ?? `Person #${card.person_id}`} ·{" "}
              {card.person?.organization ?? "Unknown organization"}
            </p>
            <div className="source-title-row">
              <p className="source-title-line">{sourceTitle}</p>
              <p className="source-published-date">
                发布时间:{" "}
                {card.source_published_at ? (
                  <time dateTime={card.source_published_at}>{publishedDate}</time>
                ) : (
                  <span className="unknown-source-time">{publishedDate}</span>
                )}
              </p>
            </div>
          </div>
        </header>
        <section className="review-compact-body">
          <div className="evidence-block">
            <span>证据摘录</span>
            <blockquote>{card.evidence_excerpt}</blockquote>
          </div>
          <div>
            <h3>中文一句话解读</h3>
            <p className="zh-summary">{card.summary_zh}</p>
          </div>
        </section>
        {reviewNote ? (
          <section className="human-review-note" aria-label="Human review note">
            <h3>审核备注</h3>
            <p>{reviewNote}</p>
          </section>
        ) : null}
        <a className="source-link" href={card.source_url} target="_blank" rel="noreferrer">
          Verify original source
        </a>
      </article>
    );
  }

  function renderSignalSummaryCard() {
    return (
      <article className="viewpoint-card signal-summary-card">
        <header className="card-header">
          <div className="card-identity">
            <div className="card-tags">
              <span className={`quote-type quote-${card.quote_type}`}>{card.quote_type}</span>
              <span className="status-pill">{card.review_status}</span>
            </div>
            <p className="person-line">
              {card.person?.name ?? `Person #${card.person_id}`} ·{" "}
              {card.person?.organization ?? "Unknown organization"}
            </p>
            <div className="source-title-row">
              <p className="source-title-line">{sourceTitle}</p>
              <p className="source-published-date">
                发布时间:{" "}
                {card.source_published_at ? (
                  <time dateTime={card.source_published_at}>{publishedDate}</time>
                ) : (
                  <span className="unknown-source-time">{publishedDate}</span>
                )}
              </p>
            </div>
          </div>
        </header>
        <p className="signal-summary-zh">{card.summary_zh}</p>
        <div className="score-inline" aria-label="AI estimates">
          <span>Career {Math.round(card.career_relevance_score * 100)}%</span>
          <span>Growth {Math.round(card.growth_relevance_score * 100)}%</span>
          <span>Confidence {Math.round(card.confidence_score * 100)}%</span>
        </div>
        <details className="signal-details">
          <summary>展开详情</summary>
          <div className="signal-detail-grid">
            <section>
              <h3>Evidence</h3>
              <blockquote>{card.evidence_excerpt}</blockquote>
            </section>
            <section>
              <h3>职业 / 成长影响</h3>
              <p>{card.career_implication_zh}</p>
              <p>{card.growth_implication_zh}</p>
            </section>
            {reviewNote ? (
              <section>
                <h3>审核备注</h3>
                <p>{reviewNote}</p>
              </section>
            ) : null}
          </div>
        </details>
        <div className="summary-actions">
          <a className="source-link" href={card.source_url} target="_blank" rel="noreferrer">
            查看来源
          </a>
          <a className="source-link" href="/ai-ros">
            进入 AI-ROS
          </a>
        </div>
      </article>
    );
  }

  function renderAiRosKnowledgeCard() {
    const principle =
      ("reusable_principle_zh" in knowledgeDeposit && knowledgeDeposit.reusable_principle_zh) ||
      meaningfulThoughtText(card.reusable_principle) ||
      meaningfulThoughtText(card.decision_notes) ||
      card.summary_zh;
    const knowledgeReason =
      ("value_reason_zh" in knowledgeDeposit && knowledgeDeposit.value_reason_zh) ||
      meaningfulThoughtText(card.resonance_reason_zh) ||
      "这条已审核信号还需要补充沉淀说明。";

    return (
      <article className="viewpoint-card ai-ros-knowledge-card">
        <header className="card-header">
          <div className="card-identity">
            <div className="card-tags">
              <span className="quote-type">AI-ROS 知识沉淀</span>
              <span className="status-pill">{card.knowledge_export_status}</span>
            </div>
            <p className="person-line">
              {card.person?.name ?? `Person #${card.person_id}`} ·{" "}
              {card.person?.organization ?? "Unknown organization"}
            </p>
            <div className="source-title-row">
              <p className="source-title-line">{sourceTitle}</p>
              <p className="source-published-date">
                来源发布时间:{" "}
                {card.source_published_at ? (
                  <time dateTime={card.source_published_at}>{publishedDate}</time>
                ) : (
                  <span className="unknown-source-time">{publishedDate}</span>
                )}
              </p>
            </div>
          </div>
        </header>
        <div className="ai-ros-knowledge-grid">
          <section>
            <h3>可复用原则</h3>
            <p>{principle}</p>
          </section>
          <section>
            <h3>共鸣原因</h3>
            <p>{meaningfulThoughtText(card.resonance_reason_zh) || knowledgeReason}</p>
          </section>
          <section>
            <h3>下一步行动</h3>
            <p>{card.next_actions[0]?.action_zh ?? "把这条信号作为后续产品、技术或学习判断的参考。"}</p>
          </section>
          <section>
            <h3>我的备注</h3>
            <p>{reviewNote || "暂无人工备注。可以回到 Review 阶段补充为什么保存它。"}</p>
          </section>
        </div>
        {card.pattern_tags.length > 0 ? <p className="pattern-line">Tags: {card.pattern_tags.join(" · ")}</p> : null}
        <div className="summary-actions">
          <a className="source-link" href={card.source_url} target="_blank" rel="noreferrer">
            查看来源
          </a>
          <a className="source-link" href={`/signals?person_id=${card.person_id}`}>
            查看原始信号
          </a>
        </div>
      </article>
    );
  }

  if (variant === "reviewCompact") {
    return renderReviewCompactCard();
  }

  if (variant === "signalSummary") {
    return renderSignalSummaryCard();
  }

  if (variant === "aiRos") {
    return renderAiRosKnowledgeCard();
  }

  return (
    <article className="viewpoint-card">
      <header className="card-header">
        <div className="card-identity">
          <div className="card-tags">
            <span className={`quote-type quote-${card.quote_type}`}>{card.quote_type}</span>
            <span className="status-pill">{card.review_status}</span>
          </div>
          <p className="person-line">
            {card.person?.name ?? `Person #${card.person_id}`} ·{" "}
            {card.person?.organization ?? "Unknown organization"}
          </p>
          <div className="source-title-row">
            <p className="source-title-line">{sourceTitle}</p>
            <p className="source-published-date">
              发布时间:{" "}
              {card.source_published_at ? (
                <time dateTime={card.source_published_at}>{publishedDate}</time>
              ) : (
                <span className="unknown-source-time">{publishedDate}</span>
              )}
            </p>
          </div>
        </div>
      </header>
      <div className="compact-score-row">
        <ScorePill
          label="Career"
          description="职业相关度：这条信号对工作、岗位、职业选择的参考价值。"
          value={card.career_relevance_score}
        />
        <ScorePill
          label="Growth"
          description="成长相关度：这条信号对学习路径、技能提升、工具使用的参考价值。"
          value={card.growth_relevance_score}
        />
        <ScorePill
          label="Confidence"
          description="证据可信度：AI 根据来源文本、证据长度和明确程度估算的可靠性。"
          value={card.confidence_score}
        />
      </div>
      {generationEntries.length > 0 ? (
        <section className="generation-meta" aria-label="生成来源">
          <h3>生成来源</h3>
          <ul>
            {generationEntries.map((entry) => (
              <li key={entry}>{entry}</li>
            ))}
          </ul>
        </section>
      ) : null}
      {reviewNote ? (
        <section className="human-review-note" aria-label="Human review note">
          <h3>审核备注</h3>
          <p>{reviewNote}</p>
        </section>
      ) : null}
      <div className="bilingual-signal">
        <section className="english-signal">
          <h3>English signal</h3>
          <h2>{card.viewpoint}</h2>
          <div className="evidence-block">
            <span>Evidence</span>
            <blockquote>{card.evidence_excerpt}</blockquote>
          </div>
        </section>
        <section className="chinese-signal">
          <h3>中文解读</h3>
          <p className="zh-summary">{card.summary_zh}</p>
          <div className="implication-grid">
            <section>
              <h4>职业影响</h4>
              <p>{card.career_implication_zh}</p>
            </section>
            <section>
              <h4>成长影响</h4>
              <p>{card.growth_implication_zh}</p>
            </section>
          </div>
        </section>
      </div>
      {hasAiRosV2Layer ? (
        <section className="thought-layer" aria-label="AI-ROS decision layer">
          <div className="thought-layer-header">
            <h3>AI-ROS 决策卡片</h3>
            <span>{card.knowledge_export_status}</span>
          </div>
          <div className="thought-grid thought-grid-v2">
            {meaningfulThoughtText(card.resonance_reason_zh) ? (
              <section>
                <h4>共鸣原因</h4>
                <p>{meaningfulThoughtText(card.resonance_reason_zh)}</p>
              </section>
            ) : null}
            {dimensionEntries.length > 0 ? (
              <section>
                <h4>五维判断</h4>
                <div className="dimension-list">
                  {dimensionEntries.map(([key, dimension]) => (
                    <article key={key} className="dimension-item">
                      <strong>
                        {dimensionLabels[key] ?? key} · {Math.round(Number(dimension.score) * 100)}%
                      </strong>
                      <p>{dimension.judgment_zh}</p>
                      <small>{dimension.reason_zh}</small>
                    </article>
                  ))}
                </div>
              </section>
            ) : null}
            {card.next_actions.length > 0 ? (
              <section>
                <h4>下一步行动</h4>
                <ol className="action-list">
                  {card.next_actions.map((action) => (
                    <li key={`${action.action_type}-${action.action_zh}`}>
                      <strong>{action.priority}</strong>
                      <span>{action.action_zh}</span>
                    </li>
                  ))}
                </ol>
              </section>
            ) : null}
            {hasKnowledgeDepositValue ? (
              <section>
                <h4>知识沉淀价值</h4>
                <p>{knowledgeDeposit.value_reason_zh}</p>
                <small>
                  {knowledgeDeposit.value_level} · {knowledgeDeposit.suggested_library}
                </small>
                {knowledgeDeposit.reusable_principle_zh ? (
                  <p className="principle-line">{knowledgeDeposit.reusable_principle_zh}</p>
                ) : null}
              </section>
            ) : null}
          </div>
        </section>
      ) : hasMeaningfulThoughtLayer ? (
        <section className="thought-layer" aria-label="AI-ROS thought layer">
          <div className="thought-layer-header">
            <h3>AI-ROS thought layer</h3>
            <span>{card.knowledge_export_status}</span>
          </div>
          <div className="thought-grid">
            {meaningfulThoughtSections.map((section) => (
              <section key={section.title}>
                <h4>{section.title}</h4>
                <p>{section.value}</p>
              </section>
            ))}
            {card.pattern_tags.length > 0 ? (
              <section>
                <h4>Pattern tags</h4>
                <p>{card.pattern_tags.join(", ")}</p>
              </section>
            ) : null}
          </div>
        </section>
      ) : card.knowledge_export_status === "needs_review" ? (
        <section className="thought-layer thought-layer-pending" aria-label="AI-ROS thought layer pending">
          <div className="thought-layer-header">
            <h3>AI-ROS thought layer pending</h3>
            <span>{card.knowledge_export_status}</span>
          </div>
          <p>真实洞察尚未生成。完成 AI-ROS 智能体分析后，这里再展示产品、技术、创业、模式和决策启发。</p>
        </section>
      ) : null}
      <a className="source-link" href={card.source_url} target="_blank" rel="noreferrer">
        Verify original source
      </a>
    </article>
  );
}
