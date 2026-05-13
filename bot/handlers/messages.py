"""Message-level moderation handlers.

The middleware logs every incoming message. These handlers fire only when
a filter matches, delete the offending message and write a record to DB.
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import Message

from ..database import db
from ..filters.bad_words import BadWordsFilter
from ..filters.spam import LinkFilter

router = Router(name="messages")
log = logging.getLogger(__name__)

# Only act in group chats.
_GROUP_CHAT = F.chat.type.in_({"group", "supergroup"})


@router.message(_GROUP_CHAT, BadWordsFilter())
async def handle_bad_words(message: Message, matched_word: str) -> None:
    await _delete_and_log(
        message,
        reason=f"bad_word: {matched_word!r}",
    )


@router.message(_GROUP_CHAT, LinkFilter())
async def handle_links(message: Message, matched_link: str) -> None:
    await _delete_and_log(
        message,
        reason=f"link: {matched_link[:80]}",
    )


async def _delete_and_log(message: Message, reason: str) -> None:
    user = message.from_user
    chat = message.chat
    msg_text = (message.text or message.caption or "")[:1000] or None

    try:
        await message.delete()
        log.warning(
            "deleted chat=%s user=%s(@%s) msg_id=%s reason=%s",
            chat.id,
            user.id if user else None,
            user.username if user else None,
            message.message_id,
            reason,
        )
        await db.log_action(
            chat_id=chat.id,
            chat_title=chat.title,
            user_id=user.id if user else None,
            username=user.username if user else None,
            message_id=message.message_id,
            action="message_deleted",
            reason=reason,
            message_text=msg_text,
        )

    except (TelegramBadRequest, TelegramForbiddenError) as exc:
        # The bot probably has no permission to delete messages.
        log.error(
            "cannot delete chat=%s msg_id=%s reason=%s err=%s",
            chat.id, message.message_id, reason, exc,
        )
        await db.log_action(
            chat_id=chat.id,
            chat_title=chat.title,
            user_id=user.id if user else None,
            username=user.username if user else None,
            message_id=message.message_id,
            action="error",
            reason=f"delete_failed ({reason}): {exc.__class__.__name__}: {exc}",
            message_text=msg_text,
        )
