import type { SentimentOverview } from "../api/types";
import { LABELS } from "../lib/sentiment";

// Stacked bar with the legend as text, so the split never depends on colour alone.
export default function SentimentSplit({ sentiment, compact = false }: { sentiment: SentimentOverview; compact?: boolean }) {
  return (
    <div className="split">
      <div className="split-bar" role="img" aria-label="Share of negative, neutral and positive posts">
        {LABELS.map((label) => (
          <span key={label} style={{ width: `${sentiment.percentages[label]}%`, background: `var(--${label})` }} />
        ))}
      </div>
      {!compact && <ul className="split-legend">
        {LABELS.map((label) => (
          <li key={label}>
            <i style={{ background: `var(--${label})` }} />
            {label} <strong>{sentiment.percentages[label].toFixed(0)}%</strong>
            <span className="muted"> · {sentiment.counts[label].toLocaleString()}</span>
          </li>
        ))}
      </ul>}
    </div>
  );
}
