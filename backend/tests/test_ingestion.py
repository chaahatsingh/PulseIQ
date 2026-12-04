from datetime import datetime

from app.models import Content, Topic
from app.scrapers.base import ScrapedPost
from app.services.ingestion import ingest_posts


def make_post(post_id: str, topic_name: str | None = None, topic_category: str | None = None) -> ScrapedPost:
    return ScrapedPost(
        source="test",
        source_post_id=post_id,
        author="author",
        text=f"text {post_id}",
        url=f"https://example.com/{post_id}",
        language="en",
        published_at=datetime(2026, 12, 1, 12, 0),
        topic_name=topic_name,
        topic_category=topic_category,
    )


def test_saves_new_posts(db_session):
    result = ingest_posts(db_session, [make_post("a"), make_post("b")])
    assert (result.fetched, result.saved, result.skipped_duplicates) == (2, 2, 0)
    assert db_session.query(Content).count() == 2


def test_skips_posts_already_in_database(db_session):
    ingest_posts(db_session, [make_post("a")])
    result = ingest_posts(db_session, [make_post("a"), make_post("b")])
    assert (result.saved, result.skipped_duplicates) == (1, 1)
    assert db_session.query(Content).count() == 2


def test_skips_duplicates_within_one_batch(db_session):
    result = ingest_posts(db_session, [make_post("a"), make_post("a")])
    assert (result.saved, result.skipped_duplicates) == (1, 1)


def test_creates_topic_once_and_links_content(db_session):
    ingest_posts(db_session, [make_post("a", "Stock Market", "finance"), make_post("b", "Stock Market", "finance")])
    ingest_posts(db_session, [make_post("c", "Stock Market", "finance")])

    topics = db_session.query(Topic).all()
    assert [(topic.name, topic.category) for topic in topics] == [("Stock Market", "finance")]
    assert all(item.topic_id == topics[0].id for item in db_session.query(Content))


def test_topic_without_category_uses_default(db_session):
    ingest_posts(db_session, [make_post("a", "Misc")])
    assert db_session.query(Topic).one().category == "general"


def test_post_without_topic_has_no_topic_id(db_session):
    ingest_posts(db_session, [make_post("a")])
    assert db_session.query(Content).one().topic_id is None
