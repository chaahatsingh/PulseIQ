"""Find (and optionally delete) stored posts that aren't English.

Usage:
    python -m app.clean_languages            # dry run: report only
    python -m app.clean_languages --delete   # delete them (their sentiment rows go too)
"""

import argparse
from collections import Counter
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models import Content
from app.services.language import TARGET_LANGUAGE, detect_language

SAMPLES_PER_LANGUAGE = 3
SAMPLE_CHARS = 80


def find_non_english_content(db: Session) -> list[tuple[Content, str]]:
    """Every stored post confidently detected as non-English, with its detected language."""
    target_code = TARGET_LANGUAGE.iso_code_639_1.name.lower()
    flagged = []
    for content in db.scalars(select(Content).order_by(Content.id)):
        detected = detect_language(content.text)
        if detected is not None and detected != target_code:
            flagged.append((content, detected))
    return flagged


def clean_non_english(db: Session, delete: bool) -> Counter:
    flagged = find_non_english_content(db)
    counts = Counter(language for _, language in flagged)

    samples_shown: Counter = Counter()
    for content, language in flagged:
        if samples_shown[language] < SAMPLES_PER_LANGUAGE:
            samples_shown[language] += 1
            preview = content.text.replace("\n", " ")[:SAMPLE_CHARS]
            print(f"  [{language}] #{content.id} ({content.source}): {preview}")

    if delete and flagged:
        for content, _ in flagged:
            db.delete(content)  # ORM delete so the sentiment row cascades on SQLite too
        db.commit()

    return counts


def main(session_factory: Callable[[], Session] = SessionLocal) -> None:
    parser = argparse.ArgumentParser(description="Report or delete non-English posts.")
    parser.add_argument("--delete", action="store_true", help="actually delete (default: dry run)")
    args = parser.parse_args()

    with session_factory() as db:
        counts = clean_non_english(db, delete=args.delete)

    total = sum(counts.values())
    summary = ", ".join(f"{language}={count}" for language, count in counts.most_common()) or "none"
    action = "Deleted" if args.delete else "Would delete"
    print(f"{action} {total} non-English posts ({summary}).")
    if total and not args.delete:
        print("Re-run with --delete to remove them.")


if __name__ == "__main__":
    main()
