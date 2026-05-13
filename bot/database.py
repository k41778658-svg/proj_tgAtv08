"""Async PostgreSQL access layer.

Single global `db` instance. Holds an asyncpg connection pool and offers
high-level helpers for logging moderation actions and fetching stats.
"""

from __future__ import annotations

import logging
from typing import Optional

import asyncpg

from .config import settings

log = logging.getLogger(__name__)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS moderation_logs (
    id           BIGSERIAL PRIMARY KEY,
    chat_id      BIGINT NOT NULL,
    chat_title   TEXT,
    user_id      BIGINT,
    username     TEXT,
    message_id   BIGINT,
    action       VARCHAR(50) NOT NULL,
    reason       TEXT,
    message_text TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_modlogs_chat    ON moderation_logs (chat_id);
CREATE INDEX IF NOT EXISTS idx_modlogs_user    ON moderation_logs (user_id);
CREATE INDEX IF NOT EXISTS idx_modlogs_action  ON moderation_logs (action);
CREATE INDEX IF NOT EXISTS idx_modlogs_created ON moderation_logs (created_at DESC);
"""


class Database:
    def __init__(self) -> None:
        self.pool: Optional[asyncpg.Pool] = None

    async def connect(self) -> None:
        self.pool = await asyncpg.create_pool(
            host=settings.postgres_host,
            port=settings.postgres_port,
            database=settings.postgres_db,
            user=settings.postgres_user,
            password=settings.postgres_password,
            ssl=settings.postgres_ssl,
            min_size=1,
            max_size=10,
            command_timeout=30,
        )
        await self._init_schema()
        log.info(
            "Connected to PostgreSQL %s:%s/%s (ssl=%s)",
            settings.postgres_host,
            settings.postgres_port,
            settings.postgres_db,
            settings.postgres_ssl,
        )

    async def disconnect(self) -> None:
        if self.pool:
            await self.pool.close()
            self.pool = None
            log.info("Disconnected from PostgreSQL")

    async def _init_schema(self) -> None:
        assert self.pool is not None
        async with self.pool.acquire() as conn:
            await conn.execute(SCHEMA_SQL)

    async def log_action(
        self,
        *,
        chat_id: int,
        chat_title: Optional[str],
        user_id: Optional[int],
        username: Optional[str],
        message_id: Optional[int],
        action: str,
        reason: Optional[str],
        message_text: Optional[str],
    ) -> None:
        """Persist a row into moderation_logs. Never raises — only logs."""
        if self.pool is None:
            log.warning("DB pool is not initialised, dropping action=%s", action)
            return
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO moderation_logs
                        (chat_id, chat_title, user_id, username,
                         message_id, action, reason, message_text)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    """,
                    chat_id,
                    chat_title,
                    user_id,
                    username,
                    message_id,
                    action,
                    reason,
                    message_text,
                )
        except Exception as exc:  # noqa: BLE001 — DB must never break the bot
            log.exception("Failed to write moderation_logs row: %s", exc)

    async def get_chat_stats(self, chat_id: int) -> dict:
        """Aggregated counters for a single chat."""
        if self.pool is None:
            return {"received": 0, "deleted": 0, "errors": 0}
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT
                    COUNT(*) FILTER (WHERE action = 'message_received') AS received,
                    COUNT(*) FILTER (WHERE action = 'message_deleted')  AS deleted,
                    COUNT(*) FILTER (WHERE action = 'error')            AS errors
                FROM moderation_logs
                WHERE chat_id = $1
                """,
                chat_id,
            )
        return {
            "received": int(row["received"] or 0),
            "deleted":  int(row["deleted"] or 0),
            "errors":   int(row["errors"] or 0),
        }


# Single shared instance
db = Database()
