"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import type { TokenResponse } from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [message, setMessage] = useState("正在验证邮箱...");
  const [status, setStatus] = useState<"loading" | "success" | "error">("loading");

  useEffect(() => {
    async function verifyEmail() {
      if (!token) {
        setStatus("error");
        setMessage("验证链接缺少 token。");
        return;
      }
      try {
        const response = await fetch(`${API_BASE_URL}/auth/verify-email`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token }),
        });
        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.detail || "邮箱验证失败");
        }
        const tokenResponse: TokenResponse = data;
        localStorage.setItem("ai_signals_token", tokenResponse.access_token);
        window.dispatchEvent(new Event("user-auth-changed"));
        setStatus("success");
        setMessage("邮箱验证成功，账号已激活。");
      } catch (error: unknown) {
        setStatus("error");
        setMessage(error instanceof Error ? error.message : "邮箱验证遇到错误");
      }
    }

    verifyEmail();
  }, [token]);

  return (
    <section className="page-heading">
      <div>
        <p className="kicker">Email Verification</p>
        <h1>{status === "success" ? "邮箱已验证" : "邮箱验证"}</h1>
      </div>
      <p>{message}</p>
      <Link href={status === "success" ? "/profile" : "/"}>{status === "success" ? "进入个人中心" : "返回首页"}</Link>
    </section>
  );
}


export default function VerifyEmailPage() {
  return (
    <Suspense fallback={<section className="page-heading"><p>正在加载邮箱验证...</p></section>}>
      <VerifyEmailContent />
    </Suspense>
  );
}
