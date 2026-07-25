import type { ViewpointCard } from "./types";

export type IndustryCategoryValue =
  | ""
  | "healthcare"
  | "education"
  | "software"
  | "business_product"
  | "labor_economics"
  | "media_social"
  | "other";

export type IndustryCategory = {
  value: Exclude<IndustryCategoryValue, "">;
  label: string;
};

export const industryOptions: { value: IndustryCategoryValue; label: string }[] = [
  { value: "", label: "全部行业" },
  { value: "healthcare", label: "医疗健康" },
  { value: "education", label: "教育学习" },
  { value: "software", label: "软件开发" },
  { value: "business_product", label: "商业产品" },
  { value: "labor_economics", label: "劳动经济" },
  { value: "media_social", label: "媒体社交" },
  { value: "other", label: "其他/未分类" }
];

const industryRules: Record<Exclude<IndustryCategoryValue, "">, string[]> = {
  healthcare: [
    "dietetic",
    "clinical",
    "health",
    "healthcare",
    "medical",
    "medicine",
    "patient",
    "hospital",
    "nutrition",
    "nurse",
    "doctor"
  ],
  education: ["education", "learning", "student", "school", "university", "course", "teaching", "training"],
  software: ["software", "developer", "coding", "programming", "github", "agent", "workflow", "engineer"],
  business_product: ["product", "startup", "market", "pricing", "customer", "business", "enterprise"],
  labor_economics: ["labor", "job", "work", "career", "occupation", "automation", "displacement", "o*net"],
  media_social: ["media", "social", "reddit", "youtube", "x.com", "twitter", "facebook", "tiktok"],
  other: []
};

function cardSearchText(card: ViewpointCard): string {
  return [
    card.source_title,
    card.viewpoint,
    card.summary_zh,
    card.evidence_excerpt,
    card.career_implication_zh,
    card.growth_implication_zh,
    card.product_implication_zh,
    card.technical_implication_zh,
    card.startup_implication_zh,
    card.person?.organization
  ]
    .join(" ")
    .toLowerCase();
}

export function parseIndustryCategory(value: string): IndustryCategoryValue {
  return industryOptions.some((option) => option.value === value) ? (value as IndustryCategoryValue) : "";
}

export function inferIndustryCategory(card: ViewpointCard): IndustryCategory {
  const text = cardSearchText(card);
  for (const option of industryOptions) {
    if (!option.value || option.value === "other") {
      continue;
    }
    const keywords = industryRules[option.value];
    if (keywords.some((keyword) => text.includes(keyword))) {
      return { value: option.value, label: option.label };
    }
  }
  return { value: "other", label: "其他/未分类" };
}
