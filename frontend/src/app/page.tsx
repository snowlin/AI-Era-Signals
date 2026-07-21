import Link from "next/link";

export default function HomePage() {
  return (
    <section className="entry-page" aria-labelledby="entry-title">
      <div className="entry-heading">
        <p className="kicker">AI-ROS Signal Engine</p>
        <h1 id="entry-title">Choose how you want to think today.</h1>
        <p>
          Read verified public AI signals, or start from your own idea and ask the system what evidence is needed.
        </p>
      </div>
      <div className="entry-grid">
        <Link className="entry-card" href="/signals">
          <span>Read Signals</span>
          <strong>读信息</strong>
          <p>查看已抓取、已分析、可审核的 AI 人物信号。</p>
        </Link>
        <Link className="entry-card" href="/ideas">
          <span>Review Idea</span>
          <strong>验证想法</strong>
          <p>输入一个想法，让系统拆解假设、匹配已有证据，并告诉你下一步该查什么。</p>
        </Link>
      </div>
    </section>
  );
}
