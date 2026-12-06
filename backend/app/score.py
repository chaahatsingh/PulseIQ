"""Score sentiment for content that hasn't been scored yet (also used as a backfill).

Usage:
    python -m app.score               # everything unscored
    python -m app.score --limit 100   # at most 100 items
"""

import argparse
import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.ingest import configure_logging
from app.services.ml_client import SentimentClient
from app.services.sentiment import ScoringResult, score_unscored_content

logger = logging.getLogger("pulseiq.score")


def run_scoring(
    session_factory: Callable[[], Session] = SessionLocal,
    client_factory: Callable[[], SentimentClient] = SentimentClient,
    max_items: int | None = None,
) -> ScoringResult | None:
    """Returns the result, or None if scoring failed (e.g. ML service down)."""
    try:
        with session_factory() as db:
            result = score_unscored_content(db, client_factory(), max_items=max_items)
        logger.info("sentiment: scored=%d batches=%d", result.scored, result.batches)
        return result
    except Exception:
        # Already-committed batches are kept; the rest is retried on the next run.
        logger.exception("sentiment: scoring failed")
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Score sentiment for unscored content.")
    parser.add_argument("--limit", type=int, default=None, help="max items to score")
    args = parser.parse_args()

    configure_logging()
    if run_scoring(max_items=args.limit) is None:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
