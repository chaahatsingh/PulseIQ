import { DAY_OPTIONS } from "../lib/useDays";

export default function DaysSelector({ days, onChange }: { days: number; onChange: (days: number) => void }) {
  return (
    <div className="segmented" role="group" aria-label="Time window">
      {DAY_OPTIONS.map((option) => (
        <button key={option} aria-pressed={option === days} onClick={() => onChange(option)}>{option} days</button>
      ))}
    </div>
  );
}
