from telegram import Update
from telegram.ext import ContextTypes

from src.bot.services.poll_service import PollService
from src.models.models import BotResponse


class CommandHandlers:
    def __init__(self, poll_service: PollService):
        self.poll_service = poll_service

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "Привет! Я бот для создания опросов.\n"
            "Используй команды:\n"
            "/poll - создать новый опрос\n"
            "/close_poll - закрыть текущий опрос и собрать результаты\n"
            "/results - посмотреть результаты\n"
            "/active_polls - показать активные опросы"
        )

    async def create_poll(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        response: BotResponse = await self.poll_service.create_poll(update, context.application)
        await update.message.reply_text(response.message)

    async def close_poll(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        response: BotResponse = await self.poll_service.close_poll(update, context.application)
        await update.message.reply_text(response.message)
