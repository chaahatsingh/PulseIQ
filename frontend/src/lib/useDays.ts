import { useSearchParams } from "react-router-dom";

export const DAY_OPTIONS = [7, 30] as const;

// The window lives in the URL (?days=30) so it survives reloads and can be shared.
export function useDays(): [number, (days: number) => void] {
  const [params, setParams] = useSearchParams();
  const requested = Number(params.get("days"));
  const days = (DAY_OPTIONS as readonly number[]).includes(requested) ? requested : DAY_OPTIONS[0];
  const setDays = (next: number) => setParams(next === DAY_OPTIONS[0] ? {} : { days: String(next) }, { replace: true });
  return [days, setDays];
}
