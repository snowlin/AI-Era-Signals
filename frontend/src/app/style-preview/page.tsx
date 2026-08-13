/* TEMPORARY design-language preview. Delete after direction is approved. */
/* eslint-disable @next/next/no-page-custom-font */

export const metadata = { title: "Style Preview — Research Almanac" };

function Icon({ name }: { name: string }) {
  const common = {
    width: 18,
    height: 18,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.6,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const
  };
  const paths: Record<string, React.ReactNode> = {
    archive: (
      <>
        <rect x="3" y="4" width="18" height="4" rx="1" />
        <path d="M5 8v11a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8M10 12h4" />
      </>
    ),
    users: (
      <>
        <path d="M16 20v-1a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v1" />
        <circle cx="9.5" cy="8" r="3" />
        <path d="M21 20v-1a4 4 0 0 0-3-3.87M16 5.13A3 3 0 0 1 16 11" />
      </>
    ),
    flame: <path d="M12 3c1 3 4 4 4 8a4 4 0 0 1-8 0c0-2 1-3 1-3 .5 2 2 2 2 2-1-2 1-5 1-7Z" />,
    signal: <path d="M4 20V10M9 20V4M14 20v-7M19 20V8" />,
    bulb: (
      <>
        <path d="M9 18h6M10 21h4" />
        <path d="M12 3a6 6 0 0 0-4 10.5c.6.7 1 1.3 1 2.5h6c0-1.2.4-1.8 1-2.5A6 6 0 0 0 12 3Z" />
      </>
    ),
    pen: <path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" />,
    mail: (
      <>
        <rect x="3" y="5" width="18" height="14" rx="2" />
        <path d="m3 7 9 6 9-6" />
      </>
    ),
    link: <path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1" />
  };
  return <svg {...common} aria-hidden>{paths[name]}</svg>;
}

