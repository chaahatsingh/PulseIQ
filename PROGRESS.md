# PulseIQ — Progress

_Last updated: 2026-12-04_

Roadmap (from PROJECT_BLUEPRINT.md): v0.1 Setup → v0.2 Data Pipeline → v0.3 Sentiment →
v0.4 Analytics → v0.5 Dashboard → v1.0 Production.

## Current status: v0.4 (Analytics) — Phases A–D done and committed; v0.3 + v0.4 work uncommitted

### v0.1 — done (commit c366549)
- Docs (`docs/`), Docker (backend + Postgres 16), FastAPI app with `/api/v1` routers.
- Models `Content`, `Topic` (+ Alembic migrations). `app/models/__init__.py` registers all models.
- Content API: `POST/GET /api/v1/content`, `GET /api/v1/content/{id}`, `GET /health`.

### v0.2 — done (uncommitted)
- **Scraper interface** `app/scrapers/base.py`: `BaseScraper.fetch() -> list[ScrapedPost]`.
  Scrapers never touch the DB; they name a topic/category and ingestion creates it.
- **Ingestion service** `app/services/ingestion.py`: dedupes on `source_post_id`
  (one bulk query + within-batch), get-or-creates topics, returns fetched/saved/skipped.
- **Topic API**: `POST/GET /api/v1/topics[?category=]`, `GET /api/v1/topics/{id}/content`.
- **Sources** (searches/feeds configured in `app/scrapers/sources_config.py`):
  - `bluesky.py` — keyword search (12 searches, 7 modules). Needs `BLUESKY_HANDLE` +
    `BLUESKY_APP_PASSWORD` (app password) in `backend/.env`; public search returns 403 without login.
    Live test: ~290 posts/run.
  - `rss.py` — 16 news/job feeds via httpx + feedparser. Live test: ~320 articles/run.
  - Reddit dropped: free API access now needs approval (reportedly closed to new apps).
- **Runner** `python -m app.ingest [--source bluesky|rss|all]`; each source isolated, exits 1 on failure.
- **Worker** `python -m app.worker` (APScheduler 3.x, every `INGEST_INTERVAL_MINUTES`, default 30,
  runs immediately on start, no overlapping runs). `worker` service in docker-compose.
- Config: `SQL_ECHO` (default off), `INGEST_INTERVAL_MINUTES`.
- Security: `.env` excluded from Docker image; compose injects it via `env_file`.
- Tests: 29 passing (`cd backend && pytest`); all HTTP is faked with `httpx.MockTransport`.

