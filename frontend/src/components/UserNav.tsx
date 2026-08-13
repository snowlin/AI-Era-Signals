"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Icon } from "@/components/Icon";
import type { TokenResponse, User, UserQuotaStatus } from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

type AuthActionResponse = {
  message: string;
  email?: string | null;
  dev_verification_url?: string;
  dev_verification_token?: string;
  dev_reset_url?: string;
  dev_reset_token?: string;
};

function notifyAuthChanged() {
  window.dispatchEvent(new Event("user-auth-changed"));
}

function generateRandomCaptcha(): string {
  const chars = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"; // exclude easily confused chars (0, O, 1, I)
  let code = "";
  for (let i = 0; i < 4; i++) {
    code += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return code;
}

export function UserNav() {
  const [token, setToken] = useState<string>("");
  const [user, setUser] = useState<User | null>(null);
  const [quota, setQuota] = useState<UserQuotaStatus | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<"login" | "register" | "verify" | "forgot">("login");

  // Form Fields
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [inputCaptcha, setInputCaptcha] = useState("");
  const [captchaCode, setCaptchaCode] = useState("");
  const [verificationToken, setVerificationToken] = useState("");
  const [passwordResetLink, setPasswordResetLink] = useState("");

  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [loading, setLoading] = useState(false);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  function resetAuthFeedback() {
    setErrorMsg("");
    setSuccessMsg("");
    setLoading(false);
  }

  function clearSensitiveAuthFields() {
    setPassword("");
    setConfirmPassword("");
    setInputCaptcha("");
    setPasswordResetLink("");
  }

  function openAuthModal(tab: "login" | "register" | "forgot" = "login") {
    setActiveTab(tab);
    resetAuthFeedback();
    clearSensitiveAuthFields();
    setIsOpen(true);
  }

  function closeAuthModal() {
    resetAuthFeedback();
    clearSensitiveAuthFields();
    setIsOpen(false);
  }

  function switchAuthTab(tab: "login" | "register" | "forgot" | "verify") {
    setActiveTab(tab);
    resetAuthFeedback();
    refreshCaptcha();
  }

  const drawCaptcha = useCallback((code: string) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Background
    ctx.fillStyle = "#f9f6f0";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Interference noise lines
    for (let i = 0; i < 4; i++) {
      ctx.strokeStyle = `rgba(15, 107, 93, ${0.15 + Math.random() * 0.25})`;
      ctx.lineWidth = 1 + Math.random();
      ctx.beginPath();
      ctx.moveTo(Math.random() * canvas.width, Math.random() * canvas.height);
      ctx.lineTo(Math.random() * canvas.width, Math.random() * canvas.height);
      ctx.stroke();
    }

    // Render characters
    const colors = ["#08473e", "#0f6b5d", "#c2781b", "#2d8a4e", "#141613"];
    ctx.font = "bold 20px -apple-system, monospace";
    ctx.textBaseline = "middle";

    for (let i = 0; i < code.length; i++) {
      const char = code[i];
      const color = colors[Math.floor(Math.random() * colors.length)];
      const x = 16 + i * 20;
      const y = canvas.height / 2 + (Math.random() * 4 - 2);
      const angle = (Math.random() * 30 - 15) * (Math.PI / 180);

      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angle);
      ctx.fillStyle = color;
      ctx.fillText(char, 0, 0);
      ctx.restore();
    }
  }, []);

  const refreshCaptcha = useCallback(() => {
    const newCode = generateRandomCaptcha();
    setCaptchaCode(newCode);
    setInputCaptcha("");
    setTimeout(() => drawCaptcha(newCode), 50);
  }, [drawCaptcha]);

  const fetchUserData = useCallback(async (jwtToken: string) => {
    try {
      const meResp = await fetch(`${API_BASE_URL}/user/me?token=${encodeURIComponent(jwtToken)}`);
      if (meResp.ok) {
        const userData: User = await meResp.json();
        setUser(userData);
      } else {
        localStorage.removeItem("ai_signals_token");
        notifyAuthChanged();
        setToken("");
        setUser(null);
        setQuota(null);
        return;
      }

      const quotaResp = await fetch(`${API_BASE_URL}/user/quota?token=${encodeURIComponent(jwtToken)}`);
      if (quotaResp.ok) {
        const quotaData: UserQuotaStatus = await quotaResp.json();
        setQuota(quotaData);
      }
    } catch {
      // Backend unreachable fallback
    }
  }, []);

  useEffect(() => {
    const savedToken = localStorage.getItem("ai_signals_token") ?? "";
    setToken(savedToken);
    if (savedToken) {
      fetchUserData(savedToken);
    }

    const handleProfileUpdate = () => {
      const currentToken = localStorage.getItem("ai_signals_token") ?? "";
      if (currentToken) {
        fetchUserData(currentToken);
      } else {
        setUser(null);
        setQuota(null);
        resetAuthFeedback();
        clearSensitiveAuthFields();
      }
    };

    window.addEventListener("user-profile-updated", handleProfileUpdate);
    return () => window.removeEventListener("user-profile-updated", handleProfileUpdate);
  }, [fetchUserData]);

  useEffect(() => {
    if (isOpen && !user) {
      refreshCaptcha();
    }
  }, [isOpen, user, refreshCaptcha]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    resetAuthFeedback();

    // Validate Captcha
    if (inputCaptcha.trim().toUpperCase() !== captchaCode.toUpperCase()) {
      setErrorMsg("验证码不正确，请重新输入");
      refreshCaptcha();
      return;
    }

    setLoading(true);

    try {
      const resp = await fetch(`${API_BASE_URL}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || "登录失败，请核对邮箱和密码");
      }
      const tokenResp: TokenResponse = data;
      localStorage.setItem("ai_signals_token", tokenResp.access_token);
      notifyAuthChanged();
      setToken(tokenResp.access_token);
      setUser(tokenResp.user);
      setSuccessMsg("登录成功！");
      setTimeout(() => setIsOpen(false), 800);
      fetchUserData(tokenResp.access_token);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "登录遇到错误");
      refreshCaptcha();
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    resetAuthFeedback();

    // Password Confirmation
    if (password !== confirmPassword) {
      setErrorMsg("两次输入的密码不一致，请重新核对");
      return;
    }

    if (password.length < 6) {
      setErrorMsg("密码长度不能少于 6 位");
      return;
    }

    // Validate Captcha
    if (inputCaptcha.trim().toUpperCase() !== captchaCode.toUpperCase()) {
      setErrorMsg("验证码不正确，请重新输入");
      refreshCaptcha();
      return;
    }

    setLoading(true);

    try {
      const resp = await fetch(`${API_BASE_URL}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, display_name: displayName }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || "注册失败");
      }
      const result: AuthActionResponse = data;
      setVerificationToken(result.dev_verification_token ?? "");
      setSuccessMsg(result.dev_verification_url ? `${result.message} 开发模式可直接使用下方验证链接。` : result.message);
      setActiveTab("verify");
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "注册遇到错误");
      refreshCaptcha();
    } finally {
      setLoading(false);
    }
  }

  async function handleVerifyEmail(e: React.FormEvent) {
    e.preventDefault();
    resetAuthFeedback();
    if (!verificationToken.trim()) {
      setErrorMsg("请输入邮箱验证 token，或点击邮件中的验证链接。");
      return;
    }
    setLoading(true);

    try {
      const resp = await fetch(`${API_BASE_URL}/auth/verify-email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: verificationToken.trim() }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || "邮箱验证失败");
      }
      const tokenResp: TokenResponse = data;
      localStorage.setItem("ai_signals_token", tokenResp.access_token);
      notifyAuthChanged();
      setToken(tokenResp.access_token);
      setUser(tokenResp.user);
      setSuccessMsg("邮箱验证成功，已登录。");
      setTimeout(() => closeAuthModal(), 800);
      fetchUserData(tokenResp.access_token);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "邮箱验证遇到错误");
    } finally {
      setLoading(false);
    }
  }

  function handleForgotPassword() {
    switchAuthTab("forgot");
  }

  async function handleRequestPasswordReset(e: React.FormEvent) {
    e.preventDefault();
    resetAuthFeedback();
    setLoading(true);

    try {
      const resp = await fetch(`${API_BASE_URL}/auth/password-reset/request`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      const data: AuthActionResponse = await resp.json();
      if (!resp.ok) {
        throw new Error(data.message || "重置请求失败");
      }
      setPasswordResetLink(data.dev_reset_url ?? "");
      setSuccessMsg(
        data.dev_reset_url
          ? `${data.message} 开发模式下方展示的是模拟邮件里的重置链接。`
          : "如果该邮箱已注册且已验证，我们会发送密码重置邮件。"
      );
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "重置请求遇到错误");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ position: "relative", display: "inline-flex", alignItems: "center", flexShrink: 0, whiteSpace: "nowrap" }}>
      {user ? (
        <Link
          href="/profile"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "8px",
            padding: "7px 12px",
            fontSize: "0.86rem",
            fontWeight: 600,
            borderRadius: "var(--radius-sm)",
            border: "1px solid var(--line-strong)",
            background: "var(--accent-light)",
            color: "var(--accent-strong)",
            textDecoration: "none",
            boxShadow: "var(--shadow-sm)",
            transition: "var(--transition)",
            whiteSpace: "nowrap",
            flexShrink: 0,
          }}
        >
          <Icon name="user" size={15} style={{ flex: "none" }} />
          <span
            title={user.display_name || user.email.split("@")[0]}
            style={{
              maxWidth: "110px",
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
              display: "inline-block",
              verticalAlign: "bottom",
            }}
          >
            {user.display_name || user.email.split("@")[0]}
          </span>
          <span
            style={{
              fontSize: "0.65rem",
              fontWeight: 800,
              padding: "2px 6px",
              background: user.is_admin ? "var(--amber)" : "var(--accent-strong)",
              color: "#ffffff",
              borderRadius: "999px",
              letterSpacing: "0.04em",
              flexShrink: 0,
            }}
          >
            {user.is_admin ? "ADMIN" : user.plan.toUpperCase()}
          </span>
          {quota && (
            <span
              style={{
                fontSize: "0.78rem",
                color: quota.is_exceeded ? "var(--red)" : "var(--accent-strong)",
                fontWeight: 700,
                flexShrink: 0,
              }}
            >
              {user.is_admin || quota.plan_name === "admin"
                ? "(∞)"
                : `(${quota.used_ai_quota}/${quota.monthly_ai_quota})`}
            </span>
          )}
        </Link>
      ) : (
        <button
          type="button"
          onClick={() => openAuthModal("login")}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            padding: "8px 14px",
            fontSize: "0.88rem",
            fontWeight: 600,
            color: "var(--ink)",
            backgroundColor: "var(--panel-glass)",
            border: "1px solid var(--line)",
            borderRadius: "var(--radius-sm)",
            cursor: "pointer",
            boxShadow: "var(--shadow-sm)",
            backdropFilter: "blur(8px)",
            transition: "var(--transition)",
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.borderColor = "var(--accent-strong)";
            e.currentTarget.style.color = "var(--accent-strong)";
            e.currentTarget.style.transform = "translateY(-1px)";
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.borderColor = "var(--line)";
            e.currentTarget.style.color = "var(--ink)";
            e.currentTarget.style.transform = "translateY(0)";
          }}
        >
          <span style={{ display: "inline-flex", flex: "none" }}><Icon name="key" size={15} /></span>
          <span>登录 / 注册</span>
        </button>
      )}

      {isOpen && !user && (
        <div
          style={{
            position: "fixed",
            top: 0,
            left: 0,
            width: "100vw",
            height: "100vh",
            backgroundColor: "rgba(20, 22, 19, 0.45)",
            backdropFilter: "blur(6px)",
            zIndex: 9999,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
          onClick={closeAuthModal}
        >
          <div
            style={{
              width: "440px",
              backgroundColor: "var(--panel)",
              borderRadius: "var(--radius-md)",
              padding: "28px",
              boxShadow: "var(--shadow-lg)",
              border: "1px solid var(--line)",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header */}
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px" }}>
              <h3 style={{ margin: 0, fontFamily: "Georgia, serif", fontSize: "1.25rem", fontWeight: 700, color: "var(--ink)" }}>
                AI Era Signals 账号
              </h3>
              <button
                type="button"
                onClick={closeAuthModal}
                style={{
                  border: "none",
                  background: "none",
                  fontSize: "1.2rem",
                  cursor: "pointer",
                  color: "var(--muted)",
                  padding: "4px 8px",
                  borderRadius: "var(--radius-sm)",
                  display: "inline-flex",
                  alignItems: "center",
                }}
              >
                <Icon name="close" size={18} />
              </button>
            </div>

            {/* Navigation Tabs */}
            <div style={{ display: "flex", borderBottom: "1px solid var(--line)", marginBottom: "20px" }}>
              <button
                type="button"
                onClick={() => switchAuthTab("login")}
                style={{
                  flex: 1,
                  padding: "10px",
                  border: "none",
                  background: "none",
                  fontSize: "0.92rem",
                  fontWeight: activeTab === "login" ? 700 : 500,
                  color: activeTab === "login" ? "var(--accent-strong)" : "var(--muted)",
                  borderBottom: activeTab === "login" ? "2px solid var(--accent-strong)" : "2px solid transparent",
                  cursor: "pointer",
                }}
              >
                登录账号
              </button>
              <button
                type="button"
                onClick={() => switchAuthTab("register")}
                style={{
                  flex: 1,
                  padding: "10px",
                  border: "none",
                  background: "none",
                  fontSize: "0.92rem",
                  fontWeight: activeTab === "register" ? 700 : 500,
                  color: activeTab === "register" ? "var(--accent-strong)" : "var(--muted)",
                  borderBottom: activeTab === "register" ? "2px solid var(--accent-strong)" : "2px solid transparent",
                  cursor: "pointer",
                }}
              >
                免费注册
              </button>
            </div>

            {/* Notifications */}
            {errorMsg && (
              <div
                style={{
                  padding: "10px 14px",
                  backgroundColor: "var(--red-light)",
                  color: "var(--red)",
                  borderRadius: "var(--radius-sm)",
                  fontSize: "0.85rem",
                  marginBottom: "16px",
                  border: "1px solid rgba(184, 67, 49, 0.2)",
                }}
              >
                <Icon name="alert" size={15} style={{ verticalAlign: "-2px", marginRight: "6px" }} />
                {errorMsg}
              </div>
            )}
            {successMsg && (
              <div
                style={{
                  padding: "10px 14px",
                  backgroundColor: "var(--green-light)",
                  color: "var(--green)",
                  borderRadius: "var(--radius-sm)",
                  fontSize: "0.85rem",
                  marginBottom: "16px",
                  border: "1px solid rgba(45, 138, 78, 0.2)",
                }}
              >
                <Icon name="check" size={15} style={{ verticalAlign: "-2px", marginRight: "6px" }} />
                {successMsg}
              </div>
            )}

            {/* Login Form */}
            {activeTab === "login" && (
              <form onSubmit={handleLogin} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    邮箱地址
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="yourname@example.com"
                    style={{
                      width: "100%",
                      padding: "10px 12px",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid var(--line)",
                      backgroundColor: "var(--paper)",
                      fontSize: "0.9rem",
                      color: "var(--ink)",
                    }}
                  />
                </div>
                <div>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "12px", marginBottom: "6px" }}>
                    <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block" }}>
                      密码
                    </label>
                    <button
                      type="button"
                      onClick={handleForgotPassword}
                      style={{
                        border: "none",
                        background: "none",
                        color: "var(--accent-strong)",
                        cursor: "pointer",
                        fontSize: "0.78rem",
                        fontWeight: 700,
                        padding: 0,
                        textDecoration: "underline",
                      }}
                    >
                      忘记密码？
                    </button>
                  </div>
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="输入登录密码"
                    style={{
                      width: "100%",
                      padding: "10px 12px",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid var(--line)",
                      backgroundColor: "var(--paper)",
                      fontSize: "0.9rem",
                      color: "var(--ink)",
                    }}
                  />
                </div>

                {/* Captcha Box */}
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    图形验证码
                  </label>
                  <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                    <input
                      type="text"
                      required
                      maxLength={4}
                      value={inputCaptcha}
                      onChange={(e) => setInputCaptcha(e.target.value)}
                      placeholder="输入4位验证码"
                      style={{
                        flex: 1,
                        padding: "10px 12px",
                        borderRadius: "var(--radius-sm)",
                        border: "1px solid var(--line)",
                        backgroundColor: "var(--paper)",
                        fontSize: "0.9rem",
                        letterSpacing: "0.1em",
                        color: "var(--ink)",
                      }}
                    />
                    <canvas
                      ref={canvasRef}
                      width={100}
                      height={40}
                      onClick={refreshCaptcha}
                      title="点击刷新验证码"
                      style={{
                        borderRadius: "var(--radius-sm)",
                        border: "1px solid var(--line)",
                        cursor: "pointer",
                        boxShadow: "inset 0 1px 2px rgba(0,0,0,0.05)",
                      }}
                    />
                    <button
                      type="button"
                      onClick={refreshCaptcha}
                      style={{
                        border: "none",
                        background: "none",
                        fontSize: "0.78rem",
                        color: "var(--accent-strong)",
                        cursor: "pointer",
                        textDecoration: "underline",
                      }}
                    >
                      刷新
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  style={{
                    marginTop: "6px",
                    padding: "11px",
                    backgroundColor: "var(--accent-strong)",
                    color: "#ffffff",
                    border: "none",
                    borderRadius: "var(--radius-sm)",
                    fontWeight: 700,
                    fontSize: "0.92rem",
                    cursor: "pointer",
                    boxShadow: "var(--shadow-sm)",
                    opacity: loading ? 0.7 : 1,
                  }}
                >
                  {loading ? "验证中..." : "立即登录"}
                </button>
              </form>
            )}

            {/* Email Verification Form */}
            {activeTab === "verify" && (
              <form onSubmit={handleVerifyEmail} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.85rem", lineHeight: 1.55 }}>
                  请先验证邮箱后再登录。开发模式下可以直接使用注册响应中的 token，正式环境请点击邮件里的验证链接。
                </p>
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    邮箱验证 Token
                  </label>
                  <input
                    type="text"
                    required
                    value={verificationToken}
                    onChange={(e) => setVerificationToken(e.target.value)}
                    placeholder="粘贴邮件验证 token"
                    style={{
                      width: "100%",
                      padding: "10px 12px",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid var(--line)",
                      backgroundColor: "var(--paper)",
                      fontSize: "0.9rem",
                      color: "var(--ink)",
                    }}
                  />
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  style={{
                    marginTop: "6px",
                    padding: "11px",
                    backgroundColor: "var(--accent-strong)",
                    color: "#ffffff",
                    border: "none",
                    borderRadius: "var(--radius-sm)",
                    fontWeight: 700,
                    fontSize: "0.92rem",
                    cursor: "pointer",
                    boxShadow: "var(--shadow-sm)",
                    opacity: loading ? 0.7 : 1,
                  }}
                >
                  {loading ? "验证中..." : "完成邮箱验证"}
                </button>
              </form>
            )}

            {/* Password Reset Request Form */}
            {activeTab === "forgot" && (
              <form onSubmit={handleRequestPasswordReset} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.85rem", lineHeight: 1.55 }}>
                  输入注册邮箱。如果该邮箱已注册且已验证，我们会发送密码重置邮件。真正重置密码只在邮件链接打开的页面完成。
                </p>
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    注册邮箱
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="yourname@example.com"
                    style={{
                      width: "100%",
                      padding: "10px 12px",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid var(--line)",
                      backgroundColor: "var(--paper)",
                      fontSize: "0.9rem",
                      color: "var(--ink)",
                    }}
                  />
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  style={{
                    marginTop: "6px",
                    padding: "11px",
                    backgroundColor: "var(--accent-strong)",
                    color: "#ffffff",
                    border: "none",
                    borderRadius: "var(--radius-sm)",
                    fontWeight: 700,
                    fontSize: "0.92rem",
                    cursor: "pointer",
                    boxShadow: "var(--shadow-sm)",
                    opacity: loading ? 0.7 : 1,
                  }}
                >
                  {loading ? "发送中..." : "发送重置邮件"}
                </button>
                {passwordResetLink && (
                  <Link
                    href={passwordResetLink}
                    style={{
                      border: "1px solid var(--line-strong)",
                      borderRadius: "var(--radius-sm)",
                      color: "var(--accent-strong)",
                      fontWeight: 700,
                      padding: "10px 12px",
                      textAlign: "center",
                      textDecoration: "none",
                    }}
                  >
                    打开开发模式重置链接
                  </Link>
                )}
              </form>
            )}

            {/* Register Form */}
            {activeTab === "register" && (
              <form onSubmit={handleRegister} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    昵称
                  </label>
                  <input
                    type="text"
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    placeholder="设置个性昵称（可选）"
                    style={{
                      width: "100%",
                      padding: "10px 12px",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid var(--line)",
                      backgroundColor: "var(--paper)",
                      fontSize: "0.9rem",
                      color: "var(--ink)",
                    }}
                  />
                </div>
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    邮箱地址
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="yourname@example.com"
                    style={{
                      width: "100%",
                      padding: "10px 12px",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid var(--line)",
                      backgroundColor: "var(--paper)",
                      fontSize: "0.9rem",
                      color: "var(--ink)",
                    }}
                  />
                </div>
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    密码
                  </label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="设置 6 位以上密码"
                    style={{
                      width: "100%",
                      padding: "10px 12px",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid var(--line)",
                      backgroundColor: "var(--paper)",
                      fontSize: "0.9rem",
                      color: "var(--ink)",
                    }}
                  />
                </div>
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    确认密码
                  </label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="再次输入密码"
                    style={{
                      width: "100%",
                      padding: "10px 12px",
                      borderRadius: "var(--radius-sm)",
                      border: "1px solid var(--line)",
                      backgroundColor: "var(--paper)",
                      fontSize: "0.9rem",
                      color: "var(--ink)",
                    }}
                  />
                </div>

                {/* Captcha Box */}
                <div>
                  <label style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--ink)", display: "block", marginBottom: "6px" }}>
                    图形验证码
                  </label>
                  <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                    <input
                      type="text"
                      required
                      maxLength={4}
                      value={inputCaptcha}
                      onChange={(e) => setInputCaptcha(e.target.value)}
                      placeholder="输入4位验证码"
                      style={{
                        flex: 1,
                        padding: "10px 12px",
                        borderRadius: "var(--radius-sm)",
                        border: "1px solid var(--line)",
                        backgroundColor: "var(--paper)",
                        fontSize: "0.9rem",
                        letterSpacing: "0.1em",
                        color: "var(--ink)",
                      }}
                    />
                    <canvas
                      ref={canvasRef}
                      width={100}
                      height={40}
                      onClick={refreshCaptcha}
                      title="点击刷新验证码"
                      style={{
                        borderRadius: "var(--radius-sm)",
                        border: "1px solid var(--line)",
                        cursor: "pointer",
                        boxShadow: "inset 0 1px 2px rgba(0,0,0,0.05)",
                      }}
                    />
                    <button
                      type="button"
                      onClick={refreshCaptcha}
                      style={{
                        border: "none",
                        background: "none",
                        fontSize: "0.78rem",
                        color: "var(--accent-strong)",
                        cursor: "pointer",
                        textDecoration: "underline",
                      }}
                    >
                      刷新
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  style={{
                    marginTop: "6px",
                    padding: "11px",
                    backgroundColor: "var(--accent-strong)",
                    color: "#ffffff",
                    border: "none",
                    borderRadius: "var(--radius-sm)",
                    fontWeight: 700,
                    fontSize: "0.92rem",
                    cursor: "pointer",
                    boxShadow: "var(--shadow-sm)",
                    opacity: loading ? 0.7 : 1,
                  }}
                >
                  {loading ? "注册中..." : "免费注册账号"}
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
