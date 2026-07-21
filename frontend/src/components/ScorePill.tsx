type ScorePillProps = {
  label: string;
  description: string;
  value: number;
};

export function ScorePill({ label, description, value }: ScorePillProps) {
  const percentage = Math.round(value * 100);

  return (
    <span className="score-pill" title={`${label}: ${description} AI 估算，不是客观事实。`}>
      <span>{label}</span>
      <strong>{percentage}%</strong>
      <em>{description}</em>
      <small>AI 估算，不是客观事实</small>
    </span>
  );
}