### Verified live (2026-12-04)
- Run 1: bluesky saved 291, rss saved 324. Run 2: ~0 saved (dedupe works). 19 topics created.
- `worker` container runs ingestion on start and every 30 min.
- Postgres is exposed on host port **5433** (5432 is used by a local Postgres and another
  project's container). Inside Docker it is still `postgres:5432`.

### Known gaps / tech debt
- No auth; no CI (GitHub Actions); `frontend/`, `ml-service/`, `roadmap.md` still placeholders.
- Two leftover manual test rows in `content` (source `twitter` and `string`).
- No retention policy — content table grows unbounded (~600 rows/run, ~29k/day at 30 min).
- Topics are coarse (one per search/feed); real topic detection comes in v0.3.

## In progress: v0.3 — Sentiment Engine
Decisions: separate `ml-service` (keeps torch out of backend/worker); model
`cardiffnlp/twitter-roberta-base-sentiment-latest`; results in a separate `content_sentiment`
table (one row per content, stores model name so we can re-score later); scoring runs in
batches after ingestion, so ingestion still works if ML is down.

### Phase A — ml-service: done
- `ml-service/app`: `POST /predict` (1–64 texts → label, score = P(pos)−P(neg), probabilities),
  `GET /health`. Model loaded once at startup; masks @mentions/URLs like the model's training data.
- Compose service `ml-service` on port 8001, weights cached in `ml_models` volume (~480 MB), image 1.65 GB (CPU torch).
- `use_safetensors=False` on load: otherwise transformers hangs fetching a .safetensors copy from a Hub PR.
- Tests: `docker compose run --rm --no-deps ml-service pytest` (5 pass; `-e RUN_MODEL_TESTS=1` runs the real model).

### Phase B — scoring pipeline: done
- `ContentSentiment` model (`content_sentiment` table, migration `b3c41e7d9a20`): one row per
  content (unique FK, cascade delete), label, score, 3 probabilities, model_name, analyzed_at.
- `app/services/ml_client.py`: `SentimentClient.predict()`; any HTTP/parse/count error → `MlServiceError`.
- `app/services/sentiment.py`: `score_unscored_content()` finds rows with no sentiment, batches of 32,
  commits per batch (a crash loses at most one batch; next run resumes).
- `python -m app.score [--limit N]` (backfill/CLI). Worker job is now ingest → score.
- `ML_SERVICE_URL` setting (default `http://localhost:8001`; compose sets `http://ml-service:8001`).
- Live: backfilled 788 rows in 37 s (204 neg / 446 neutral / 138 pos); worker run scored 115 new posts in ~5 s.
- 41 backend tests pass.
- Observed limits: some non-English Bluesky posts slip in (self-reported lang tags); general model
  reads some domain-negative news (e.g. ransomware alerts) as neutral — consider FinBERT/domain models later.

### Phase C — API: done
- `ContentResponse.sentiment` (nested; `null` until scored). List queries eager-load it
  (`selectinload`, one extra query per page instead of one per row) via `crud.content.content_list_query`.
- `?sentiment=negative|neutral|positive` on `GET /content` and `GET /topics/{id}/content` (bad value → 422).
- `GET /topics/{id}/sentiment` → total/scored counts, counts + percentages per label, average score.
- Note: `label` is the most likely class, `score` is P(pos)−P(neg); a post can be "neutral" with score −0.45
  when neutral and negative are nearly tied. Use `score` for averages/trends, `label` for filtering.
- 48 backend tests pass. Live: topic ranking looks right (Security News avg −0.49 … Remote Jobs +0.54).

### Phase D — verify: done
- Fresh `docker compose down && up --build`: all 4 services start; worker ingests then scores on first run;
  950/950 rows scored. Readme has a Sentiment section, ML test commands, and the Docker migrate step.
- Known gap: migrations are not run automatically in Docker (`docker compose exec backend alembic upgrade head`).
- On a brand-new machine the worker's first run may start before the model has downloaded; scoring then fails
  for that run only and catches up 30 min later (by design: ingestion doesn't depend on ML).

## In progress: v0.4 — Analytics
Plan: A. language filter → B. sentiment trends API → C. trending/spike detection →
D. module + dashboard overview endpoints. Deferred: alerts, AI summaries, recommendations, FinBERT.

### Phase A — language filter: done
- `app/services/language.py`: `lingua` detector over 16 candidate languages. Strips URLs/@mentions/#tags,
  skips texts under 4 words, and only trusts a verdict with confidence ≥ 0.5. Uncertain posts are kept
  (English sports posts full of team names scored 0.3–0.4 for random languages).
- `ingest_posts` drops non-English posts; `IngestionResult.skipped_non_english` is logged.
- `python -m app.clean_languages` dry-run lists stored non-English posts; `--delete` removes them
  (sentiment rows cascade). Live dry run flagged 16 posts, all genuinely non-English — **not deleted yet**.
- Docker images need a rebuild (`docker compose up --build`) to pick up `lingua-language-detector`.
- Tests: 60 passing (`tests/test_language.py`).

### Phase B — sentiment trends: done
- `GET /api/v1/analytics/topics/{id}/trend` and `GET /api/v1/analytics/categories/{category}/trend`,
  params `interval=day|hour` (default day), `days=1..90` (hourly capped at 14).
- Each bucket: `total_content`, `scored_content`, `average_score` (null if none scored), label `counts`.
  Buckets are UTC, oldest first, zero-filled so charts have no gaps; the last one is the current partial
  hour/day. Bucketed by `published_at` in Python (`app/services/analytics.py`) — swap for a pre-aggregated
  table if volume grows. Future-dated posts are excluded.
- Verified live: finance daily trend −0.04 → −0.17 over Dec 2–4; cybersecurity hourly ≈ −0.24…−0.35.
- Tests: 71 passing (`tests/test_analytics_trend.py`).

### Phase C — trending / spike detection: done
- `GET /api/v1/analytics/trending?hours=24&limit=10&min_posts=5&category=` (placed under `/analytics`
  rather than the `/content/trending` in API_DESIGN.md, since it ranks topics, not content).
- Per topic: `recent_count`, `baseline_average_count` (average per window over up to 7 earlier windows),
  `spike_ratio = (recent+1)/(baseline+1)`, recent/baseline average score and `sentiment_shift`.
- Baseline only counts windows since collection actually started (`min(scraped_at)` over topic posts).
  With no baseline yet (`baseline_windows_used: 0`) ratios are null and topics rank by volume — the
  honest answer until the worker has run >1 window length. The 2 old manual test rows have no topic,
  so they don't distort this.
- Tests: 76 passing (`tests/test_analytics_trending.py`).
- Live data so far covers only Dec 4, so real spikes can't show until the worker has run for a few days.

### Phase D — module + dashboard overviews: done
- `GET /api/v1/modules/{category}?days=7`: category sentiment summary, daily trend, per-topic summaries
  (busiest first), and the 5 most positive / most negative recent posts (only score > 0 / < 0).
- `GET /api/v1/dashboard?days=7`: global sentiment, per-category summaries, top-5 trending topics (24h).
- Both are built from one grouped (topic, label) query in `app/services/overview.py`, summed in Python.
- Windows are by `published_at`. Live: 923 posts, avg −0.07; cybersecurity most negative (−0.38), jobs most positive (+0.16).
- Not built (deferred): alerts, AI summaries, recommendations, search, watchlists, auth.
- Tests: 83 passing (`tests/test_overview.py`).

### Housekeeping done (2026-12-06)
- v0.3 + v0.4 committed by the user.
- Deleted the 16 non-English posts and the 2 manual test rows; Docker images rebuilt (lingua included)
  and the stack left running so the worker keeps collecting. Trends/spikes need a few days of history.
- Next: v0.5 Dashboard (React) — propose a phase plan first. Check `docker compose ps` / worker logs if
  collection looks stalled (the worker only runs while Docker is up).

## v0.5 (Dashboard, React) — Phase A done: scaffold
- `frontend/`: Vite + React 18 + TypeScript, React Router, TanStack Query, Recharts (installed, not used yet). Runs in Docker (`frontend` service, http://localhost:5173, hot reload via polling); no local Node needed.
- Typed API client (`src/api/`) mirrors the backend schemas; sidebar lists modules from `/dashboard`.
- Backend: CORS middleware (`CORS_ORIGINS` env, default `localhost:5173`, GET only).
- Pages are placeholders (Overview shows a connectivity check).
- Next: Phase B (dashboard page: sentiment gauge/split, category cards, trending list). Phase C module page, D topic page + polish, E verify in browser + docs.

## v0.5 (Dashboard, React) — Phase B done: overview page
- `DashboardPage` (from `/dashboard`): average-sentiment gauge, negative/neutral/positive split, a card per module (links to its page), and a trending list (empty-state when `baseline_windows_used` is 0).
- Components in `frontend/src/components/`; score formatting/colour helpers in `src/lib/sentiment.ts`. Gauge and split are plain SVG/CSS (Recharts arrives in Phase C for the trend line).
- Sentiment colours changed from red/green to orange/blue (+ grey neutral) so they stay distinguishable with colour-blindness; values always shown as text too. Palette checked with the dataviz validator (the grey neutral deliberately fails the chroma floor, as a diverging midpoint should).
- Verified in the browser: all sections render with live data, no console errors.
- Next: Phase C (module page: daily trend line, topic table, most positive/negative posts).

## v0.5 (Dashboard, React) — Phase C done: module page
- `ModulePage` (from `/modules/{category}`): gauge + split, daily trend charts, per-topic table, most positive / most negative posts (link to the original, open in a new tab).
- Trend = two stacked Recharts charts sharing the x-axis (average score line with a zero reference; posts-per-day bars). Not one dual-axis chart: score and volume have different scales. Both use `scale="point"` + equal padding so days line up.
- Daily buckets are UTC days and labelled as such; post timestamps are shown in local time. API timestamps have no "Z", so `lib/dates.ts` parses them as UTC.
- Unknown category shows "No module called …" (the API 404).
- Verified in the browser (finance, jobs): no console errors.
- Next: Phase D (topic page with sentiment filter, 7/30-day selector, responsive + dark-mode polish).

## v0.5 (Dashboard, React) — Phase D done: topic page + polish
- `TopicPage` (`/topics/:id`): gauge/split and trend from `/analytics/topics/{id}/trend` (window totals summed from the daily buckets), plus the topic's posts from `/topics/{id}/content` with an All/Negative/Neutral/Positive filter and "Show more" (20 at a time).
- 7/30-day selector on the overview, module and topic pages; the window lives in the URL (`?days=30`) so it survives reloads and is shareable.
- Topic names in the module table and the trending list link to the topic page.
- Verified in the browser: topic page, 30-day window, negative filter. Not yet verified: narrow/mobile widths and dark mode (the window resize tool didn't change the viewport; charts and cards use CSS variables, so dark mode should follow).
- Next: Phase E (click through every page, mobile + dark-mode check, fix issues, readme/frontend README, final PROGRESS.md).

## v0.5 (Dashboard, React) — Phase E done: verification and docs. v0.5 COMPLETE
- Clicked through every sidebar module, a trending link to a topic page, the 30-day toggle, the topic sentiment filter and the 404 states; no console errors.
- Checked at 390px wide (iframe harness, since the window-resize tool didn't change the viewport) in light and dark (dark vars forced from the stylesheet): no horizontal overflow, charts/cards/table readable.
- Fixes from the pass: sidebar modules now sorted alphabetically (the API orders by volume, which reshuffled the sidebar per window); mobile nav is one scrollable row instead of three; topic table hides the split column on phones; `tsconfig.tsbuildinfo` gitignored.
- Docs: Dashboard section in readme.md, `frontend/README.md` filled in.
- Not tested: a real phone/OS dark-mode switch (dark was verified by applying the stylesheet's dark variables); no automated frontend tests yet (candidate for v1.0).
- Next: v1.0 Production (hardening, deployment, frontend tests, CI). Nothing from v0.5 is committed yet.
