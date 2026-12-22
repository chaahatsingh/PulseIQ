# PulseIQ frontend

React 18 + TypeScript + Vite, with TanStack Query (data fetching), React Router and Recharts. Read-only: it only calls the backend's GET endpoints.

## Running
Node isn't needed on the host; the `frontend` service in `docker-compose.yml` runs the dev server with hot reload.

```bash
docker compose up -d frontend          # http://localhost:5173
docker compose exec frontend npx tsc -b   # type-check
```

After changing `package.json`, rebuild: `docker compose up -d --build frontend` (`node_modules` lives in a named volume).

## Config
- `VITE_API_URL` (default `http://localhost:8000`): backend base URL; the client appends `/api/v1`.
- The backend allows the dev origin via CORS (`CORS_ORIGINS` env var, GET only).

## Layout
- `src/api/`: `types.ts` mirrors the backend schemas; `client.ts` is the fetch wrapper; `hooks.ts` holds the queries.
- `src/pages/`: `DashboardPage`, `ModulePage`, `TopicPage`.
- `src/components/`: gauge, split bar, trend charts, tables and lists.
- `src/lib/`: score formatting/colours, UTC date parsing, the `?days=` hook.
- `src/styles.css`: plain CSS variables; dark mode follows `prefers-color-scheme`.

## Design notes
- Sentiment colours are orange (negative) / grey / blue (positive), chosen to stay distinguishable with colour-blindness. Scores are always shown as signed numbers too.
- Scores are a −1…+1 tendency; a post can be labelled "neutral" with a slightly negative score.
- Daily buckets are UTC days; post timestamps are shown in local time (the API sends UTC without a "Z", parsed in `lib/dates.ts`).
