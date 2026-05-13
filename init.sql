-- Создаётся автоматически при первом запуске контейнера postgres.
-- Также схема накатывается из bot.database при старте — это дублирующая страховка.

CREATE TABLE IF NOT EXISTS moderation_logs (
    id           BIGSERIAL PRIMARY KEY,
    chat_id      BIGINT NOT NULL,
    chat_title   TEXT,
    user_id      BIGINT,
    username     TEXT,
    message_id   BIGINT,
    action       VARCHAR(50) NOT NULL,           -- message_received | message_deleted | error | command
    reason       TEXT,
    message_text TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_modlogs_chat    ON moderation_logs (chat_id);
CREATE INDEX IF NOT EXISTS idx_modlogs_user    ON moderation_logs (user_id);
CREATE INDEX IF NOT EXISTS idx_modlogs_action  ON moderation_logs (action);
CREATE INDEX IF NOT EXISTS idx_modlogs_created ON moderation_logs (created_at DESC);
