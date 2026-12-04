from datetime import datetime

from app.ingest import run_ingestion
from app.models import Content
from app.scrapers.base import BaseScraper, ScrapedPost
from tests.conftest import TestingSessionLocal


class FakeScraper(BaseScraper):
    source_name = "fake"

    def fetch(self):
        return [
            ScrapedPost(
                source="fake",
                source_post_id=f"fake-{index}",
                author="a",
                text="t",
                url="https://example.com",
                language="en",
                published_at=datetime(2026, 12, 1),
            )
            for index in range(3)
        ]


class FailingScraper(BaseScraper):
    source_name = "failing"

    def fetch(self):
        raise RuntimeError("source is down")


def test_failing_source_does_not_block_others(db_session):
    scrapers = {"failing": FailingScraper, "fake": FakeScraper}
    results = run_ingestion(["failing", "fake"], session_factory=TestingSessionLocal, scrapers=scrapers)

    assert results["failing"] is None
    assert results["fake"].saved == 3
    assert db_session.query(Content).count() == 3


def test_second_run_saves_nothing_new(db_session):
    scrapers = {"fake": FakeScraper}
    run_ingestion(["fake"], session_factory=TestingSessionLocal, scrapers=scrapers)
    results = run_ingestion(["fake"], session_factory=TestingSessionLocal, scrapers=scrapers)
    assert (results["fake"].saved, results["fake"].skipped_duplicates) == (0, 3)
