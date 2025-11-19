from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Telegram Bot Token
    TELEGRAM_BOT_TOKEN: str

    # TODO Admin user IDs
    ADMIN_IDS: List[int] = []

    LOG_LEVEL: str = "ERROR"

    # TODO Redis ??
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # Poll settings
    POLL_DURATION: int = 60  # seconds
    POLL_OPTIONS_COUNT: int = 4  # ? TODO POLL_OPTIONS_COUNT

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
