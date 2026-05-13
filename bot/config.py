"""Application settings loaded from environment / .env file."""

from __future__ import annotations

from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Telegram ---
    bot_token: str
    # Comma-separated list of admin user IDs. Parsed via the property below.
    admin_ids: str = ""

    # --- PostgreSQL ---
    postgres_host: str
    postgres_port: int = 5432
    postgres_db: str = "moderation_bot"
    postgres_user: str
    postgres_password: str
    # disable | allow | prefer | require | verify-ca | verify-full
    postgres_ssl: str = "prefer"

    # --- Logging ---
    log_level: str = "INFO"
    log_file: str = "/app/logs/bot.log"

    @property
    def admin_ids_list(self) -> List[int]:
        """Parse ADMIN_IDS="1,2,3" into [1, 2, 3]."""
        if not self.admin_ids:
            return []
        result: List[int] = []
        for chunk in self.admin_ids.split(","):
            chunk = chunk.strip()
            if not chunk:
                continue
            try:
                result.append(int(chunk))
            except ValueError:
                continue
        return result

    @property
    def database_dsn(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()  # type: ignore[call-arg]