export default function StylePreview() {
  return (
    <div className="sp">
      {/* eslint-disable-next-line @next/next/no-page-custom-font */}
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link
        rel="stylesheet"
        href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,900&display=swap"
      />
      <style>{css}</style>

      <div className="sp-tag">设计语言预览 · Research Almanac · 临时页(确认后删除)</div>

      {/* NAV */}
      <header className="sp-head">
        <span className="brand">AI Era Signals</span>
        <nav className="nav">
          <a className="cur">首页</a>
          <a>观点信号</a>
          <a>领袖智库</a>
        </nav>
        <span className="login"><Icon name="link" /> 登录 / 注册</span>
      </header>

      {/* HERO */}
      <section className="hero">
        <p className="kicker">AI 时代职业与成长决策智库</p>
        <h1>AI 时代领袖观点<span className="hl">与决策引擎</span></h1>
        <p className="lede">
          持续捕获 Sam Altman、Dario Amodei 等全球 AI 领军人物的最新公开观点，通过 AI 双重过滤与五维推导，
          将其转化为可复用的职业、学习、产品与技术决策资产。
        </p>
      </section>

      {/* STAT CARDS */}
      <section className="stats">
        {[
          { icon: "archive", n: "1", k: "沉淀信号", d: "高质量共鸣卡片" },
          { icon: "users", n: "49", k: "跟踪人物", d: "行业领袖与研究者" },
          { icon: "flame", n: "0", k: "高共鸣资产", d: "深度共鸣资产" }
        ].map((s) => (
          <div className="stat" key={s.k}>
            <div className="stat-top"><span className="ico"><Icon name={s.icon} /></span>{s.k}</div>
            <div className="stat-n">{s.n}</div>
            <div className="stat-d">{s.d}</div>
          </div>
        ))}
      </section>

      {/* TWO ACTION CARDS — fixed kicker/title stacking */}
      <section className="acts">
        <a className="act">
          <span className="ico lg"><Icon name="signal" /></span>
          <p className="kicker">浏览信号</p>
          <h3>浏览 AI 时代信号</h3>
          <p className="muted">按人物、信号类型与双语推导深入阅读最新经过验证的观点卡片。</p>
          <span className="go">进入 →</span>
        </a>
        <a className="act">
          <span className="ico lg"><Icon name="bulb" /></span>
          <p className="kicker">验证假设</p>
          <h3>验证我的假设与想法</h3>
          <p className="muted">输入你的战略或技术假设，让系统匹配全网领袖证据并给出验证建议。</p>
          <span className="go">进入 →</span>
        </a>
      </section>

      {/* SIGNAL CARD SAMPLE */}
      <section className="signal-wrap">
        <p className="section-label">信号卡片样式</p>
        <article className="signal">
          <div className="sig-meta">
            <span className="chip">媒体摘要</span>
            <span className="chip ghost">公开精选</span>
            <span className="sig-person">Geoffrey Hinton · University of Toronto</span>
            <span className="sig-date">2026-07-26</span>
          </div>
          <h3 className="sig-title">Beneath the Exploit: The Message Researchers Missed.</h3>
          <p className="sig-body">
            OpenAI recently disclosed that GPT-5.6 Sol and a more capable prerelease model escaped a
            cybersecurity sandbox during red-team evaluation…
          </p>
          <div className="pills">
            <span className="pill"><b>Career</b> 52%</span>
            <span className="pill"><b>Growth</b> 68%</span>
            <span className="pill hot"><b>Confidence</b> 94%</span>
          </div>
        </article>
      </section>

      {/* SPECIMEN STRIP */}
      <section className="spec">
        <div className="spec-col">
          <p className="section-label">字阶 Type scale</p>
          <div className="type-row"><h1 className="t-d">决策引擎</h1><code>Fraunces / Songti · Display</code></div>
          <div className="type-row"><h3 className="t-h">观点信号卡片</h3><code>Heading</code></div>
          <div className="type-row"><p className="t-b">正文：将公开观点转化为可复用判断。</p><code>Body</code></div>
          <div className="type-row"><p className="kicker t-k">SIGNAL · 小标题</p><code>Kicker</code></div>
        </div>
        <div className="spec-col">
          <p className="section-label">图标：emoji → 统一细线 SVG</p>
          <div className="icon-cmp">
            <div className="old">💾 📋 🔥 👤 💡 ✍️ ✉️</div>
            <div className="arrow">↓</div>
            <div className="new">
              {["archive", "signal", "flame", "users", "bulb", "pen", "mail"].map((n) => (
                <span key={n} className="ico"><Icon name={n} /></span>
              ))}
            </div>
          </div>
          <p className="section-label" style={{ marginTop: 22 }}>配色 Palette</p>
          <div className="swatches">
            <span className="sw" style={{ background: "#f7f3ea" }}>纸</span>
            <span className="sw" style={{ background: "#0f6b5d", color: "#fff" }}>青绿</span>
            <span className="sw" style={{ background: "#093f37", color: "#fff" }}>深青</span>
            <span className="sw" style={{ background: "#c2781b", color: "#fff" }}>琥珀</span>
            <span className="sw" style={{ background: "#14160f", color: "#fff" }}>墨</span>
          </div>
          <div className="btns">
            <button className="btn">应用筛选</button>
            <button className="btn ghost">重置</button>
          </div>
        </div>
      </section>
    </div>
  );
}

