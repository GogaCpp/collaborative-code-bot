import logging
from telegram.ext import ApplicationBuilder, CommandHandler

from src.bot.handlers.command_handlers import CommandHandlers
from src.bot.services.poll_service import PollService
from src.bot.services.storage_service import StorageService
from src.config import settings


class PollBot:
    def __init__(self, token: str):
        self.token = token
        self.storage = StorageService()
        self.poll_service = PollService(self.storage)
        self.command_handlers = CommandHandlers(self.poll_service)

        self.application = ApplicationBuilder().token(self.token).build()

    def setup_handlers(self):
        self.application.add_handler(CommandHandler("start", self.command_handlers.start))
        self.application.add_handler(CommandHandler("next", self.command_handlers.next_poll))
        self.application.add_handler(CommandHandler("sendnow", self.command_handlers.close_poll))
        self.application.add_handler(CommandHandler("code", self.command_handlers.show_code))
        self.application.add_handler(CommandHandler("code_completed", self.command_handlers.complete_code))
        self.application.add_handler(CommandHandler("health", self.command_handlers.health_check))
        self.application.add_handler(CommandHandler("help", self.command_handlers.help_command))
        self.application.add_handler(CommandHandler("logs", self.command_handlers.show_logs))
        self.application.add_handler(CommandHandler("alllogs", self.command_handlers.send_all_logs))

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
