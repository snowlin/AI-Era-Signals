"use client";

import { useState, useTransition } from "react";

import { Icon } from "@/components/Icon";
import { regenerateViewpointCard, saveViewpointCard } from "@/lib/api";
import type { ViewpointCard } from "@/lib/types";

type PersonalKnowledgeActionsProps = {
  card: ViewpointCard;
  token: string;
  onSaved?: (cardId: number) => void;
  onRegenerated?: (card: ViewpointCard) => void;
};

const categoryOptions = [
  { value: "reading_inbox", label: "阅读收件箱" },
  { value: "career_judgment", label: "职业判断" },
  { value: "learning_task", label: "学习任务" },
  { value: "product_hypothesis", label: "产品假设" },
  { value: "technical_pattern", label: "技术模式" },
  { value: "startup_observation", label: "创业观察" },
  { value: "decision_library", label: "决策库" }
];

const patternTagLabels: Record<string, string> = {
  agent_pattern: "智能体",
  workflow_pattern: "工作流",
  prompt_pattern: "提示词方法",
  architecture_pattern: "架构思路",
  memory_pattern: "记忆机制",
  tool_calling_pattern: "工具调用",
  product_pattern: "产品模式"
};

function readableTags(card: ViewpointCard): string {
  const translatedTags = card.pattern_tags.map((tag) => patternTagLabels[tag] ?? tag.replaceAll("_", " "));
  const defaults = [
    card.person?.name,
    card.signal_kind === "person_viewpoint" ? "人物观点" : "",
    card.source_type === "rss" ? "公开来源" : ""
  ].filter(Boolean);
  return Array.from(new Set([...translatedTags, ...defaults])).slice(0, 4).join(", ");
}

export function PersonalKnowledgeActions({ card, token, onSaved, onRegenerated }: PersonalKnowledgeActionsProps) {
  const [category, setCategory] = useState("reading_inbox");
  const [note, setNote] = useState(card.review_note);
  const [tags, setTags] = useState(readableTags(card));
  const [resonanceReason, setResonanceReason] = useState(card.resonance_reason_zh);
  const [isPromptOpen, setIsPromptOpen] = useState(false);
  const [analysisPrompt, setAnalysisPrompt] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();
  const [isRegenerating, startRegenerateTransition] = useTransition();

  function handleSave() {
    setMessage(null);
    startTransition(async () => {
      try {
        await saveViewpointCard(token, {
          viewpoint_card_id: card.id,
          library_category: category,
          personal_tags: tags.split(",").map((tag) => tag.trim()).filter(Boolean),
          resonance_reason_zh: resonanceReason,
          user_note: note
        });
        setMessage("已保存到你的个人知识库。");
        onSaved?.(card.id);
      } catch {
        setMessage("保存失败，请确认登录状态后重试。");
      }
    });
  }

  function handleRegenerate() {
    setMessage(null);
    startRegenerateTransition(async () => {
      try {
        const updatedCard = await regenerateViewpointCard(card.id, analysisPrompt, token);
        if (updatedCard) {
          setResonanceReason(updatedCard.resonance_reason_zh);
          setTags(readableTags(updatedCard));
          onRegenerated?.(updatedCard);
        }
        window.dispatchEvent(new Event("user-profile-updated"));
        setIsPromptOpen(false);
        setMessage("AI 已重新分析。保存前可以继续调整你的归类和备注。");
      } catch {
        setMessage("重新分析失败，请确认登录状态和 AI 额度后重试。");
      }
    });
  }

  return (
    <section className="review-actions personal-knowledge-actions" aria-label="Personal knowledge save action">
      <label className="review-note-field">
        <span>个人归类</span>
        <select disabled={isPending} value={category} onChange={(event) => setCategory(event.target.value)}>
          {categoryOptions.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
      <label className="review-note-field">
        <span>我的共鸣原因</span>
        <textarea
          disabled={isPending}
          onChange={(event) => setResonanceReason(event.target.value)}
          placeholder="这条信号为什么对我有用？"
          rows={2}
          value={resonanceReason}
        />
      </label>
      <label className="review-note-field">
        <span>个人备注</span>
        <textarea
          disabled={isPending}
          onChange={(event) => setNote(event.target.value)}
          placeholder="保存前写下自己的判断、应用场景或后续动作。"
          rows={3}
          value={note}
        />
      </label>
      <label className="review-note-field">
        <span>分析关键词</span>
        <input
          disabled={isPending}
          onChange={(event) => setTags(event.target.value)}
          placeholder="例如：学习方法, 产品判断, 工具调用"
          type="text"
          value={tags}
        />
      </label>
      {message ? <p className="review-error" role="status">{message}</p> : null}
      <div className="review-action-row">
        <button
          className="source-check-action"
          disabled={isPending || isRegenerating}
          onClick={() => setIsPromptOpen(true)}
          type="button"
        >
          重新 AI 分析
        </button>
        <button className="approve-action-btn" disabled={isPending} onClick={handleSave} type="button">
          {isPending ? "Saving..." : "保存到我的知识库"}
        </button>
        <a className="source-open-action" href={card.source_url} target="_blank" rel="noreferrer">
          Open source
        </a>
      </div>
      {isPromptOpen ? (
        <div className="prompt-modal-backdrop" role="presentation" onClick={() => setIsPromptOpen(false)}>
          <section
            aria-label="重新分析提示词"
            className="prompt-modal"
            role="dialog"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="prompt-modal-heading">
              <div>
                <p className="kicker">AI 重新分析</p>
                <h3>直接重新分析，或补充分析角度</h3>
              </div>
              <button
                aria-label="关闭重新分析弹窗"
                className="prompt-modal-close"
                type="button"
                onClick={() => setIsPromptOpen(false)}
              >
                <Icon name="close" size={18} />
              </button>
            </div>
            <label className="review-note-field">
              <span>分析角度（可选）</span>
              <textarea
                autoFocus
                disabled={isRegenerating}
                onChange={(event) => setAnalysisPrompt(event.target.value)}
                placeholder="可以直接重新分析，也可以补充你想让 AI 重点关注的问题。"
                rows={5}
                value={analysisPrompt}
              />
            </label>
            <div className="review-action-row">
              <button
                className="prompt-submit-action"
                disabled={isRegenerating}
                onClick={handleRegenerate}
                type="button"
              >
                {isRegenerating ? "分析中..." : "重新 AI 分析"}
              </button>
              <button disabled={isRegenerating} onClick={() => setIsPromptOpen(false)} type="button">
                取消
              </button>
            </div>
          </section>
        </div>
      ) : null}
    </section>
  );
}