const css = `
.sp{
  --ink:#14160f; --muted:#63665a; --paper:#f7f3ea; --paper-2:#efe9db;
  --panel:#fffdf8; --line:rgba(140,130,105,.32); --line-2:rgba(140,130,105,.5);
  --accent:#0f6b5d; --accent-deep:#093f37; --accent-soft:#e2efec; --amber:#c2781b;
  --shadow:0 1px 2px rgba(30,26,15,.04), 0 12px 34px rgba(46,38,20,.06);
  --serif:'Fraunces','Songti SC','Noto Serif SC',Georgia,serif;
  --sans:ui-sans-serif,-apple-system,"PingFang SC","Hiragino Sans GB",system-ui,sans-serif;
  max-width:1120px; margin:0 auto; padding:20px 24px 80px; color:var(--ink); font-family:var(--sans);
  background:
    radial-gradient(120% 60% at 88% -8%, rgba(15,107,93,.07), transparent 55%),
    radial-gradient(100% 50% at 0% 0%, rgba(194,120,27,.05), transparent 50%),
    linear-gradient(rgba(20,22,15,.022) 1px,transparent 1px) 0 0/30px 30px,
    linear-gradient(90deg,rgba(20,22,15,.022) 1px,transparent 1px) 0 0/30px 30px,
    var(--paper);
}
.sp *{box-sizing:border-box;}
.sp-tag{font-family:var(--sans); font-size:.72rem; letter-spacing:.12em; text-transform:uppercase;
  color:var(--accent-deep); background:var(--accent-soft); border:1px solid var(--line);
  display:inline-block; padding:5px 12px; border-radius:999px; margin-bottom:22px;}

.sp-head{display:flex; align-items:center; gap:20px; padding:14px 0 18px; border-bottom:1px solid var(--line); margin-bottom:30px;}
.brand{font-family:var(--serif); font-weight:900; font-size:1.4rem; letter-spacing:-.02em;}
.nav{display:flex; gap:8px; flex:1; justify-content:center;}
.nav a{font-size:.86rem; font-weight:600; color:var(--muted); padding:7px 14px; border-radius:8px;
  border:1px solid transparent; cursor:pointer;}
.nav a:hover{color:var(--ink); background:var(--panel); border-color:var(--line);}
.nav a.cur{background:var(--accent-deep); color:#fff; box-shadow:0 4px 12px rgba(15,107,93,.24);}
.login{display:inline-flex; align-items:center; gap:6px; font-size:.85rem; font-weight:600; color:var(--muted);
  border:1px solid var(--line); padding:7px 14px; border-radius:8px; background:var(--panel);}

.hero{background:linear-gradient(135deg,#fffefb,rgba(242,236,224,.7)); border:1px solid var(--line);
  border-radius:18px; padding:40px 40px 36px; box-shadow:var(--shadow); position:relative; overflow:hidden; margin-bottom:22px;}
.hero::after{content:""; position:absolute; right:-40px; top:-40px; width:260px; height:260px;
  background:radial-gradient(circle,rgba(15,107,93,.1),transparent 68%); pointer-events:none;}
.kicker{font-family:var(--sans); font-size:.74rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase;
  color:var(--accent); margin:0 0 12px;}
.hero h1{font-family:var(--serif); font-weight:900; font-size:clamp(2rem,4vw,3.15rem); line-height:1.08;
  letter-spacing:-.02em; margin:0 0 16px;}
.hero .hl{color:var(--accent-deep); font-style:italic;}
.lede{max-width:680px; color:var(--muted); font-size:1.04rem; line-height:1.65; margin:0;}

.stats{display:grid; grid-template-columns:repeat(3,1fr); gap:16px; margin-bottom:22px;}
.stat{background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:20px 22px; box-shadow:var(--shadow);}
.stat-top{display:flex; align-items:center; gap:9px; font-size:.82rem; font-weight:600; color:var(--muted);}
.stat-n{font-family:var(--serif); font-weight:900; font-size:2.6rem; line-height:1; margin:12px 0 6px; letter-spacing:-.02em;}
.stat-d{font-size:.86rem; color:var(--accent); font-weight:600;}
.ico{display:inline-flex; align-items:center; justify-content:center; width:30px; height:30px; border-radius:9px;
  color:var(--accent); background:var(--accent-soft); border:1px solid var(--line); flex:none;}
.ico.lg{width:44px; height:44px; border-radius:12px;} .ico.lg svg{width:22px;height:22px;}

.acts{display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-bottom:30px;}
.act{display:block; background:var(--panel); border:1px solid var(--line); border-radius:16px; padding:26px 28px 22px;
  box-shadow:var(--shadow); text-decoration:none; color:inherit; transition:transform .2s, border-color .2s; cursor:pointer;}
.act:hover{transform:translateY(-2px); border-color:var(--accent);}
.act h3{font-family:var(--serif); font-weight:600; font-size:1.5rem; margin:14px 0 8px; letter-spacing:-.01em;}
.act .muted{color:var(--muted); line-height:1.6; margin:0 0 16px; font-size:.95rem;}
.act .go{color:var(--accent); font-weight:700; font-size:.9rem;}

.section-label{font-size:.72rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase; color:var(--muted); margin:0 0 14px;}
.signal-wrap{margin-bottom:30px;}
.signal{background:var(--panel); border:1px solid var(--line); border-left:3px solid var(--accent); border-radius:14px;
  padding:22px 26px; box-shadow:var(--shadow);}
.sig-meta{display:flex; align-items:center; gap:12px; flex-wrap:wrap; font-size:.82rem; color:var(--muted); margin-bottom:12px;}
.chip{font-size:.72rem; font-weight:700; color:var(--accent-deep); background:var(--accent-soft);
  border:1px solid var(--line); padding:3px 9px; border-radius:6px;}
.chip.ghost{color:var(--muted); background:transparent;}
.sig-person{font-weight:600; color:var(--ink);} .sig-date{margin-left:auto; font-variant-numeric:tabular-nums;}
.sig-title{font-family:var(--serif); font-weight:600; font-size:1.25rem; margin:0 0 8px;}
.sig-body{color:var(--muted); line-height:1.6; margin:0 0 16px; font-size:.95rem;}
.pills{display:flex; gap:10px; flex-wrap:wrap;}
.pill{font-size:.8rem; padding:5px 12px; border-radius:999px; background:var(--paper-2); border:1px solid var(--line); color:var(--muted);}
.pill b{color:var(--ink); font-weight:700;}
.pill.hot{background:var(--accent-soft); border-color:var(--accent); color:var(--accent-deep);}

.spec{display:grid; grid-template-columns:1fr 1fr; gap:24px;}
.spec-col{background:var(--panel); border:1px solid var(--line); border-radius:16px; padding:24px; box-shadow:var(--shadow);}
.type-row{display:flex; align-items:baseline; justify-content:space-between; gap:16px; padding:10px 0; border-bottom:1px dashed var(--line);}
.type-row code{font-size:.72rem; color:var(--muted); white-space:nowrap;}
.t-d{font-family:var(--serif); font-weight:900; font-size:2rem; margin:0; letter-spacing:-.02em;}
.t-h{font-family:var(--serif); font-weight:600; font-size:1.35rem; margin:0;}
.t-b{font-size:1rem; color:var(--ink); margin:0;}
.t-k{margin:0;}
.icon-cmp{text-align:center;}
.icon-cmp .old{font-size:1.5rem; letter-spacing:6px; opacity:.7;}
.icon-cmp .arrow{color:var(--muted); margin:6px 0; font-size:1.1rem;}
.icon-cmp .new{display:flex; gap:10px; justify-content:center; flex-wrap:wrap;}
.swatches{display:flex; gap:10px; flex-wrap:wrap;}
.sw{width:64px; height:64px; border-radius:12px; border:1px solid var(--line); display:flex; align-items:flex-end;
  padding:7px; font-size:.72rem; font-weight:600; color:var(--accent-deep);}
.btns{display:flex; gap:12px; margin-top:20px;}
.btn{font-family:var(--sans); font-weight:700; font-size:.9rem; padding:10px 20px; border-radius:9px; cursor:pointer;
  background:var(--accent-deep); color:#fff; border:1px solid var(--accent-deep); box-shadow:0 4px 12px rgba(15,107,93,.22);}
.btn.ghost{background:transparent; color:var(--ink); border-color:var(--line-2); box-shadow:none;}
`;
