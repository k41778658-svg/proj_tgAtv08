"""Global error handler.

Anything that escapes a handler ends up here. We log to file and try to
persist a short error row to the DB.
"""

from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import ErrorEvent

from ..database import db

router = Router(name="errors")
log = logging.getLogger(__name__)


@router.error()
async def on_error(event: ErrorEvent) -> bool:
    log.exception("Unhandled exception: %s", event.exception)

    chat_id = None
    chat_title = None
    user_id = None
    username = None
    message_id = None
    message_text = None

    update = event.update
    if update is not None and update.message is not None:
        msg = update.message
        chat_id = msg.chat.id
        chat_title = msg.chat.title
        if msg.from_user:
            user_id = msg.from_user.id
            username = msg.from_user.username
        message_id = msg.message_id
        message_text = (msg.text or msg.caption or "")[:1000] or None

    if chat_id is not None:
        await db.log_action(
            chat_id=chat_id,
            chat_title=chat_title,
            user_id=user_id,
            username=username,
            message_id=message_id,
            action="error",
            reason=f"{event.exception.__class__.__name__}: {event.exception}"[:500],
            message_text=message_text,
        )

    # Return True to mark the update as handled so aiogram doesn't re-raise.
    return True
