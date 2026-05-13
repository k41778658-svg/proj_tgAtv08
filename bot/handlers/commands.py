"""Slash-command handlers (work in PM and in groups)."""

from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from ..config import settings
from ..database import db

router = Router(name="commands")
log = logging.getLogger(__name__)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "👋 <b>Я бот-модератор.</b>\n\n"
        "Добавьте меня в чат и выдайте право «Удалять сообщения». "
        "После этого я начну удалять спам и сообщения с запрещёнными словами.\n\n"
        "Команды:\n"
        "/help — что я умею\n"
        "/stats — статистика по этому чату (для админов бота)"
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "ℹ️ <b>Что я делаю</b>\n\n"
        "• удаляю сообщения с запрещёнными словами (см. <code>bot/utils/badwords.py</code>);\n"
        "• удаляю сообщения с внешними ссылками и приглашениями;\n"
        "• веду журнал всех событий в PostgreSQL и в файл логов.\n\n"
        "Чтобы я работал, у меня должны быть права администратора с возможностью удалять сообщения."
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not message.from_user or message.from_user.id not in settings.admin_ids_list:
        await message.reply("⛔ Команда доступна только администраторам бота.")
        return

    stats = await db.get_chat_stats(message.chat.id)
    await message.reply(
        "📊 <b>Статистика чата</b>\n"
        f"• получено сообщений: <b>{stats['received']}</b>\n"
        f"• удалено: <b>{stats['deleted']}</b>\n"
        f"• ошибок: <b>{stats['errors']}</b>"
    )
    log.info("stats requested by user=%s chat=%s", message.from_user.id, message.chat.id)
