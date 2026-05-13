"""Middleware that logs every incoming message before handlers run.

We use a middleware (not a handler) so that the logging happens even if
another handler later deletes / forwards / replies to the message — and
so that we don't compete with handlers for the same event.
"""

from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from ..database import db

log = logging.getLogger(__name__)

# Truncate stored text to keep DB rows reasonable.
_TEXT_LIMIT_DB = 1000
_TEXT_LIMIT_LOG = 200


class IncomingLogMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if isinstance(event, Message):
            await self._log(event)
        return await handler(event, data)

    @staticmethod
    async def _log(message: Message) -> None:
        chat = message.chat
        user = message.from_user
        raw_text = (message.text or message.caption or "")

        log.info(
            "incoming chat=%s(%r) type=%s user=%s(@%s) msg_id=%s text=%r",
            chat.id,
            chat.title,
            chat.type,
            user.id if user else None,
            user.username if user else None,
            message.message_id,
            raw_text[:_TEXT_LIMIT_LOG],
        )

        # Persist to DB only group/supergroup messages — private chats are
        # mostly command interactions and bloat the table.
        if chat.type not in {"group", "supergroup"}:
            return

        await db.log_action(
            chat_id=chat.id,
            chat_title=chat.title,
            user_id=user.id if user else None,
            username=user.username if user else None,
            message_id=message.message_id,
            action="message_received",
            reason=None,
            message_text=raw_text[:_TEXT_LIMIT_DB] or None,
        )
