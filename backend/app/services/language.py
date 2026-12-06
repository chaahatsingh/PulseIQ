"""Detect post language so non-English content doesn't reach the (English-only) sentiment model.

Bluesky's language tag is chosen by the author's app and is often wrong, so we check the text itself.
"""

import re
from functools import lru_cache

from lingua import Language, LanguageDetector, LanguageDetectorBuilder

TARGET_LANGUAGE = Language.ENGLISH

# Restricting candidates keeps memory low and avoids rare-language false positives.
CANDIDATE_LANGUAGES = [
    Language.ENGLISH, Language.SPANISH, Language.PORTUGUESE, Language.FRENCH, Language.GERMAN,
    Language.ITALIAN, Language.DUTCH, Language.POLISH, Language.TURKISH, Language.RUSSIAN,
    Language.JAPANESE, Language.KOREAN, Language.CHINESE, Language.ARABIC, Language.HINDI,
    Language.INDONESIAN,
]

# Below this many words detection is unreliable (e.g. "Nvidia 🚀🚀" reads as Spanish), so we keep the post.
MIN_WORDS_FOR_DETECTION = 4

# Only trust a verdict this confident. English sports posts full of team names ("Mohammedan Dhaka
# 0–0 Bangladesh Police") score ~0.3-0.4 for random languages; real foreign posts score 0.5+.
MIN_CONFIDENCE = 0.5

NOISE_PATTERN = re.compile(r"https?://\S+|www\.\S+|[@#]\w[\w.\-]*")
WORD_PATTERN = re.compile(r"[^\W\d_]{2,}")  # letters only, 2+ chars


@lru_cache(maxsize=1)
def get_detector() -> LanguageDetector:
    return LanguageDetectorBuilder.from_languages(*CANDIDATE_LANGUAGES).build()


def detect_language(text: str) -> str | None:
    """ISO 639-1 code (e.g. "en", "pt"), or None when the text is too short or ambiguous."""
    cleaned = NOISE_PATTERN.sub(" ", text)
    if len(WORD_PATTERN.findall(cleaned)) < MIN_WORDS_FOR_DETECTION:
        return None
    # Sorted most likely first; values sum to 1 across the candidate languages.
    best_guess = get_detector().compute_language_confidence_values(cleaned)[0]
    if best_guess.value < MIN_CONFIDENCE:
        return None
    return best_guess.language.iso_code_639_1.name.lower()


def is_target_language(text: str) -> bool:
    """True unless we're confident the text is not English (uncertain posts are kept)."""
    detected = detect_language(text)
    return detected is None or detected == TARGET_LANGUAGE.iso_code_639_1.name.lower()
