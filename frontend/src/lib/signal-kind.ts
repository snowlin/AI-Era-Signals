import type { ViewpointCard } from "./types";

export type SignalKindValue = ViewpointCard["signal_kind"] | "";

export const signalKindOptions: { value: SignalKindValue; label: string }[] = [
  { value: "", label: "全部信号" },
  { value: "person_viewpoint", label: "人物观点" },
  { value: "research_validation", label: "研究验证" },
  { value: "community_signal", label: "社区讨论" },
  { value: "media_interpretation", label: "媒体分析" },
  { value: "policy_context", label: "政策背景" },
  { value: "official_statement", label: "官方发布" }
];

export function parseSignalKind(value: string): SignalKindValue {
  return signalKindOptions.some((option) => option.value === value) ? (value as SignalKindValue) : "";
}

export function signalKindLabel(value: ViewpointCard["signal_kind"]): string {
  return signalKindOptions.find((option) => option.value === value)?.label ?? "人物观点";
}
