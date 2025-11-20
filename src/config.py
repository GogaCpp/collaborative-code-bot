from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Telegram Bot Token
    TELEGRAM_BOT_TOKEN: str

    ADMIN_IDS: list[int] = []

    LOG_LEVEL: str = "ERROR"

    # Poll settings
    POLL_DURATION: int = 60  # seconds
    POLL_OPTIONS_COUNT: int = 4

    AMVERA_MODEL: str
    AMVERA_API_TOKEN: str
    AMVER_TEMPERATURE: float = 0.7

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
