import logging
from src.bot.bot import PollBot
from src.config import settings

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=getattr(logging, settings.LOG_LEVEL)
)

if __name__ == "__main__":
    logging.info("Запуск бота с настройками:")
    logging.info(f"Длительность опроса: {settings.POLL_DURATION} сек")
    logging.info(f"Уровень логирования: {settings.LOG_LEVEL}")

    bot = PollBot(settings.TELEGRAM_BOT_TOKEN)
    bot.run()
