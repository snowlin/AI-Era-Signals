import type { ViewpointCard as ViewpointCardType } from "@/lib/types";
import { formatDimensionScore } from "@/lib/dimension-scoring";
import { signalKindLabel as labelSignalKind } from "@/lib/signal-kind";
import { ScorePill } from "./ScorePill";
import { KnowledgeBaseLink } from "./KnowledgeBaseLink";
import { Icon } from "./Icon";

/**
 * `summary_zh` is meant to hold an AI-generated Chinese interpretation. When the
 * agent falls back, it stores raw source text prefixed with "来源内容提到：" — often
 * a bare image URL + English. Per PROJECT.md Never Fake, we must show an explicit
 * "not generated" state instead of passing that off as a real summary.
 */
function isRawSourceFallbackSummary(summary: string): boolean {
  return summary.trim().startsWith("来源内容提到：");
}

type ViewpointCardProps = {
  card: ViewpointCardType;
  variant?: "default" | "reviewCompact" | "adminReview" | "signalSummary" | "aiRos";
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

function sourceDomainFromUrl(value: string): string {
  try {
    return new URL(value).hostname.replace(/^www\./, "");
  } catch {
    return "unknown source";
  }
}

function quoteTypeLabel(value: ViewpointCardType["quote_type"]): string {
  const labels: Record<ViewpointCardType["quote_type"], string> = {
    direct_quote: "直接引用",
    paraphrase: "转述观点",
    media_summary: "媒体摘要",
    uncertain: "归因待核对"
  };
  return labels[value];
}

function reviewStatusLabel(value: ViewpointCardType["review_status"]): string {
  const labels: Record<ViewpointCardType["review_status"], string> = {
    pending: "待审核",
    approved: "已通过",
    rejected: "已拒绝"
  };
  return labels[value];
}

function personalCandidateStatusLabel(value: ViewpointCardType["review_status"]): string {
  const labels: Record<ViewpointCardType["review_status"], string> = {
    pending: "待筛选",
    approved: "已公开",
    rejected: "已略过"
  };
  return labels[value];
}

function sourceTypeLabel(value: ViewpointCardType["source_type"]): string {
  const labels: Record<ViewpointCardType["source_type"], string> = {
    manual: "人工录入",
    rss: "RSS/公开来源",
    research_validation: "研究验证",
    community_discussion: "社区讨论",
    media_analysis: "媒体分析",
    policy_media: "政策媒体",
    official_statement: "官方发布",
    social_post: "社交平台",
    unknown: "未分类"
  };
  return labels[value];
}

function signalKindLabel(value: ViewpointCardType["signal_kind"]): string {
  return labelSignalKind(value);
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
  const thoughtMeta = card.generation_meta.thought;
  const isModelGeneratedThought = Boolean(
    thoughtMeta &&
      (thoughtMeta.provider === "ollama" || thoughtMeta.provider === "openai") &&
      !thoughtMeta.fallback_used
  );
  const visibleDimensionEntries = isModelGeneratedThought ? dimensionEntries : [];
  const visibleResonanceReason = isModelGeneratedThought ? meaningfulThoughtText(card.resonance_reason_zh) : "";
  const visibleNextActions = isModelGeneratedThought ? card.next_actions : [];
  const knowledgeDeposit = isModelGeneratedThought ? card.knowledge_deposit_value : {};
  const hasKnowledgeDepositValue = "value_level" in knowledgeDeposit && knowledgeDeposit.value_level !== "none";
  const essenceAnalysis = isModelGeneratedThought ? card.essence_analysis : {};
  const hasEssenceAnalysis =
    "timeless_conclusion_zh" in essenceAnalysis && Boolean(essenceAnalysis.timeless_conclusion_zh.trim());
  const hasAiRosV2Layer =
    Boolean(visibleResonanceReason) ||
    visibleDimensionEntries.length > 0 ||
    visibleNextActions.length > 0 ||
    hasEssenceAnalysis ||
    hasKnowledgeDepositValue;
  const meaningfulThoughtSections = [
    { title: "产品启发", value: isModelGeneratedThought ? meaningfulThoughtText(card.product_implication_zh) : "" },
    { title: "技术启发", value: isModelGeneratedThought ? meaningfulThoughtText(card.technical_implication_zh) : "" },
    { title: "创业启发", value: isModelGeneratedThought ? meaningfulThoughtText(card.startup_implication_zh) : "" },
    { title: "可复用原则", value: isModelGeneratedThought ? meaningfulThoughtText(card.reusable_principle) : "" },
    { title: "决策备注", value: isModelGeneratedThought ? meaningfulThoughtText(card.decision_notes) : "" }
  ].filter((section) => section.value);
  const hasMeaningfulThoughtLayer = meaningfulThoughtSections.length > 0 || (isModelGeneratedThought && card.pattern_tags.length > 0);
  const generationEntries = [
    generationLabel("Score", card.generation_meta.score),
    generationLabel("Insight", card.generation_meta.insight),
    generationLabel("Thought", card.generation_meta.thought)
  ].filter((entry): entry is string => Boolean(entry));
  const sourceTitle = card.source_title.trim() || card.viewpoint;
  const sourceDomain = sourceDomainFromUrl(card.source_url);
  const personLabel = `${card.person?.name ?? `Person #${card.person_id}`} · ${
    card.person?.organization ?? "Unknown organization"
  }`;
  const quoteLabel = quoteTypeLabel(card.quote_type);
  const statusLabel = reviewStatusLabel(card.review_status);
  const candidateStatusLabel = personalCandidateStatusLabel(card.review_status);
  const sourceType = sourceTypeLabel(card.source_type);
  const signalKind = signalKindLabel(card.signal_kind);
  const publishedDate = card.source_published_at ? formatPublishedDate(card.source_published_at) : "未提供";
  const reviewNote = card.review_note.trim();

  function renderReviewCompactCard() {
    return (
      <article className="viewpoint-card viewpoint-card-review-compact" suppressHydrationWarning>
        <header className="card-header" suppressHydrationWarning>
          <div className="card-identity" suppressHydrationWarning>
            <div className="card-tags" suppressHydrationWarning>
              <span className={`quote-type quote-${card.quote_type}`}>内容类型: {quoteLabel}</span>
              <span className={`status-pill status-${card.review_status}`}>候选状态: {candidateStatusLabel}</span>
            </div>
            <p className="source-context-line" suppressHydrationWarning>
              <span className={`signal-kind signal-kind-${card.signal_kind}`}>信号类型: {signalKind}</span>
              <span className={`source-type source-type-${card.source_type}`}>来源类型: {sourceType}</span>
              <span>来源分类: {sourceDomain}</span>
              <span>关联人物: {personLabel}</span>
            </p>
            <div className="source-title-row" suppressHydrationWarning>
              <p className="source-title-line" suppressHydrationWarning>{sourceTitle}</p>
              <p className="source-published-date" suppressHydrationWarning>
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
        <section className="review-compact-body" suppressHydrationWarning>
          <div className="evidence-block" suppressHydrationWarning>
            <span>证据摘录</span>
            <blockquote suppressHydrationWarning>{card.evidence_excerpt}</blockquote>
          </div>
          <div suppressHydrationWarning>
            <h3>{/[\u4e00-\u9fa5]/.test(card.summary_zh.replace(/^来源内容提到：/, "")) ? "中文一句话解读" : "一句话观点解读"}</h3>
            <p className="zh-summary" suppressHydrationWarning>{card.summary_zh}</p>
          </div>
        </section>
        {reviewNote ? (
          <section className="human-review-note" aria-label="Human review note" suppressHydrationWarning>
            <h3>审核备注</h3>
            <p suppressHydrationWarning>{reviewNote}</p>
          </section>
        ) : null}
        <a className="source-link" href={card.source_url} target="_blank" rel="noreferrer">
          Verify original source
        </a>
      </article>
    );
  }

  function renderSignalSummaryCard() {
    const resonanceReason =
      visibleResonanceReason ||
      (card.summary_zh && !isRawSourceFallbackSummary(card.summary_zh) ? card.summary_zh : "") ||
      card.career_implication_zh ||
      "该信号已接入全局数据库。展开可查验原始文本与结构化影响判断。";

    const dimensionList = [
      { label: "职业影响", text: card.career_implication_zh, score: card.five_dimension_judgment?.career?.score },
      { label: "学习与成长", text: card.growth_implication_zh, score: card.five_dimension_judgment?.learning?.score },
      { label: "产品假设", text: card.product_implication_zh, score: card.five_dimension_judgment?.product?.score },
      { label: "技术模式", text: card.technical_implication_zh, score: card.five_dimension_judgment?.technical?.score },
      { label: "创业与行业洞察", text: card.startup_implication_zh, score: card.five_dimension_judgment?.startup?.score }
    ].filter((item) => Boolean(item.text && item.text.trim() && !isPlaceholderThoughtText(item.text)));

    return (
      <article className="viewpoint-card signal-summary-card">
        <header className="card-header">
          <div className="card-identity">
            <div className="card-tags">
              <span className={`quote-type quote-${card.quote_type}`}>内容类型: {quoteLabel}</span>
              <span className="status-pill public-signal-pill">公开精选</span>
            </div>
            <p className="source-context-line">
              <span className={`signal-kind signal-kind-${card.signal_kind}`}>信号类型: {signalKind}</span>
              <span className={`source-type source-type-${card.source_type}`}>来源类型: {sourceType}</span>
              <span>来源分类: {sourceDomain}</span>
              <span>关联人物: {personLabel}</span>
            </p>
            <div className="source-title-row">
              <p className="source-title-line">{sourceTitle}</p>
              <p className="source-published-date" suppressHydrationWarning>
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

        <div className="signal-resonance-highlight">
          <span className="resonance-kicker">💡 AI 核心关注点</span>
          <p className="resonance-text">{resonanceReason}</p>
        </div>

        <details className="signal-details">
          <summary>展开深度分析与原始依据</summary>
          <div className="signal-detail-grid">
            <section className="detail-section-evidence">
              <h3>📄 原始 Evidence 依据摘录</h3>
              <blockquote>{card.evidence_excerpt}</blockquote>
            </section>

            {dimensionList.length > 0 ? (
              <section className="detail-section-dimensions">
                <h3>📊 AI 五维深度判断</h3>
                <div className="dimension-detail-list">
                  {dimensionList.map((dim) => (
                    <div className="dimension-detail-item" key={dim.label}>
                      <strong>
                        {dim.label}
                        {dim.score ? ` (${dim.score}分)` : ""}
                      </strong>
                      <p>{dim.text}</p>
                    </div>
                  ))}
                </div>
              </section>
            ) : null}

            {reviewNote ? (
              <section className="detail-section-note">
                <h3>📝 审核备注</h3>
                <p>{reviewNote}</p>
              </section>
            ) : null}
          </div>
        </details>

        <div className="summary-actions">
          <a className="source-link" href={card.source_url} target="_blank" rel="noreferrer">
            查看来源
          </a>
          <KnowledgeBaseLink cardId={card.id} className="source-link" />
        </div>
      </article>
    );
  }

  function renderAiRosKnowledgeCard() {
    const principle =
      ("reusable_principle_zh" in knowledgeDeposit && knowledgeDeposit.reusable_principle_zh) ||
      (isModelGeneratedThought ? meaningfulThoughtText(card.reusable_principle) : "") ||
      (isModelGeneratedThought ? meaningfulThoughtText(card.decision_notes) : "") ||
      card.summary_zh;
    const knowledgeReason =
      ("value_reason_zh" in knowledgeDeposit && knowledgeDeposit.value_reason_zh) ||
      visibleResonanceReason ||
      "这条公开信号还需要补充沉淀说明。";

    return (
      <article className="viewpoint-card ai-ros-knowledge-card">
        <header className="card-header">
          <div className="card-identity">
            <div className="card-tags">
              <span className="quote-type">知识类型: 个人知识沉淀</span>
              <span className="status-pill">{card.knowledge_export_status}</span>
            </div>
            <p className="source-context-line">
              <span className={`signal-kind signal-kind-${card.signal_kind}`}>信号类型: {signalKind}</span>
              <span className={`source-type source-type-${card.source_type}`}>来源类型: {sourceType}</span>
              <span>来源分类: {sourceDomain}</span>
              <span>关联人物: {personLabel}</span>
            </p>
            <div className="source-title-row">
              <p className="source-title-line">{sourceTitle}</p>
              <p className="source-published-date" suppressHydrationWarning>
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
            <p>{visibleResonanceReason || knowledgeReason}</p>
          </section>
          <section>
            <h3>下一步行动</h3>
            <p>{visibleNextActions[0]?.action_zh ?? "把这条信号作为后续产品、技术或学习判断的参考。"}</p>
          </section>
          <section>
            <h3>我的备注</h3>
            <p>{reviewNote || "暂无人工备注。可以回到 Review 阶段补充为什么保存它。"}</p>
          </section>
        </div>
        {isModelGeneratedThought && card.pattern_tags.length > 0 ? (
          <p className="pattern-line">Tags: {card.pattern_tags.join(" · ")}</p>
        ) : null}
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

  function renderAdminReviewCard() {
    return (
      <article className="viewpoint-card viewpoint-card-admin">
        <header className="card-header">
          <div className="card-identity">
            <div className="card-tags">
              <span className={`quote-type quote-${card.quote_type}`}>内容类型: {quoteLabel}</span>
              <span className={`status-pill status-${card.review_status}`}>审核状态: {statusLabel}</span>
            </div>
            <p className="source-context-line">
              <span className={`signal-kind signal-kind-${card.signal_kind}`}>信号类型: {signalKind}</span>
              <span className={`source-type source-type-${card.source_type}`}>来源类型: {sourceType}</span>
              <span>来源分类: {sourceDomain}</span>
              <span>关联人物: {personLabel}</span>
            </p>
            <div className="source-title-row">
              <p className="source-title-line">{sourceTitle}</p>
              <p className="source-published-date" suppressHydrationWarning>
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
        <div className="bilingual-signal">
          <section className="english-signal">
            <h3>English Signal</h3>
            <h2>{card.viewpoint}</h2>
            <div className="evidence-block">
              <span>Evidence Excerpt</span>
              <blockquote>{card.evidence_excerpt}</blockquote>
            </div>
            <a
              className="source-verify-link"
              href={card.source_url}
              target="_blank"
              rel="noreferrer"
              title="在新标签页中打开并核对原始来源"
            >
              <Icon name="externalLink" size={13} style={{ flex: "none" }} />
              <span>核对原始来源</span>
            </a>
          </section>
          <section className="chinese-signal">
            <h3>中文观点解读</h3>
            <p className="zh-summary">{card.summary_zh}</p>
          </section>
        </div>
      </article>
    );
  }

  if (variant === "reviewCompact") {
    return renderReviewCompactCard();
  }

  if (variant === "adminReview") {
    return renderAdminReviewCard();
  }

  if (variant === "signalSummary") {
    return renderSignalSummaryCard();
  }

  if (variant === "aiRos") {
    return renderAiRosKnowledgeCard();
  }

  function renderDefaultCard() {
    return (
    <article className="viewpoint-card">
      <header className="card-header">
        <div className="card-identity">
          <div className="card-tags">
            <span className={`quote-type quote-${card.quote_type}`}>内容类型: {quoteLabel}</span>
            <span className={`status-pill status-${card.review_status}`}>审核状态: {statusLabel}</span>
          </div>
          <p className="source-context-line">
            <span className={`signal-kind signal-kind-${card.signal_kind}`}>信号类型: {signalKind}</span>
            <span className={`source-type source-type-${card.source_type}`}>来源类型: {sourceType}</span>
            <span>来源分类: {sourceDomain}</span>
            <span>关联人物: {personLabel}</span>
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
        <section className="thought-layer" aria-label="Personal decision layer">
          <div className="thought-layer-header">
            <h3>个人判断卡片</h3>
            <span>{card.knowledge_export_status}</span>
          </div>
          <div className="thought-grid thought-grid-v2">
            {visibleResonanceReason ? (
              <section>
                <h4>共鸣原因</h4>
                <p>{visibleResonanceReason}</p>
              </section>
            ) : null}
            {visibleDimensionEntries.length > 0 ? (
              <section>
                <h4>五维判断</h4>
                <div className="dimension-list">
                  {visibleDimensionEntries.map(([key, dimension]) => (
                    <article key={key} className="dimension-item">
                      <strong>
                        {dimensionLabels[key] ?? key} · {formatDimensionScore(dimension.score, dimension.judgment_zh)}
                      </strong>
                      <p>{dimension.judgment_zh}</p>
                      <small>{dimension.reason_zh}</small>
                    </article>
                  ))}
                </div>
              </section>
            ) : null}
            {visibleNextActions.length > 0 ? (
              <section>
                <h4>下一步行动</h4>
                <ol className="action-list">
                  {visibleNextActions.map((action) => (
                    <li key={`${action.action_type}-${action.action_zh}`}>
                      <strong>{action.priority}</strong>
                      <span>{action.action_zh}</span>
                    </li>
                  ))}
                </ol>
              </section>
            ) : null}
            {hasEssenceAnalysis ? (
              <section className="essence-analysis-card">
                <h4>本质分析</h4>
                <p>{essenceAnalysis.timeless_conclusion_zh}</p>
                {essenceAnalysis.human_nature_zh ? (
                  <small>人性/机制：{essenceAnalysis.human_nature_zh}</small>
                ) : null}
                {essenceAnalysis.underlying_mechanism_zh ? (
                  <small>底层机制：{essenceAnalysis.underlying_mechanism_zh}</small>
                ) : null}
                {essenceAnalysis.stability_reason_zh ? (
                  <small>长期有效性：{essenceAnalysis.stability_reason_zh}</small>
                ) : null}
                {essenceAnalysis.reuse_scenarios_zh.length > 0 ? (
                  <p className="principle-line">可复用：{essenceAnalysis.reuse_scenarios_zh.join(" / ")}</p>
                ) : null}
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
        <section className="thought-layer" aria-label="Personal knowledge layer">
          <div className="thought-layer-header">
            <h3>个人知识判断</h3>
            <span>{card.knowledge_export_status}</span>
          </div>
          <div className="thought-grid">
            {meaningfulThoughtSections.map((section) => (
              <section key={section.title}>
                <h4>{section.title}</h4>
                <p>{section.value}</p>
              </section>
            ))}
            {isModelGeneratedThought && card.pattern_tags.length > 0 ? (
              <section>
                <h4>Pattern tags</h4>
                <p>{card.pattern_tags.join(", ")}</p>
              </section>
            ) : null}
          </div>
        </section>
      ) : card.knowledge_export_status === "needs_review" ? (
        <section className="thought-layer thought-layer-pending" aria-label="Model judgment pending">
          <div className="thought-layer-header">
            <h3>大模型判断尚未生成</h3>
            <span>{card.knowledge_export_status}</span>
          </div>
          <p>真实洞察尚未生成。重新生成 AI 判断后，这里再展示共鸣原因、五维判断和下一步行动。</p>
        </section>
      ) : null}
      <a className="source-link" href={card.source_url} target="_blank" rel="noreferrer">
        Verify original source
      </a>
    </article>
    );
  }

  return renderDefaultCard();
}
