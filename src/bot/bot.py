import logging
from telegram.ext import ApplicationBuilder, CommandHandler

from src.bot.handlers.command_handlers import CommandHandlers
# from src.bot.handlers.poll_handlers import PollHandlers
from src.bot.services.poll_service import PollService
from src.bot.services.storage_service import StorageService
from src.config import settings


class PollBot:
    def __init__(self, token: str):
        self.token = token
        self.storage = StorageService()
        self.poll_service = PollService(self.storage)
        self.command_handlers = CommandHandlers(self.poll_service)
        # self.poll_handlers = PollHandlers(self.poll_service)

        self.application = ApplicationBuilder().token(self.token).build()

    def setup_handlers(self):
        self.application.add_handler(CommandHandler("start", self.command_handlers.start))
        self.application.add_handler(CommandHandler("poll", self.command_handlers.create_poll))
        self.application.add_handler(CommandHandler("close_poll", self.command_handlers.close_poll))

        # self.application.add_handler(PollHandler(self.poll_handlers.receive_poll_answer))

        self.application.add_error_handler(self.error_handler)

    async def error_handler(self, update: object, context):
        logging.error(f"Exception while handling an update: {context.error}")

        if update and hasattr(update, 'effective_chat'):
            try:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="Произошла ошибка. Пожалуйста, попробуйте позже."
                )
            except Exception as e:
                logging.error(f"Error sending error message: {e}")

    def run(self):
        try:
            logging.info("Настройка обработчиков бота...")
            self.setup_handlers()

            logging.info("Бот запущен и готов к работе!")
            logging.info(f"Длительность опросов: {settings.POLL_DURATION} секунд")
            logging.info(f"Уровень логирования: {settings.LOG_LEVEL}")

            self.application.run_polling(
                drop_pending_updates=True,  # Игнорировать накопившиеся апдейты
                allowed_updates=["message", "poll", "poll_answer"]
            )

        except Exception as e:
            logging.critical(f"Критическая ошибка при запуске бота: {e}")
            raise

    def stop(self):
        if hasattr(self, 'application'):
            self.application.stop()
            logging.info("Бот остановлен")

    async def shutdown(self):
        if hasattr(self, 'application'):
            await self.application.shutdown()
            logging.info("Бот завершил работу")
