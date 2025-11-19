# from telegram import Update
# from telegram.ext import ContextTypes
# import logging


# class PollHandlers:
#     def __init__(self, poll_service):
#         self.poll_service = poll_service

#     async def receive_poll_answer(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

#         try:
#             poll_answer = update.poll_answer
#             poll_id = poll_answer.poll_id
#             user_id = poll_answer.user.id
#             selected_options = poll_answer.option_ids

#             logging.info(
#                 f"Пользователь {user_id} проголосовал в опросе {poll_id}. "
#                 f"Выбранные варианты: {selected_options}"
#             )

#             # TODO Здесь можно добавить логику обработки голосов в реальном времени
#             # Например, вести статистику или отправлять уведомления
#             # Но пока только TODO

#         except Exception as e:
#             logging.error(f"Ошибка при обработке голоса: {e}")
