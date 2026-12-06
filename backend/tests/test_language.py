from datetime import datetime

import pytest

from app.clean_languages import clean_non_english
from app.models import Content, ContentSentiment
from app.scrapers.base import ScrapedPost
from app.services.ingestion import ingest_posts
from app.services.language import detect_language, is_target_language

ENGLISH_TEXT = "Apple shares rose sharply after the company beat earnings expectations"
PORTUGUESE_TEXT = "Hoje o mercado caiu muito e os investidores estão preocupados com a inflação"
SPANISH_TEXT = "El mercado de valores cayó hoy porque los inversores temen una recesión"


@pytest.mark.parametrize(
    ("text", "expected"),
    [(ENGLISH_TEXT, "en"), (PORTUGUESE_TEXT, "pt"), (SPANISH_TEXT, "es")],
)
def test_detects_language(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize("text", ["Nvidia 🚀🚀", "#AI #ML", "t", "https://example.com @someone"])
def test_short_or_noisy_text_is_kept(text):
    assert detect_language(text) is None
    assert is_target_language(text)


def test_urls_and_mentions_do_not_affect_detection():
    text = f"@someone.bsky.social {ENGLISH_TEXT} https://example.com/pt-br/noticias #mercado"
    assert detect_language(text) == "en"


def make_post(post_id: str, text: str) -> ScrapedPost:
    return ScrapedPost(
        source="fake", source_post_id=post_id, author="a", text=text,
        url="https://example.com", language="en", published_at=datetime(2026, 12, 1),
    )


def test_ingestion_skips_non_english(db_session):
    posts = [make_post("1", ENGLISH_TEXT), make_post("2", PORTUGUESE_TEXT), make_post("3", SPANISH_TEXT)]

    result = ingest_posts(db_session, posts)

    assert (result.saved, result.skipped_non_english, result.skipped_duplicates) == (1, 2, 0)
    assert [content.source_post_id for content in db_session.query(Content)] == ["1"]


def add_content(db, post_id: str, text: str) -> Content:
    content = Content(
        source="test", source_post_id=post_id, author="a", text=text,
        url="https://example.com", language="en", published_at=datetime(2026, 12, 1),
    )
    db.add(content)
    db.flush()
    db.add(ContentSentiment(
        content_id=content.id, label="neutral", score=0.0,
        positive=0.3, neutral=0.4, negative=0.3, model_name="fake",
    ))
    db.commit()
    return content


def test_cleanup_dry_run_deletes_nothing(db_session):
    add_content(db_session, "1", ENGLISH_TEXT)
    add_content(db_session, "2", PORTUGUESE_TEXT)

    counts = clean_non_english(db_session, delete=False)

    assert counts == {"pt": 1}
    assert db_session.query(Content).count() == 2


def test_cleanup_delete_removes_post_and_sentiment(db_session):
    add_content(db_session, "1", ENGLISH_TEXT)
    add_content(db_session, "2", PORTUGUESE_TEXT)

    clean_non_english(db_session, delete=True)

    assert [content.source_post_id for content in db_session.query(Content)] == ["1"]
    assert db_session.query(ContentSentiment).count() == 1


def test_low_confidence_english_with_names_is_kept():
    text = "GOAL! 45' — Syunik. Syunik 1–0 Sardarapat. Premier League #syunik #armeniapremierleague"
    assert detect_language(text) is None
