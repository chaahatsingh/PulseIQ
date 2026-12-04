# PulseIQ

AI-powered intelligence platform that collects public content (Reddit, news, etc.), analyses
sentiment, topics and trends, and surfaces them in module dashboards (finance, politics, tech,
jobs, sports, entertainment, cybersecurity).

- Vision & modules: [docs/architecture/PROJECT_BLUEPRINT.md](docs/architecture/PROJECT_BLUEPRINT.md)
- Architecture: [docs/architecture/SYS_ARCHITECTURE.md](docs/architecture/SYS_ARCHITECTURE.md)
- API design: [docs/api/API_DESIGN.md](docs/api/API_DESIGN.md)
- Current status: [PROGRESS.md](PROGRESS.md)

## Tech stack
FastAPI · SQLAlchemy · Alembic · PostgreSQL · Docker — React/TypeScript frontend and an ML service
(Transformers, spaCy, BERTopic) are planned.

## Running locally

```bash
cp .env.example .env                  # Postgres credentials for Docker Compose
cp backend/.env.example backend/.env  # app settings (DB URL, Bluesky)

# Option A: everything in Docker
docker compose up --build

# Option B: backend on your machine, Postgres in Docker
docker compose up -d postgres   # Postgres on localhost:5433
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
```

With Docker, `docker compose up` also starts the `worker` service.

## Tests

```bash
cd backend && pytest
```

Tests use an in-memory SQLite database, so Postgres does not need to be running.
