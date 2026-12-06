from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.crud.topic import get_or_create_topic
from app.models import Content
from app.scrapers.base import ScrapedPost
from app.services.language import is_target_language

# Fallback when a scraper gives a topic name but no category.
DEFAULT_CATEGORY = "general"


@dataclass
class IngestionResult:
    fetched: int
    saved: int
    skipped_duplicates: int
    skipped_non_english: int = 0


def ingest_posts(db: Session, posts: list[ScrapedPost]) -> IngestionResult:
    """Save scraped posts, skipping ones already stored (by source_post_id) or not in English."""
    incoming_ids = {post.source_post_id for post in posts}

    # One query for all known IDs instead of one query per post.
    already_saved_ids = {
        row.source_post_id
        for row in db.query(Content.source_post_id).filter(Content.source_post_id.in_(incoming_ids))
    }

    topic_cache: dict[str, int] = {}
    seen_in_batch: set[str] = set()
    saved = 0
    skipped_non_english = 0

    for post in posts:
        # A feed can repeat an item within one fetch, so dedupe the batch too.
        if post.source_post_id in already_saved_ids or post.source_post_id in seen_in_batch:
            continue
        seen_in_batch.add(post.source_post_id)

        if not is_target_language(post.text):
            skipped_non_english += 1
            continue

        topic_id = None
        if post.topic_name:
            if post.topic_name not in topic_cache:
                topic = get_or_create_topic(db, post.topic_name, post.topic_category or DEFAULT_CATEGORY)
                topic_cache[post.topic_name] = topic.id
            topic_id = topic_cache[post.topic_name]

        content_fields = post.model_dump(exclude={"topic_name", "topic_category"})
        db.add(Content(**content_fields, topic_id=topic_id))
        saved += 1

    db.commit()

    return IngestionResult(
        fetched=len(posts),
        saved=saved,
        skipped_duplicates=len(posts) - saved - skipped_non_english,
        skipped_non_english=skipped_non_english,
    )
