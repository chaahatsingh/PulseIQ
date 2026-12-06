"""Long-running process that runs ingestion on a schedule.

Kept separate from the API: with uvicorn --reload or several API workers, a
scheduler inside FastAPI would start once per process and duplicate every job.

Usage:
    python -m app.worker
"""

import logging
from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import settings
from app.ingest import SCRAPERS, configure_logging, run_ingestion
from app.score import run_scoring

logger = logging.getLogger("pulseiq.worker")


def ingest_and_score() -> None:
    run_ingestion(list(SCRAPERS))
    # Scores everything still unscored, so posts missed while the ML service
    # was down get picked up on a later run.
    run_scoring()


def main() -> None:
    configure_logging()
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        ingest_and_score,
        trigger="interval",
        minutes=settings.ingest_interval_minutes,
        next_run_time=datetime.now(),  # run once immediately on startup
        max_instances=1,  # never overlap if a run takes longer than the interval
        coalesce=True,  # after downtime, run once instead of catching up every missed run
    )
    logger.info("Worker started: ingesting + scoring every %d minutes", settings.ingest_interval_minutes)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Worker stopped")


if __name__ == "__main__":
    main()
