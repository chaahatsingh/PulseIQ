# PulseIQ

AI-powered intelligence platform that collects public content (Bluesky, news RSS), analyses
sentiment, topics and trends, and surfaces them in module dashboards (finance, politics, tech,
jobs, sports, entertainment, cybersecurity).

- Vision & modules: [docs/architecture/PROJECT_BLUEPRINT.md](docs/architecture/PROJECT_BLUEPRINT.md)
- Architecture: [docs/architecture/SYS_ARCHITECTURE.md](docs/architecture/SYS_ARCHITECTURE.md)
- API design: [docs/api/API_DESIGN.md](docs/api/API_DESIGN.md)
- Current status: [PROGRESS.md](PROGRESS.md)

## Tech stack
FastAPI · SQLAlchemy · Alembic · PostgreSQL · Docker · PyTorch/Transformers (ML service) —
React/TypeScript frontend planned.

## Running locally

```bash
cp .env.example .env                  # Postgres credentials for Docker Compose
cp backend/.env.example backend/.env  # app settings (DB URL, Bluesky)

# Option A: everything in Docker
docker compose up --build
docker compose exec backend alembic upgrade head   # create/upgrade tables

# Option B: backend on your machine, Postgres + ML service in Docker
docker compose up -d postgres ml-service   # Postgres on localhost:5433, ML on :8001
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## Data ingestion

Sources: Bluesky keyword search and news RSS feeds (configured in
`backend/app/scrapers/sources_config.py`). Bluesky needs `BLUESKY_HANDLE` and an app password
(`BLUESKY_APP_PASSWORD`) in `backend/.env`.

```bash
cd backend
python -m app.ingest                 # run all sources once
python -m app.ingest --source rss    # one source
python -m app.worker                 # run every 30 min (INGEST_INTERVAL_MINUTES)
python -m app.clean_languages        # list stored non-English posts (add --delete to remove)
```

Non-English posts are dropped at ingestion (the sentiment model is English-only). Detection
uses `lingua` on the text itself, since Bluesky's language tags are self-reported and often wrong.

With Docker, `docker compose up` also starts the `worker` service, which ingests and then
scores sentiment every 30 minutes.

## Sentiment

`ml-service/` (port 8001) runs `cardiffnlp/twitter-roberta-base-sentiment-latest` on CPU.
The model (~480 MB) downloads on first start into the `ml_models` volume. See
[ml-service/README.md](ml-service/README.md).

Each post gets a `label` (negative / neutral / positive) and a `score` from −1 to +1
(P(positive) − P(negative)). Use `score` for averages; `label` for filtering.

```bash
cd backend
python -m app.score               # score everything not yet scored (backfill)
python -m app.score --limit 100
```

API:
- `GET /api/v1/content?sentiment=negative` — content includes a `sentiment` object (`null` until scored)
- `GET /api/v1/topics/{id}/content?sentiment=positive`
- `GET /api/v1/topics/{id}/sentiment` — counts, percentages and average score for a topic

If the ML service is down, ingestion still saves posts; they are scored on a later run.

## Analytics

- `GET /api/v1/analytics/topics/{id}/trend?interval=day&days=7` — volume and sentiment per time bucket
- `GET /api/v1/analytics/categories/{category}/trend?interval=hour&days=2` — same, across a category's topics
- `GET /api/v1/analytics/trending?hours=24` — topics ranked by volume spike vs their usual level, with sentiment shift
- `GET /api/v1/modules/{category}?days=7` — one module's sentiment, daily trend, topics and most positive/negative posts
- `GET /api/v1/dashboard?days=7` — global sentiment, per-category summaries and trending topics

Buckets are UTC and include empty periods. Trends only fill in while the worker is running.

## Dashboard

React + TypeScript + Vite app in `frontend/`, served by the `frontend` Docker service (no local Node needed):

```bash
docker compose up -d frontend   # http://localhost:5173 (backend must be up too)
```

Pages: **Overview** (sentiment gauge, a card per module, trending topics), **module** (daily trend, per-topic table, most positive/negative posts) and **topic** (trend plus a filterable post list). A 7/30-day selector on each page is kept in the URL (`?days=30`). Modules in the sidebar come from the API, so a new category appears without a frontend change. See `frontend/README.md` for details.

## Tests

```bash
cd backend && pytest                                      # backend
docker compose run --rm --no-deps ml-service pytest       # ML service (fake model)
docker compose run --rm --no-deps -e RUN_MODEL_TESTS=1 ml-service pytest   # + real model
```

Tests use an in-memory SQLite database, so Postgres does not need to be running.
