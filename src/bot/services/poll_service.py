import logging
import random
import asyncio

from telegram import Poll, Update

from src.bot.services.storage_service import StorageService
from src.models.models import CreatePollRequest, BotResponse
from src.config import settings
from src.bot.services.llm_service import OllamaLangChainService


class PollService:
    def __init__(self, storage: StorageService):
        self.storage = storage
        self.duration = settings.POLL_DURATION
        self.llm_service = OllamaLangChainService()

    async def create_poll(self, update: Update, application) -> BotResponse:
        chat_id = update.effective_chat.id

        active_poll_id, _ = self.storage.get_active_poll_by_chat(chat_id)
        if active_poll_id:
            return BotResponse(
                success=False,
                message="В этом чате уже есть активный опрос! Используйте /close_poll чтобы закрыть его."
            )

        try:
            current_results = self.storage.get_poll_results(chat_id)
            code = f"КОД:\n```python{current_results}\n```"

            await update.message.reply_text(
                text=code,
                parse_mode='MarkdownV2'
            )

            llm_options = self.llm_service.generate_code_options(current_results)

            poll_request = CreatePollRequest(
                question="Выберите следующую строку кода:",
                options=llm_options,
                duration=self.duration
            )

            message = await update.message.reply_poll(
                question=poll_request.question,
                options=poll_request.options,
                type=Poll.REGULAR,
                is_anonymous=poll_request.is_anonymous,
                allows_multiple_answers=poll_request.allows_multiple_answers,
                open_period=poll_request.duration,
            )

            poll_data = {
                'message_id': message.message_id,
                'chat_id': chat_id,
                'question': poll_request.question,
                'options': poll_request.options,
                'start_time': update.message.date or asyncio.get_event_loop().time(),
                'duration': poll_request.duration,
                'creator_id': update.effective_user.id,
                'chat_id_for_next': chat_id,
                'bot': application.bot
            }

            if not self.storage.add_active_poll(message.poll.id, poll_data):
                return BotResponse(
                    success=False,
                    message="Ошибка при сохранении данных опроса"
                )

            asyncio.create_task(self.wait_and_next(message.poll.id, application))

            return BotResponse(
                success=True,
                message="Опрос создан!",
                data={'poll_id': message.poll.id}
            )

        except Exception as e:
            logging.error(f"Ошибка при создании опроса: {e}")
            return BotResponse(
                success=False,
                message=f"Ошибка при создании опроса: {e}"
            )

    async def close_poll(self, update: Update, application) -> BotResponse:
        chat_id = update.effective_chat.id
        user_id = update.effective_user.id

        active_poll_id, poll_info = self.storage.get_active_poll_by_chat(chat_id)
        if not active_poll_id or not poll_info:
            return BotResponse(
                success=False,
                message="В этом чате нет активных опросов."
            )

        if (poll_info.creator_id != user_id and user_id not in settings.ADMIN_IDS):
            return BotResponse(
                success=False,
                message="Только создатель опроса или администратор может его закрыть."
            )

        try:
            await application.bot.stop_poll(chat_id, poll_info.message_id)
            collect_success = await self.collect_result(active_poll_id, application)

            if not collect_success:
                return BotResponse(
                    success=False,
                    message="Не удалось собрать результаты опроса."
                )

            self.storage.remove_active_poll(active_poll_id)

            next_poll_result = await self.create_poll(update, application)

            return BotResponse(
                success=True,
                message="Опрос закрыт и создан следующий!",
                data={'next_poll_success': next_poll_result.success}
            )

        except Exception as e:
            logging.error(f"Ошибка при закрытии опроса: {e}")
            return BotResponse(
                success=False,
                message=f"Ошибка при закрытии опроса: {e}"
            )

    async def wait_and_next(self, poll_id: str, application):
        await asyncio.sleep(self.duration + 3)

        if poll_id not in self.storage.active_polls:
            return

        poll_info = self.storage.active_polls[poll_id]

        try:
            await self.collect_result(poll_id, application)
            self.storage.remove_active_poll(poll_id)

            await self.create_next_poll(poll_info.chat_id_for_next, application.bot)

        except Exception as e:
            logging.error(f"Ошибка в wait_and_next: {e}")

    async def create_next_poll(self, chat_id: int, bot):
        try:
            current_results = self.storage.get_poll_results(chat_id)
            code = f"КОД:\n```python{current_results}\n```"

            await bot.send_message(
                chat_id=chat_id,
                text=code,
                parse_mode='MarkdownV2'
            )

            llm_options = self.llm_service.generate_code_options(current_results)

            poll_request = CreatePollRequest(
                question="Выберите следующую строку кода:",
                options=llm_options,
                duration=self.duration
            )

            message = await bot.send_poll(
                chat_id=chat_id,
                question=poll_request.question,
                options=poll_request.options,
                is_anonymous=poll_request.is_anonymous,
                allows_multiple_answers=poll_request.allows_multiple_answers,
                open_period=poll_request.duration,
            )

            poll_data = {
                'message_id': message.message_id,
                'chat_id': chat_id,
                'question': poll_request.question,
                'options': poll_request.options,
                'start_time': asyncio.get_event_loop().time(),
                'duration': poll_request.duration,
                'creator_id': None,
                'chat_id_for_next': chat_id,
                'bot': bot
            }

            self.storage.add_active_poll(message.poll.id, poll_data)

            asyncio.create_task(self.wait_and_next(message.poll.id, type('App', (), {'bot': bot})()))

            logging.info(f"Автоматически создан следующий опрос в чате {chat_id}")

        except Exception as e:
            logging.error(f"Ошибка при создании следующего опроса: {e}")

    async def collect_result(self, poll_id: str, application) -> bool:
        if poll_id not in self.storage.active_polls:
            return False

        poll_info = self.storage.active_polls[poll_id]

        try:
            message = await application.bot.forward_message(
                chat_id=poll_info.chat_id,
                from_chat_id=poll_info.chat_id,
                message_id=poll_info.message_id
            )

            await application.bot.delete_message(
                chat_id=poll_info.chat_id,
                message_id=message.message_id
            )

            options = message.poll.options
            max_votes = max(option.voter_count for option in options)
            winners = [option for option in options if option.voter_count == max_votes]

            if winners:
                winner = random.choice(winners)
                success = self.storage.add_poll_result(poll_info.chat_id, winner.text)
                if not success:
                    logging.error("Не удалось сохранить результат опроса")
                    return False

            logging.info(f"Результаты для чата {poll_info.chat_id} обновлены")
            return True

        except Exception as e:
            logging.error(f"Ошибка при сборе результатов: {e}")
            return False

    async def complete_code(self, update: Update, application) -> BotResponse:
        chat_id = update.effective_chat.id

        if update.effective_user.id not in settings.ADMIN_IDS:
            return BotResponse(
                success=False,
                message="Только администраторы могут использовать эту команду."
            )

        try:
            current_code = self.storage.get_poll_results(chat_id)

            if not current_code or current_code.strip() == "":
                return BotResponse(
                    success=False,
                    message="Нет сгенерированного кода для завершения."
                )

            completed_code = self.llm_service.complete_code(current_code)

            success = self.storage.add_poll_result(chat_id, completed_code)
            if not success:
                return BotResponse(
                    success=False,
                    message="Не удалось сохранить завершенный код."
                )

            await update.message.reply_text(
                text=f"Завершенный код:\n```python\n{completed_code}\n```",
                parse_mode='MarkdownV2'
            )

            filename = f"completed_code_{chat_id}.py"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(completed_code)

            with open(filename, 'rb') as f:
                await update.message.reply_document(
                    document=f,
                    filename=filename
                )

            import os
            os.remove(filename)

            return BotResponse(
                success=True,
                message="Код успешно завершен!"
            )

        except Exception as e:
            logging.error(f"Ошибка при завершении кода: {e}")
            return BotResponse(
                success=False,
                message=f"Ошибка при завершении кода: {e}"
            )