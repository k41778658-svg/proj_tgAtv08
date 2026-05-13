"""Entry point: `python -m bot.main`."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from .config import settings
from .database import db
from .handlers import commands, errors, messages
from .logger import setup_logging
from .middlewares import IncomingLogMiddleware


async def main() -> None:
    setup_logging()
    log = logging.getLogger("bot.main")
    log.info("Starting moderation bot…")

    # DB first — if it's broken, fail fast before we start polling.
    await db.connect()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Middlewares: log every incoming message before routing.
    dp.message.middleware(IncomingLogMiddleware())

    # Routers — order matters: commands first, then moderation, then errors.
    dp.include_router(commands.router)
    dp.include_router(messages.router)
    dp.include_router(errors.router)

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        me = await bot.get_me()
        log.info("Bot @%s (id=%s) started; admin_ids=%s",
                 me.username, me.id, settings.admin_ids_list)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        log.info("Shutting down…")
        await bot.session.close()
        await db.disconnect()
        log.info("Bye.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
