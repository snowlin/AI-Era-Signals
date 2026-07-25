const MAX_DIMENSION_SCORE = 0.95;
const OVERCONFIDENT_SCORE_THRESHOLD = 0.99;

function scoreFromDimensionJudgment(judgment: string): number | null {
  const normalized = judgment.trim();
  if (!normalized) {
    return null;
  }
  if (/(低|证据不足|暂不)/.test(normalized)) {
    return 0.35;
  }
  if (/观察价值/.test(normalized)) {
    return 0.55;
  }
  if (/中等/.test(normalized)) {
    return 0.62;
  }
  if (/(中高|较高)/.test(normalized)) {
    return 0.78;
  }
  if (/(高相关|高价值|高参考)/.test(normalized)) {
    return 0.9;
  }
  return null;
}

export function normalizeDimensionScore(value: unknown, judgment: string): number {
  const score = Number(value);
  if (!Number.isFinite(score)) {
    return 0;
  }
  if (score >= OVERCONFIDENT_SCORE_THRESHOLD) {
    return scoreFromDimensionJudgment(judgment) ?? MAX_DIMENSION_SCORE;
  }
  return Math.max(0, Math.min(score, MAX_DIMENSION_SCORE));
}

export function formatDimensionScore(value: unknown, judgment: string): string {
  return `${Math.round(normalizeDimensionScore(value, judgment) * 100)}%`;
}
