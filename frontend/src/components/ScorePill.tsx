type ScorePillProps = {
  label: string;
  value: number;
};

export function ScorePill({ label, value }: ScorePillProps) {
  return (
    <span className="score-pill" title={`${label}: AI estimate`}>
      <span>{label}</span>
      <strong>{Math.round(value * 100)}%</strong>
      <em>AI estimate</em>
    </span>
  );
}
