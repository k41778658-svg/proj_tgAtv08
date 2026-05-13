"""Spam / link filter."""

from __future__ import annotations

import re

from aiogram.filters import Filter
from aiogram.types import Message

# Matches:
#   http(s)://...
#   www.example.com
#   t.me/joinchat... or t.me/+abc...
#   telegram.me/...
_LINK_RE = re.compile(
    r"(?i)\b(?:https?://\S+|www\.\S+|t\.me/\S+|telegram\.me/\S+)",
)


class LinkFilter(Filter):
    """Triggers when a message contains an external link or invite."""

    async def __call__(self, message: Message):
        text = message.text or message.caption
        if not text:
            return False
        m = _LINK_RE.search(text)
        if not m:
            return False
        return {"matched_link": m.group(0)}
