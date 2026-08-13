import Link from "next/link";
import { getPeople, getViewpoints } from "@/lib/api";
import { Icon } from "@/components/Icon";

export default async function HomePage() {
  const [people, viewpoints] = await Promise.all([
    getPeople(),
    getViewpoints()
  ]);

  const approvedCount = viewpoints.length;
  const peopleCount = people.length;
  const highScoringCount = viewpoints.filter(
    (c) => (c.career_relevance_score ?? 0) >= 80 || (c.growth_relevance_score ?? 0) >= 80
  ).length;

  return (
    <section className="dashboard-hero" aria-labelledby="entry-title">
      <div className="dashboard-banner">
        <p className="kicker">AI 时代职业与成长决策智库</p>
        <h1 id="entry-title">AI 时代领袖观点与决策引擎</h1>
        <p>
          持续捕获 Sam Altman、Dario Amodei 等全球 AI 领军人物的最新公开观点，并通过 AI 双重过滤与五维推导，将其转化为可复用的职业、学习、产品与技术决策资产。
        </p>
      </div>

      <div className="stat-grid" aria-label="System statistics">
        <div className="stat-card">
          <span><i className="icon-badge"><Icon name="signal" /></i>沉淀信号</span>
          <strong>{approvedCount}</strong>
          <small>高质量共鸣卡片</small>
        </div>
        <div className="stat-card">
          <span><i className="icon-badge"><Icon name="users" /></i>跟踪人物</span>
          <strong>{peopleCount}</strong>
          <small>行业领袖与研究者</small>
        </div>
        <div className="stat-card">
          <span><i className="icon-badge"><Icon name="flame" /></i>高共鸣资产</span>
          <strong>{highScoringCount}</strong>
          <small>深度共鸣资产</small>
        </div>
      </div>

      <div className="entry-grid">
        <Link className="entry-card" href="/signals">
          <div>
            <i className="icon-badge lg"><Icon name="signal" size={22} /></i>
            <span>浏览信号</span>
            <strong>浏览 AI 时代信号</strong>
          </div>
          <p>按人物、信号类型与双语推导深入阅读最新经过验证的观点卡片。</p>
          <span className="card-go">进入 →</span>
        </Link>
        <Link className="entry-card" href="/ideas">
          <div>
            <i className="icon-badge lg"><Icon name="bulb" size={22} /></i>
            <span>验证假设</span>
            <strong>验证我的假设与想法</strong>
          </div>
          <p>输入你的战略或技术假设，让系统匹配全网领袖证据并给出验证建议。</p>
          <span className="card-go">进入 →</span>
        </Link>
        <Link className="entry-card" href="/ai-ros">
          <div>
            <i className="icon-badge lg"><Icon name="layers" size={22} /></i>
            <span>AI-ROS Asset Hub</span>
            <strong>知识资产与模式库</strong>
          </div>
          <p>沉淀经过五维推导的核心原则 (Reusable Principles) 与架构模式。</p>
          <span className="card-go">进入 →</span>
        </Link>
      </div>
    </section>
  );
}
