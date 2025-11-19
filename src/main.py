import logging
import random
from telegram import Poll, Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    PollHandler,
    filters
)
import asyncio
from datetime import datetime

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.ERROR
)

duration = 10


class PollBot:
    def __init__(self, token):
        self.token = token
        self.active_polls = {}
        self.poll_results = {}

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "Привет! Я бот для создания опросов.\n"
            "Используй команды:\n"
            "/poll - создать новый опрос\n"
            "/close_poll - закрыть текущий опрос и собрать результаты\n"
            "/results - посмотреть результаты\n"
            "/active_polls - показать активные опросы"
        )

    async def create_poll(self, update: Update, context: ContextTypes.DEFAULT_TYPE = None):
        logging.error(self.poll_results)
        try:
            chat_id = update.effective_chat.id
            self.poll_results[chat_id] = self.poll_results.get(chat_id, "")
            for poll_id, poll_info in self.active_polls.items():
                if poll_info['chat_id'] == chat_id:
                    await update.message.reply_text(
                        "В этом чате уже есть активный опрос! "
                        "Используйте /close_poll чтобы закрыть его перед созданием нового."
                    )
                    return

            code = f"КОД:\n```python{self.poll_results[chat_id]}\n```"
            question = "Дополните код"
            options = ["Python", "JavaScript", "Java", "C++", "Go"]

            message = await update.message.reply_text(
                text=code,
                parse_mode='MarkdownV2'
            )
            message = await update.message.reply_poll(
                question=question,
                options=options,
                type=Poll.REGULAR,
                is_anonymous=False,
                allows_multiple_answers=False,
                open_period=duration,
            )

            poll_id = message.poll.id
            self.active_polls[poll_id] = {
                'message_id': message.message_id,
                'chat_id': chat_id,
                'question': question,
                'options': options,
                'start_time': datetime.now(),
                'duration': duration,
                'creator_id': update.effective_user.id
            }

            asyncio.create_task(self.wait_and_next(poll_id, update))

        except Exception as e:
            await update.message.reply_text(f"Ошибка при создании опроса: {e}")

    async def close_poll(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        user_id = update.effective_user.id

        active_poll_in_chat = None
        for poll_id, poll_info in self.active_polls.items():
            if poll_info['chat_id'] == chat_id:
                active_poll_in_chat = poll_id
                break

        if not active_poll_in_chat:
            await update.message.reply_text("В этом чате нет активных опросов.")
            return

        poll_info = self.active_polls[active_poll_in_chat]
        if poll_info['creator_id'] != user_id:
            # проверку на админа
            await update.message.reply_text("Только создатель опроса может его закрыть.")
            return

        try:
            bot = self.application.bot
            await bot.stop_poll(chat_id, poll_info['message_id'])
            await self.collect_result(poll_id)
            del self.active_polls[poll_id]
            await self.create_poll(update)

        except Exception as e:
            await update.message.reply_text(f"Ошибка при закрытии опроса: {e}")

    async def wait_and_next(self, poll_id: str, update: Update):
        await asyncio.sleep(duration + 3)

        if poll_id in self.active_polls:
            await self.collect_result(poll_id)
            del self.active_polls[poll_id]
            await self.create_poll(update)

    async def collect_result(self, poll_id):
        poll_info = self.active_polls[poll_id]
        message = await self.application.bot.forward_message(
            chat_id=poll_info['chat_id'],
            from_chat_id=poll_info['chat_id'],
            message_id=poll_info['message_id']
        )
        await self.application.bot.delete_message(
            chat_id=poll_info['chat_id'],
            message_id=message.message_id
        )
        options = message.poll.options

        max_votes = max(option.voter_count for option in options)
        winners = [option for option in options if option.voter_count == max_votes]
        if winners:
            winner = random.choice(winners)

        self.poll_results[poll_info['chat_id']] += '\n' + f"{winner.text}"

        logging.error(self.poll_results)

    def run(self):
        self.application = ApplicationBuilder().token(self.token).build()

        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("poll", self.create_poll))
        self.application.add_handler(CommandHandler("close_poll", self.close_poll))

        logging.info("Бот запущен!")
        self.application.run_polling()


if __name__ == "__main__":
    TOKEN = "" 
    bot = PollBot(TOKEN)
    bot.run()
