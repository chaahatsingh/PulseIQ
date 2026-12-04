# PulseIQ — Progress

_Last updated: 2026-12-04_

Roadmap (from PROJECT_BLUEPRINT.md): v0.1 Setup → v0.2 Data Pipeline → v0.3 Sentiment →
v0.4 Analytics → v0.5 Dashboard → v1.0 Production.

## Current status: v0.2 (Data Pipeline) — complete and verified live (uncommitted)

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

## Next: v0.3 — Sentiment Engine
1. Decide: sentiment inside backend vs separate `ml-service` (blueprint suggests separate).
2. Sentiment model (e.g. a Transformers model fine-tuned on social text) + `sentiment` columns/table.
3. Score new content after ingestion; expose sentiment in content/topic endpoints.
