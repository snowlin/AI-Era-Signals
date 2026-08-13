"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { User, UserQuotaStatus } from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function ProfilePage() {
  const router = useRouter();
  const [token, setToken] = useState<string>("");
  const [user, setUser] = useState<User | null>(null);
  const [quota, setQuota] = useState<UserQuotaStatus | null>(null);

  const [displayName, setDisplayName] = useState("");
  const [customApiKey, setCustomApiKey] = useState("");

  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);

  useEffect(() => {
    const savedToken = localStorage.getItem("ai_signals_token") ?? "";
    setToken(savedToken);
    if (!savedToken) {
      setInitialLoading(false);
      return;
    }
    fetchUserData(savedToken);
  }, []);

  async function fetchUserData(jwtToken: string) {
    try {
      const meResp = await fetch(`${API_BASE_URL}/user/me?token=${encodeURIComponent(jwtToken)}`);
      if (meResp.ok) {
        const userData: User = await meResp.json();
        setUser(userData);
        setDisplayName(userData.display_name);
      } else {
        localStorage.removeItem("ai_signals_token");
        setToken("");
        setUser(null);
        setQuota(null);
        setInitialLoading(false);
        return;
      }

      const quotaResp = await fetch(`${API_BASE_URL}/user/quota?token=${encodeURIComponent(jwtToken)}`);
      if (quotaResp.ok) {
        const quotaData: UserQuotaStatus = await quotaResp.json();
        setQuota(quotaData);
      }
    } catch {
      // Backend unreachable fallback
    } finally {
      setInitialLoading(false);
    }
  }

  async function handleSaveProfile(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg("");
    setSuccessMsg("");
    setLoading(true);

    try {
      const resp = await fetch(`${API_BASE_URL}/user/profile?token=${encodeURIComponent(token)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ display_name: displayName }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || "更新昵称失败");
      }
      setUser(data);
      setSuccessMsg("个人昵称保存成功！");
      // Trigger header refresh event
      window.dispatchEvent(new Event("user-profile-updated"));
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "更新遇到错误");
    } finally {
      setLoading(false);
    }
  }

  async function handleSaveApiKey(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg("");
    setSuccessMsg("");
    setLoading(true);

    try {
      const resp = await fetch(`${API_BASE_URL}/user/custom-key?token=${encodeURIComponent(token)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ custom_api_key: customApiKey }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || "保存 API Key 失败");
      }
      setUser(data);
      setSuccessMsg("个人 API Key 绑定成功！已解锁无限分析。");
      fetchUserData(token);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "保存遇到错误");
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    localStorage.removeItem("ai_signals_token");
    setToken("");
    setUser(null);
    setQuota(null);
    window.dispatchEvent(new Event("user-profile-updated"));
    router.push("/");
  }

  if (initialLoading) {
    return (
      <div style={{ padding: "40px 0", textAlign: "center", color: "var(--muted)" }}>
        正在加载个人中心数据...
      </div>
    );
  }

  if (!user) {
    return (
      <section className="page-heading">
        <div>
          <p className="kicker">个人中心</p>
          <h1>请先登录账号</h1>
        </div>
        <p style={{ marginTop: "12px", color: "var(--muted)" }}>
          你需要先登录或注册账号才能管理个人中心与查看配额。请点击页面右上角<b>“登录 / 注册”</b>按钮。
        </p>
      </section>
    );
  }

  const quotaPercent = quota ? Math.min(100, Math.round((quota.used_ai_quota / quota.monthly_ai_quota) * 100)) : 0;

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Account Center</p>
          <h1>个人中心与配额管理</h1>
        </div>
        <p>管理你的个人基本信息、配额使用进度以及个人 API Key 设置。</p>
      </section>

      {errorMsg && (
        <div
          style={{
            padding: "12px 16px",
            backgroundColor: "var(--red-light)",
            color: "var(--red)",
            borderRadius: "var(--radius-sm)",
            fontSize: "0.9rem",
            marginBottom: "20px",
            border: "1px solid rgba(184, 67, 49, 0.3)",
          }}
        >
          ⚠️ {errorMsg}
        </div>
      )}

      {successMsg && (
        <div
          style={{
            padding: "12px 16px",
            backgroundColor: "var(--green-light)",
            color: "var(--green)",
            borderRadius: "var(--radius-sm)",
            fontSize: "0.9rem",
            marginBottom: "20px",
            border: "1px solid rgba(45, 138, 78, 0.3)",
          }}
        >
          ✅ {successMsg}
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))", gap: "24px" }}>
        {/* 0. 个人工作台入口 */}
        <section
          style={{
            backgroundColor: "var(--panel)",
            borderRadius: "var(--radius-md)",
            padding: "24px",
            border: "1px solid var(--line)",
            boxShadow: "var(--shadow-sm)",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div>
            <h2 style={{ fontFamily: "Georgia, serif", fontSize: "1.2rem", marginTop: 0, marginBottom: "16px", color: "var(--ink)" }}>
              个人工作台
            </h2>
            <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--muted)", lineHeight: "1.55" }}>
              每日简报基于你的保存、待筛选候选信号和个人知识库归类生成，适合作为个人复盘入口。
            </p>
          </div>
          <div style={{ display: "flex", gap: "12px", flexWrap: "wrap", marginTop: "20px" }}>
            <Link
              href="/reports/daily"
              style={{
                padding: "10px 16px",
                backgroundColor: "var(--accent-strong)",
                color: "#ffffff",
                borderRadius: "var(--radius-sm)",
                fontSize: "0.88rem",
                fontWeight: 700,
                textDecoration: "none",
                boxShadow: "var(--shadow-sm)",
              }}
            >
              我的每日简报
            </Link>
            <Link
              href="/ai-ros"
              style={{
                padding: "10px 16px",
                backgroundColor: "var(--paper)",
                color: "var(--accent-strong)",
                border: "1px solid var(--line)",
                borderRadius: "var(--radius-sm)",
                fontSize: "0.88rem",
                fontWeight: 700,
                textDecoration: "none",
              }}
            >
              我的知识库
            </Link>
            <Link
              href="/review"
              style={{
                padding: "10px 16px",
                backgroundColor: "var(--paper)",
                color: "var(--accent-strong)",
                border: "1px solid var(--line)",
                borderRadius: "var(--radius-sm)",
                fontSize: "0.88rem",
                fontWeight: 700,
                textDecoration: "none",
              }}
            >
              候选信号收件箱
            </Link>
          </div>
        </section>

        {/* 1. 个人基本资料 */}
        <section
          style={{
            backgroundColor: "var(--panel)",
            borderRadius: "var(--radius-md)",
            padding: "24px",
            border: "1px solid var(--line)",
            boxShadow: "var(--shadow-sm)",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div>
            <h2 style={{ fontFamily: "Georgia, serif", fontSize: "1.2rem", marginTop: 0, marginBottom: "16px", color: "var(--ink)" }}>
              👤 个人资料
            </h2>

            <form id="profile-form" onSubmit={handleSaveProfile} style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
              <div>
                <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                  登录邮箱 (只读)
                </label>
                <input
                  type="text"
                  disabled
                  value={user.email}
                  style={{
                    width: "100%",
                    padding: "10px 12px",
                    borderRadius: "var(--radius-sm)",
                    border: "1px solid var(--line)",
                    backgroundColor: "var(--paper)",
                    color: "var(--muted)",
                    fontSize: "0.9rem",
                  }}
                />
              </div>

              <div>
                <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                  用户昵称
                </label>
                <input
                  type="text"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="设置个性昵称"
                  style={{
                    width: "100%",
                    padding: "10px 12px",
                    borderRadius: "var(--radius-sm)",
                    border: "1px solid var(--line)",
                    backgroundColor: "var(--panel)",
                    color: "var(--ink)",
                    fontSize: "0.9rem",
                  }}
                />
              </div>

              <div>
                <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--muted)", display: "block", marginBottom: "6px" }}>
                  注册时间
                </label>
                <div style={{ fontSize: "0.85rem", color: "var(--muted)" }}>
                  {new Date(user.created_at).toLocaleDateString("zh-CN", { year: "numeric", month: "long", day: "numeric" })}
                </div>
              </div>
            </form>
          </div>

          <button
            type="submit"
            form="profile-form"
            disabled={loading}
            style={{
              marginTop: "20px",
              padding: "10px 16px",
              backgroundColor: "var(--accent-strong)",
              color: "#ffffff",
              border: "none",
              borderRadius: "var(--radius-sm)",
              fontSize: "0.88rem",
              fontWeight: 700,
              cursor: "pointer",
              boxShadow: "var(--shadow-sm)",
              alignSelf: "flex-start",
            }}
          >
            {loading ? "保存中..." : "保存修改"}
          </button>
        </section>

        {/* 2. 配额与套餐权益 */}
        <section
          style={{
            backgroundColor: "var(--panel)",
            borderRadius: "var(--radius-md)",
            padding: "24px",
            border: "1px solid var(--line)",
            boxShadow: "var(--shadow-sm)",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div>
            <h2 style={{ fontFamily: "Georgia, serif", fontSize: "1.2rem", marginTop: 0, marginBottom: "16px", color: "var(--ink)" }}>
              📊 套餐与 AI 分析配额
            </h2>

            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "16px" }}>
              <span style={{ fontSize: "0.9rem", color: "var(--muted)" }}>当前套餐</span>
              <span
                style={{
                  fontSize: "0.78rem",
                  fontWeight: 800,
                  padding: "3px 10px",
                  background: user.is_admin ? "var(--amber)" : "var(--accent-strong)",
                  color: "#ffffff",
                  borderRadius: "999px",
                  letterSpacing: "0.06em",
                }}
              >
                {user.is_admin ? "ADMIN 极客特权" : `${user.plan.toUpperCase()} 套餐`}
              </span>
            </div>

            {quota && (
              <div style={{ marginBottom: "20px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.88rem", marginBottom: "8px" }}>
                  <span>本月免费配额情况</span>
                  <strong>
                    {user.is_admin || quota.plan_name === "admin"
                      ? "无限次 (∞)"
                      : `${quota.used_ai_quota} / ${quota.monthly_ai_quota} 次`}
                  </strong>
                </div>

                {/* Progress bar */}
                <div
                  style={{
                    width: "100%",
                    height: "10px",
                    backgroundColor: "var(--paper)",
                    borderRadius: "999px",
                    overflow: "hidden",
                    border: "1px solid var(--line)",
                  }}
                >
                  <div
                    style={{
                      width: `${user.is_admin || quota.plan_name === "admin" ? 100 : quotaPercent}%`,
                      height: "100%",
                      backgroundColor: quota.is_exceeded ? "var(--red)" : "var(--accent-strong)",
                      transition: "width 0.3s ease",
                    }}
                  />
                </div>

                {user.is_admin ? (
                  <div style={{ marginTop: "10px", fontSize: "0.82rem", color: "var(--accent-strong)", fontWeight: 700 }}>
                    👑 管理员极客特权：已解锁无限制 AI 观点生成与审查能力。
                  </div>
                ) : user.custom_api_key_set ? (
                  <div style={{ marginTop: "10px", fontSize: "0.82rem", color: "var(--green)", fontWeight: 700 }}>
                    个人 Key 已启用，AI 分析不再受免费额度限制。
                  </div>
                ) : quota.is_exceeded ? (
                  <div style={{ marginTop: "10px", fontSize: "0.82rem", color: "var(--red)", fontWeight: 700 }}>
                    ⚠️ 免费 AI 分析额度已用完。可以在下方绑定个人 API Key 解锁无限分析。
                  </div>
                ) : (
                  <div style={{ marginTop: "8px", fontSize: "0.8rem", color: "var(--muted)" }}>
                    剩余 {quota.remaining_ai_quota} 次免费生成配额，每月自动刷新。
                  </div>
                )}
              </div>
            )}
          </div>

          <div
            style={{
              padding: "12px 14px",
              backgroundColor: "var(--paper)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--line)",
              fontSize: "0.82rem",
              color: "var(--ink)",
              lineHeight: "1.5",
              marginTop: "16px",
            }}
          >
            💡 <b>早鸟 Pro 提示：</b> 绑定个人 Key 或升阶早鸟会员可享受无限制 AI 五维分析推导。
          </div>
        </section>

        {/* 3. 个人 Key 设置 */}
        <section
          style={{
            backgroundColor: "var(--panel)",
            borderRadius: "var(--radius-md)",
            padding: "24px",
            border: "1px solid var(--line)",
            boxShadow: "var(--shadow-sm)",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div>
            <h2 style={{ fontFamily: "Georgia, serif", fontSize: "1.2rem", marginTop: 0, marginBottom: "16px", color: "var(--ink)" }}>
              🔑 绑定个人 API Key (DeepSeek / OpenAI)
            </h2>

            <form id="key-form" onSubmit={handleSaveApiKey} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <label style={{ fontSize: "0.85rem", color: "var(--muted)", lineHeight: "1.4" }}>
                绑定后可解除免费额度限制，适合高频 AI 分析与推导。
              </label>
              <input
                type="password"
                value={customApiKey}
                onChange={(e) => setCustomApiKey(e.target.value)}
                placeholder={user.custom_api_key_set ? "•••••••••••• (已绑定个人 Key)" : "输入你的 sk-..."}
                style={{
                  width: "100%",
                  padding: "10px 12px",
                  borderRadius: "var(--radius-sm)",
                  border: "1px solid var(--line)",
                  backgroundColor: "var(--paper)",
                  color: "var(--ink)",
                  fontSize: "0.9rem",
                }}
              />
            </form>
          </div>

          <div style={{ display: "flex", gap: "12px", alignItems: "center", marginTop: "20px" }}>
            <button
              type="submit"
              form="key-form"
              disabled={loading}
              style={{
                padding: "10px 18px",
                backgroundColor: "var(--accent-strong)",
                color: "#ffffff",
                border: "none",
                borderRadius: "var(--radius-sm)",
                fontSize: "0.88rem",
                fontWeight: 700,
                cursor: "pointer",
                boxShadow: "var(--shadow-sm)",
              }}
            >
              保存 API Key
            </button>
            {user.custom_api_key_set && (
              <span style={{ fontSize: "0.82rem", color: "var(--green)", fontWeight: 700 }}>
                ✅ 已绑定个人 Key
              </span>
            )}
          </div>
        </section>

        {/* 4. 账号安全与退出登录 */}
        <section
          style={{
            backgroundColor: "var(--panel)",
            borderRadius: "var(--radius-md)",
            padding: "24px",
            border: "1px solid var(--line)",
            boxShadow: "var(--shadow-sm)",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div>
            <h2 style={{ fontFamily: "Georgia, serif", fontSize: "1.2rem", marginTop: 0, marginBottom: "16px", color: "var(--ink)" }}>
              🛡️ 账号安全与会话
            </h2>
            <p style={{ margin: "0 0 12px", fontSize: "0.88rem", color: "var(--ink)", fontWeight: 600 }}>
              会话保障说明
            </p>
            <p style={{ margin: 0, fontSize: "0.82rem", color: "var(--muted)", lineHeight: "1.5" }}>
              当前账号运行在安全会话环境中。退出登录后，本地登录 Token 将被安全清理，需再次输入凭据登录。
            </p>
          </div>

          <div style={{ marginTop: "20px" }}>
            <button
              type="button"
              onClick={handleLogout}
              style={{
                padding: "10px 20px",
                backgroundColor: "var(--red-light)",
                color: "var(--red)",
                border: "1px solid rgba(184, 67, 49, 0.3)",
                borderRadius: "var(--radius-sm)",
                fontSize: "0.88rem",
                fontWeight: 700,
                cursor: "pointer",
              }}
            >
              🚪 退出当前登录
            </button>
          </div>
        </section>
      </div>
    </>
  );
}
