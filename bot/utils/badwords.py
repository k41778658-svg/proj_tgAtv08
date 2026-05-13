"""Bad words list used by filters.bad_words.

Edit this list to suit your community. Words are matched as whole tokens
case-insensitively (see filters/bad_words.py).
"""

from __future__ import annotations

BAD_WORDS: list[str] = [
    # English examples
    "spam",
    "scam",
    "casino",
    "viagra",
    "porn",
    "nsfw",
    # Russian examples (placeholders — replace with your real list)
    "спам",
    "казино",
    "ставки",
    "крипта",
    "развод",
]
