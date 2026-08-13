"use client";

import { useEffect, useState } from "react";
import { saveViewpointCard } from "@/lib/api";

type KnowledgeBaseLinkProps = {
  cardId?: number;
  className?: string;
};

export function KnowledgeBaseLink({ cardId, className }: KnowledgeBaseLinkProps) {
  const [token, setToken] = useState("");
  const [isSaved, setIsSaved] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    function sync() {
      setToken(localStorage.getItem("ai_signals_token") ?? "");
    }
    sync();
    window.addEventListener("storage", sync);
    window.addEventListener("user-auth-changed", sync);
    return () => {
      window.removeEventListener("storage", sync);
      window.removeEventListener("user-auth-changed", sync);
    };
  }, []);

  async function handleQuickSave(event: React.MouseEvent) {
    if (!token) {
      return;
    }
    if (isSaved) {
      return;
    }
    if (!cardId || isSaving) {
      return;
    }
    event.preventDefault();
    setIsSaving(true);
    try {
      await saveViewpointCard(token, {
        viewpoint_card_id: cardId,
        library_category: "reading_inbox",
        user_note: "",
        personal_tags: [],
        resonance_reason_zh: ""
      });
      setIsSaved(true);
      window.dispatchEvent(new Event("user-profile-updated"));
    } catch {
      window.location.href = "/review";
    } finally {
      setIsSaving(false);
    }
  }

  if (!token) {
    return (
      <a className={className} href="/admin" suppressHydrationWarning>
        登录后加入知识库
      </a>
    );
  }

  if (isSaved) {
    return (
      <a className={className} href="/profile" suppressHydrationWarning style={{ opacity: 0.9, fontWeight: 700 }}>
        ✓ 已加入知识库
      </a>
    );
  }

  return (
    <a
      className={className}
      href="/profile"
      onClick={handleQuickSave}
      suppressHydrationWarning
    >
      {isSaving ? "加入中..." : "加入我的知识库"}
    </a>
  );
}
