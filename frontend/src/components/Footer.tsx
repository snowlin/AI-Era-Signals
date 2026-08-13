"use client";

import { useState } from "react";
import { Icon } from "@/components/Icon";

export function Footer() {
  const [copied, setCopied] = useState(false);

  function handleCopyWeChat() {
    navigator.clipboard.writeText("lingxr87");
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <footer
      style={{
        marginTop: "64px",
        borderTop: "1px solid var(--line)",
        backgroundColor: "var(--panel)",
        padding: "48px 0 32px",
        color: "var(--muted)",
      }}
    >
      <div
        style={{
          width: "min(1200px, calc(100vw - 36px))",
          margin: "0 auto",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
          gap: "40px",
        }}
      >
        {/* Column 1: Brand & Mission */}
        <div>
          <h3
            style={{
              fontFamily: "var(--serif)",
              fontSize: "1.3rem",
              fontWeight: 800,
              color: "var(--ink)",
              margin: "0 0 12px",
            }}
          >
            AI Era Signals
          </h3>
          <p
            style={{
              fontSize: "0.88rem",
              lineHeight: "1.6",
              color: "var(--muted)",
              margin: 0,
            }}
          >
            持续捕获 Sam Altman、Dario Amodei 等全球 AI 领军人物的最新公开观点，通过 AI 双重过滤与五维推导，转化为可复用的职业、学习、产品与技术决策资产。
          </p>
        </div>

        {/* Column 2: Author & Connections */}
        <div>
          <h4
            style={{
              fontSize: "0.92rem",
              fontWeight: 700,
              color: "var(--ink)",
              margin: "0 0 14px",
              letterSpacing: "0.04em",
            }}
          >
            关于作者 & 交流联系
          </h4>
          <ul
            style={{
              listStyle: "none",
              padding: 0,
              margin: 0,
              display: "flex",
              flexDirection: "column",
              gap: "10px",
              fontSize: "0.88rem",
            }}
          >
            <li style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <span style={{ color: "var(--accent)", display: "inline-flex", flex: "none" }}><Icon name="pen" size={16} /></span>
              <span>作者：<strong style={{ color: "var(--ink)" }}>snowlin</strong></span>
            </li>
            <li style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <span style={{ color: "var(--accent)", display: "inline-flex", flex: "none" }}><Icon name="chat" size={16} /></span>
              <span>微信交流：<strong style={{ color: "var(--ink)" }}>lingxr87</strong></span>
              <button
                type="button"
                onClick={handleCopyWeChat}
                style={{
                  padding: "2px 8px",
                  fontSize: "0.75rem",
                  fontWeight: 600,
                  backgroundColor: copied ? "var(--green-light)" : "var(--paper)",
                  color: copied ? "var(--green)" : "var(--accent-strong)",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-sm)",
                  cursor: "pointer",
                  marginLeft: "4px",
                }}
              >
                {copied ? "已复制！" : "点击复制"}
              </button>
            </li>
            <li style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <span style={{ color: "var(--accent)", display: "inline-flex", flex: "none" }}><Icon name="github" size={16} /></span>
              <span>GitHub：</span>
              <a
                href="https://github.com/snowlin"
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  color: "var(--accent-strong)",
                  textDecoration: "underline",
                  fontWeight: 600,
                }}
              >
                github.com/snowlin
              </a>
            </li>
            <li style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <span style={{ color: "var(--accent)", display: "inline-flex", flex: "none" }}><Icon name="mail" size={16} /></span>
              <span>联系邮箱：</span>
              <a
                href="mailto:lingxr28@163.com"
                style={{
                  color: "var(--ink)",
                  textDecoration: "none",
                }}
              >
                lingxr28@163.com
              </a>
            </li>
          </ul>
        </div>
      </div>

      {/* Sub-footer Copyright */}
      <div
        style={{
          width: "min(1200px, calc(100vw - 36px))",
          margin: "40px auto 0",
          paddingTop: "20px",
          borderTop: "1px solid var(--line)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "12px",
          fontSize: "0.82rem",
          color: "var(--muted)",
        }}
      >
        <div>
          © 2026 AI Era Signals. Built for AI Era Creators & Engineers.
        </div>
        <div>
          Designed by <strong style={{ color: "var(--ink)" }}>snowlin</strong>
        </div>
      </div>
    </footer>
  );
}
