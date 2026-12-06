"""Run scrapers and save their posts.

Usage:
    python -m app.ingest                  # all sources
    python -m app.ingest --source rss     # one source
"""

import argparse
import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.scrapers.base import BaseScraper
from app.scrapers.bluesky import BlueskyScraper
from app.scrapers.rss import RssScraper
from app.services.ingestion import IngestionResult, ingest_posts

logger = logging.getLogger("pulseiq.ingest")

# Add new sources here; the CLI and the worker pick them up automatically.
SCRAPERS: dict[str, Callable[[], BaseScraper]] = {
    "bluesky": BlueskyScraper,
    "rss": RssScraper,
}


def run_ingestion(
    source_names: list[str],
    session_factory: Callable[[], Session] = SessionLocal,
    scrapers: dict[str, Callable[[], BaseScraper]] = SCRAPERS,
) -> dict[str, IngestionResult | None]:
    """Run each source independently; returns its result, or None if it failed."""
    results: dict[str, IngestionResult | None] = {}

    for source_name in source_names:
        # A failure in one source (bad credentials, outage) must not block the others.
        try:
            posts = scrapers[source_name]().fetch()
            with session_factory() as db:
                result = ingest_posts(db, posts)
            logger.info(
                "%s: fetched=%d saved=%d duplicates=%d non_english=%d",
                source_name, result.fetched, result.saved, result.skipped_duplicates,
                result.skipped_non_english,
            )
            results[source_name] = result
        except Exception:
            logger.exception("%s: ingestion failed", source_name)
            results[source_name] = None

    return results


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # httpx logs every request at INFO, which drowns out our summary lines.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch posts from external sources and save them.")
    parser.add_argument("--source", choices=[*SCRAPERS, "all"], default="all")
    args = parser.parse_args()

    configure_logging()
    source_names = list(SCRAPERS) if args.source == "all" else [args.source]
    results = run_ingestion(source_names)

    if any(result is None for result in results.values()):
        raise SystemExit(1)  # non-zero exit so scripts/CI notice failures


if __name__ == "__main__":
    main()
