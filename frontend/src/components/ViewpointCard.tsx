import type { ViewpointCard as ViewpointCardType } from "@/lib/types";
import { ScorePill } from "./ScorePill";

type ViewpointCardProps = {
  card: ViewpointCardType;
};

export function ViewpointCard({ card }: ViewpointCardProps) {
  const hasThoughtLayer =
    card.product_implication_zh ||
    card.technical_implication_zh ||
    card.startup_implication_zh ||
    card.reusable_principle ||
    card.decision_notes ||
    card.pattern_tags.length > 0;

  return (
    <article className="viewpoint-card">
      <div className="card-topline">
        <span className={`quote-type quote-${card.quote_type}`}>{card.quote_type}</span>
        <span>{card.review_status}</span>
      </div>
      <p className="person-line">
        {card.person?.name ?? `Person #${card.person_id}`} ·{" "}
        {card.person?.organization ?? "Unknown organization"}
      </p>
      <div className="compact-score-row">
        <ScorePill label="Career" value={card.career_relevance_score} />
        <ScorePill label="Growth" value={card.growth_relevance_score} />
        <ScorePill label="Confidence" value={card.confidence_score} />
      </div>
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
      {hasThoughtLayer ? (
        <section className="thought-layer" aria-label="AI-ROS thought layer">
          <div className="thought-layer-header">
            <h3>AI-ROS thought layer</h3>
            <span>{card.knowledge_export_status}</span>
          </div>
          <div className="thought-grid">
            <section>
              <h4>产品启发</h4>
              <p>{card.product_implication_zh}</p>
            </section>
            <section>
              <h4>技术启发</h4>
              <p>{card.technical_implication_zh}</p>
            </section>
            <section>
              <h4>创业启发</h4>
              <p>{card.startup_implication_zh}</p>
            </section>
            <section>
              <h4>可复用原则</h4>
              <p>{card.reusable_principle}</p>
            </section>
            <section>
              <h4>决策备注</h4>
              <p>{card.decision_notes}</p>
            </section>
            <section>
              <h4>Pattern tags</h4>
              <p>{card.pattern_tags.length > 0 ? card.pattern_tags.join(", ") : "No pattern tags yet."}</p>
            </section>
          </div>
        </section>
      ) : null}
      <a className="source-link" href={card.source_url} target="_blank" rel="noreferrer">
        Verify original source
      </a>
    </article>
  );
}
