import { DataSourceStatus } from "@/components/DataSourceStatus";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getViewpointsWithMeta } from "@/lib/api";
import type { ViewpointCard as ViewpointCardType } from "@/lib/types";

function hasKnowledgeDeposit(card: ViewpointCardType): boolean {
  const knowledgeValue = card.knowledge_deposit_value;
  return (
    ("value_level" in knowledgeValue && knowledgeValue.value_level !== "none") ||
    ("timeless_conclusion_zh" in card.essence_analysis && Boolean(card.essence_analysis.timeless_conclusion_zh.trim())) ||
    Boolean(card.resonance_reason_zh.trim()) ||
    Boolean(card.reusable_principle.trim()) ||
    Boolean(card.decision_notes.trim()) ||
    card.next_actions.length > 0 ||
    card.pattern_tags.length > 0
  );
}

export default async function AiRosPage() {
  const cardsResult = await getViewpointsWithMeta();
  const cards = cardsResult.data.filter(hasKnowledgeDeposit);

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">AI-ROS Knowledge Base</p>
          <h1>把已审核信号沉淀成可复用判断。</h1>
        </div>
        <p>
          这里不做新闻流展示，只保留能转化为原则、行动、模式、决策和个人备注的知识资产。
        </p>
      </section>
      <DataSourceStatus
        apiBaseUrl={cardsResult.apiBaseUrl}
        backendStatus={cardsResult.backendStatus}
        sourceMode={cardsResult.sourceMode}
      />
      <section className="library-filter-strip" aria-label="AI-ROS filters">
        <span>Library: All</span>
        <span>Value: Knowledge-ready</span>
        <span>Dimension: Product / Technical / Learning</span>
      </section>
      <section className="stack">
        {cards.length > 0 ? (
          cards.map((card) => <ViewpointCard key={card.id} card={card} variant="aiRos" />)
        ) : (
          <p className="empty-state">No AI-ROS knowledge cards are ready yet. 先在 Review 中审核并保存有价值的信号。</p>
        )}
      </section>
    </>
  );
}
