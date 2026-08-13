"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

function ResetPasswordContent() {
  const searchParams = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") ?? "");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setMessage("");
    setError("");
    if (newPassword !== confirmPassword) {
      setError("两次输入的新密码不一致。");
      return;
    }
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/auth/password-reset/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: token.trim(), new_password: newPassword }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "密码重置失败");
      }
      setMessage("密码已重置，请返回首页登录。");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "密码重置遇到错误");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page-heading">
      <div>
        <p className="kicker">Password Reset</p>
        <h1>重置密码</h1>
        <p>请通过邮件中的密码重置链接进入。链接里的 token 会自动带入，下方只需要设置新密码。</p>
      </div>
      <form onSubmit={handleSubmit} style={{ display: "grid", gap: "14px", maxWidth: "520px", marginTop: "20px" }}>
        {message ? <p style={{ color: "var(--green)" }}>{message}</p> : null}
        {error ? <p style={{ color: "var(--red)" }}>{error}</p> : null}
        {!token ? <p style={{ color: "var(--muted)" }}>如果没有重置 token，请回到登录窗口先发送密码重置邮件。</p> : null}
        <label>
          <span>重置 Token</span>
          <input value={token} onChange={(event) => setToken(event.target.value)} required />
        </label>
        <label>
          <span>新密码</span>
          <input
            type="password"
            minLength={6}
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            required
          />
        </label>
        <label>
          <span>确认新密码</span>
          <input
            type="password"
            minLength={6}
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            required
          />
        </label>
        <button type="submit" disabled={loading}>
          {loading ? "重置中..." : "重置密码"}
        </button>
      </form>
      <Link href="/">返回首页登录</Link>
    </section>
  );
}


export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<section className="page-heading"><p>正在加载密码重置...</p></section>}>
      <ResetPasswordContent />
    </Suspense>
  );
}
