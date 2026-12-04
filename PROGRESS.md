# PulseIQ — Progress

_Last updated: 2026-12-04_

Roadmap (from PROJECT_BLUEPRINT.md): v0.1 Setup → v0.2 Data Pipeline → v0.3 Sentiment →
v0.4 Analytics → v0.5 Dashboard → v1.0 Production.

## Current status: v0.1 (Project Setup) — complete, pending commit

### Done
- Docs: blueprint, system architecture, API design (`docs/`).
- Docker: `docker-compose.yml` (backend + Postgres 16), backend Dockerfile + `.dockerignore`.
- Backend (`backend/app/`):
  - Config via `pydantic-settings` (`DATABASE_URL` from `.env`; see `.env.example`).
  - DB layer: engine/session, `Base`, `get_db` dependency.
  - Models: `Content`, `Topic` (one topic → many content, `content.topic_id` nullable).
    `app/models/__init__.py` imports all models so string relationships resolve.
  - Migrations: `create_content_table`, `add_topics_table` (FK named `content_topic_id_fkey`).
  - API under `/api/v1` (`app/api/v1/content.py`):
    - `POST /api/v1/content` (409 on duplicate `source_post_id`)
    - `GET /api/v1/content?skip=&limit=` (newest first, max 200)
    - `GET /api/v1/content/{id}` (404 if missing)
    - `GET /health`
  - Tests: `backend/tests/` (pytest + in-memory SQLite), 7 passing. Run `cd backend && pytest`.
- `readme.md` with setup instructions.

### Known gaps / tech debt
- No auth yet (planned endpoints in API_DESIGN.md).
- `engine` has `echo=True` (noisy SQL logs) — make it configurable.
- No CI (GitHub Actions) yet.
- `frontend/package.json`, `roadmap.md`, `ml-service/` are empty placeholders.

## Next: v0.2 — Data Pipeline
1. Reddit scraper in `backend/app/scrapers/reddit.py` using `praw` (needs Reddit API credentials in `.env`).
2. Normalise posts into `ContentCreate` and save them (dedupe on `source_post_id`).
3. Topic endpoints (`POST/GET /api/v1/topics`) and linking content to topics.
4. Scheduled ingestion (e.g. APScheduler or a cron'd script).
5. Additional sources from the blueprint (news, etc.).
