import { formatScore, scoreColor } from "../lib/sentiment";

// Half-circle dial: the needle sweeps from −1 (left) through 0 (top) to +1 (right).
export default function SentimentGauge({ score }: { score: number | null }) {
  const clamped = Math.max(-1, Math.min(1, score ?? 0));
  const angle = Math.PI * (1 - (clamped + 1) / 2); // π at −1, 0 at +1
  const centerX = 100, centerY = 100, radius = 80;
  const pointX = centerX + radius * Math.cos(angle);
  const pointY = centerY - radius * Math.sin(angle);
  return (
    <figure className="gauge" aria-label={`Average sentiment ${formatScore(score)} on a scale from −1 to +1`}>
      <svg viewBox="0 0 200 115" role="img">
        <path d="M 20 100 A 80 80 0 0 1 180 100" className="gauge-track" />
        {score !== null && (
          <>
            <path d={`M 100 20 A 80 80 0 0 ${clamped < 0 ? 0 : 1} ${pointX} ${pointY}`} stroke={scoreColor(score)} className="gauge-fill" />
            <circle cx={pointX} cy={pointY} r="7" stroke={scoreColor(score)} className="gauge-dot" />
          </>
        )}
        <text x="20" y="114" className="gauge-end">−1</text>
        <text x="180" y="114" className="gauge-end" textAnchor="end">+1</text>
      </svg>
      <figcaption>
        <strong style={{ fontSize: 32 }}>{formatScore(score)}</strong>
        <span className="muted">average sentiment</span>
      </figcaption>
    </figure>
  );
}
