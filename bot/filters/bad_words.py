"""Bad-words filter for aiogram messages."""

from __future__ import annotations

import re
from typing import Optional

from aiogram.filters import Filter
from aiogram.types import Message

from ..utils.badwords import BAD_WORDS


def _compile_pattern() -> Optional[re.Pattern[str]]:
    if not BAD_WORDS:
        return None
    # \b doesn't work well with Cyrillic on Python's `re`. Use lookarounds
    # for non-word boundaries that respect unicode word chars.
    escaped = "|".join(re.escape(w) for w in BAD_WORDS)
    return re.compile(
        rf"(?<!\w)({escaped})(?!\w)",
        re.IGNORECASE | re.UNICODE,
    )


_PATTERN = _compile_pattern()


class BadWordsFilter(Filter):
    """Triggers when a message contains a forbidden word.

    When it matches, the handler receives `matched_word` as a kwarg
    (aiogram passes the dict returned from the filter into the handler).
    """

    async def __call__(self, message: Message):
        if _PATTERN is None:
            return False
        text = message.text or message.caption
        if not text:
            return False
        m = _PATTERN.search(text)
        if not m:
            return False
        return {"matched_word": m.group(1)}
