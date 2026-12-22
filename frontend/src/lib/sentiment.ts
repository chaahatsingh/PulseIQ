import type { SentimentLabel } from "../api/types";

export const LABELS: SentimentLabel[] = ["negative", "neutral", "positive"];

// Typographic minus so negative scores line up with positive ones.
export function formatScore(score: number | null): string {
  if (score === null) return "–";
  const text = Math.abs(score).toFixed(2);
  return score < 0 ? `−${text}` : score > 0 ? `+${text}` : text;
}

// Scores are tendencies, not verdicts: a small band around zero reads as neutral.
export function scoreColor(score: number | null): string {
  if (score === null || Math.abs(score) < 0.05) return "var(--neutral)";
  return score < 0 ? "var(--negative)" : "var(--positive)";
}
