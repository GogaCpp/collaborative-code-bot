import logging
import os
from telegram import Update
from telegram.ext import ContextTypes

from src.bot.services.poll_service import PollService
from src.models.models import BotResponse
from src.config import settings


class CommandHandlers:
    def __init__(self, poll_service: PollService):
        self.poll_service = poll_service
        self.log_file = "bot.log"

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "🤖 Привет! Я бот для коллективной построчной генерации кода через голосования!\n\n"
            "📋 Доступные команды:\n"
            "/next - создать следующий опрос с генерацией кода\n"
            "/close - закрыть текущий опрос и перейти к следующему\n"
            "/code - показать текущий сгенерированный код\n"
            "/code_completed - доделать код до компилируемого состояния (админ)\n"
            "/health - статус бота и LLM сервиса\n"
            "/logs - показать последние 100 строк лога (админ)\n"
            "/alllogs - отправить полный лог файлом (админ)\n"
            "/help - показать это сообщение"
        )

    async def next_poll(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        response: BotResponse = await self.poll_service.create_poll(update, context.application)
        await update.message.reply_text(response.message)

    async def close_poll(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        response: BotResponse = await self.poll_service.close_poll(update, context.application)
        await update.message.reply_text(response.message)

    async def show_code(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            chat_id = update.effective_chat.id
            current_code = self.poll_service.storage.get_poll_results(chat_id)
            
            if not current_code or current_code.strip() == "":
                await update.message.reply_text("📝 Код еще не сгенерирован. Используйте /next чтобы начать!")
                return

            formatted_code = f"```python\n{current_code}\n```"
            await update.message.reply_text(
                text=formatted_code,
                parse_mode='MarkdownV2'
            )

        except Exception as e:
            logging.error(f"Ошибка при показе кода: {e}")
            await update.message.reply_text("❌ Ошибка при получении кода")

    async def complete_code(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        response: BotResponse = await self.poll_service.complete_code(update, context.application)
        await update.message.reply_text(response.message)

    async def health_check(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            chat_id = update.effective_chat.id
            active_poll_id, _ = self.poll_service.storage.get_active_poll_by_chat(chat_id)

            status_message = (
                "🤖 **Статус бота:**\n"
                f"• Активный опрос: {'✅' if active_poll_id else '❌'}\n"
                f"• Длительность опроса: {self.poll_service.duration} сек\n"
                f"• LLM сервис: {'✅ Доступен' if self.poll_service.llm_service else '❌ Недоступен'}\n"
            )

            if active_poll_id:
                status_message += f"• ID активного опроса: `{active_poll_id}`\n"

            await update.message.reply_text(
                text=status_message,
                parse_mode='MarkdownV2'
            )

        except Exception as e:
            logging.error(f"Ошибка при проверке здоровья: {e}")
            await update.message.reply_text("❌ Ошибка при проверке статуса")

    async def show_logs(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            if update.effective_user.id not in settings.ADMIN_IDS:
                await update.message.reply_text("❌ Эта команда только для администраторов")
                return

            if not os.path.exists(self.log_file):
                await update.message.reply_text("📝 Файл логов не найден")
                return

            with open(self.log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            if not lines:
                await update.message.reply_text("📝 Лог файл пуст")
                return

            last_100_lines = lines[-100:]
            log_content = ''.join(last_100_lines)

            if len(log_content) > 4000:
                for i in range(0, len(log_content), 4000):
                    chunk = log_content[i:i + 4000]
                    await update.message.reply_text(f"```\n{chunk}\n```", parse_mode='MarkdownV2')
            else:
                await update.message.reply_text(f"```\n{log_content}\n```", parse_mode='MarkdownV2')

            await update.message.reply_text(f"📊 Показано последних {len(last_100_lines)} строк лога")

        except Exception as e:
            logging.error(f"Ошибка при чтении логов: {e}")
            await update.message.reply_text("❌ Ошибка при чтении логов")

    async def send_all_logs(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            if update.effective_user.id not in settings.ADMIN_IDS:
                await update.message.reply_text("❌ Эта команда только для администраторов")
                return

            if not os.path.exists(self.log_file):
                await update.message.reply_text("📝 Файл логов не найден")
                return

            file_size = os.path.getsize(self.log_file)

            if file_size > 50 * 1024 * 1024:
                await update.message.reply_text(
                    f"📁 Файл логов слишком большой ({file_size / 1024 / 1024:.2f} MB). "
                    "Используйте /logs для просмотра последних строк."
                )
                return

            with open(self.log_file, 'rb') as log_file:
                await update.message.reply_document(
                    document=log_file,
                    filename=f"bot_log_{os.path.getctime(self.log_file):.0f}.log",
                    caption=f"📁 Полный лог бота\nРазмер: {file_size / 1024:.2f} KB"
                )

            with open(self.log_file, 'r', encoding='utf-8') as f:
                line_count = sum(1 for _ in f)

            await update.message.reply_text(f"📊 Всего строк в логе: {line_count}")

        except Exception as e:
            logging.error(f"Ошибка при отправке логов: {e}")
            await update.message.reply_text("❌ Ошибка при отправке логов")

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        help_text = (
            "🤖 **Бот для коллективной генерации кода**\n\n"
            "📋 **Команды:**\n"
            "/start - начать работу с ботом\n"
            "/next - создать опрос с вариантами следующей строки кода\n"
            "/sendnext - закрыть текущий опрос и перейти к следующему\n"
            "/code - показать текущий сгенерированный код\n"
            "/code_completed - доделать код до компилируемого состояния\n"
            "/health - статус бота и LLM сервиса\n"
            "/logs - показать последние 100 строк лога (админ)\n"
            "/alllogs - отправить полный лог файлом (админ)\n"
            "/help - показать эту справку\n\n"
            "💡 **Как это работает:**\n"
            "1. Бот генерирует 4 варианта следующей строки кода через ИИ\n"
            "2. Участники голосуют за лучший вариант\n"
            "3. Победивший вариант добавляется к общему коду\n"
            "4. Процесс повторяется для построчной генерации\n\n"
            "⚡ **Автоматический режим:**\n"
            "После завершения опроса автоматически создается следующий!"
        )

        await update.message.reply_text(
            text=help_text,
            parse_mode='MarkdownV2'
        )