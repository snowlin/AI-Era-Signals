import Link from "next/link";
import { getPeople, getReviewQueue, getViewpoints } from "@/lib/api";

export default async function HomePage() {
  const [people, viewpoints, reviewQueue] = await Promise.all([
    getPeople(),
    getViewpoints(),
    getReviewQueue()
  ]);

  const approvedCount = viewpoints.length;
  const pendingCount = reviewQueue.length;
  const peopleCount = people.length;
  const highScoringCount = viewpoints.filter(
    (c) => (c.career_relevance_score ?? 0) >= 80 || (c.growth_relevance_score ?? 0) >= 80
  ).length;

  return (
    <section className="dashboard-hero" aria-labelledby="entry-title">
      <div className="dashboard-banner">
        <p className="kicker">AI Research Operating System (AI-ROS)</p>
        <h1 id="entry-title">AI Thinkers Signal Engine</h1>
        <p>
          持续捕获 Sam Altman、Dario Amodei 等全球 AI 领军人物的最新公开观点，并通过 AI 双重过滤与五维推导，将其转化为可复用的职业、学习、产品与技术决策资产。
        </p>
      </div>

      <div className="stat-grid" aria-label="System statistics">
        <div className="stat-card">
          <span>📡 审核信号</span>
          <strong>{approvedCount}</strong>
          <small>高质量共鸣卡片</small>
        </div>
        <div className="stat-card">
          <span>👤 跟踪人物</span>
          <strong>{peopleCount}</strong>
          <small>行业领袖与研究者</small>
        </div>
        <div className="stat-card">
          <span>⚖️ 待审队列</span>
          <strong>{pendingCount}</strong>
          <small>低置信度待人工核查</small>
        </div>
        <div className="stat-card">
          <span>🔥 高共鸣资产</span>
          <strong>{highScoringCount}</strong>
          <small>得分 ≥80 深度推导</small>
        </div>
      </div>

      <div className="entry-grid">
        <Link className="entry-card" href="/signals">
          <div>
            <span>📡 Read Signals</span>
            <strong>浏览 AI 时代信号</strong>
          </div>
          <p>按人物、信号类型与双语推导深入阅读最新经过验证的观点卡片。</p>
        </Link>
        <Link className="entry-card" href="/ideas">
          <div>
            <span>💡 Review Idea</span>
            <strong>验证我的假设与想法</strong>
          </div>
          <p>输入你的战略或技术假设，让系统匹配全网领袖证据并给出验证建议。</p>
        </Link>
        <Link className="entry-card" href="/ai-ros">
          <div>
            <span>🧠 AI-ROS Asset Hub</span>
            <strong>知识资产与模式库</strong>
          </div>
          <p>沉淀经过五维推导的核心原则 (Reusable Principles) 与架构模式。</p>
        </Link>
        <Link className="entry-card" href="/review">
          <div>
            <span>⚖️ Review Queue</span>
            <strong>观点审核与人机协同</strong>
          </div>
          <p>对低置信度或争议引用进行人工审核，确保所有提取资产保真可信。</p>
        </Link>
      </div>
    </section>
  );
}
