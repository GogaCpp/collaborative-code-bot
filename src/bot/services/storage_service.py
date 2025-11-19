import logging
from typing import Dict, Optional, Tuple

from src.models.models import PollDataModel


class StorageService:
    def __init__(self):
        self.active_polls: Dict[str, PollDataModel] = {}
        self.poll_results: Dict[int, str] = {}  # chat_id -> accumulated code

    def add_active_poll(self, poll_id: str, poll_data: Dict) -> bool:
        try:
            validated_data = PollDataModel(**poll_data)
            self.active_polls[poll_id] = validated_data
            return True
        except Exception as e:
            logging.error(f"Ошибка валидации данных опроса: {e}")
            return False

    def remove_active_poll(self, poll_id: str) -> bool:
        if poll_id in self.active_polls:
            del self.active_polls[poll_id]
            return True
        return False

    def get_active_poll_by_chat(self, chat_id: int) -> Tuple[Optional[str], Optional[PollDataModel]]:
        for poll_id, poll_info in self.active_polls.items():
            if poll_info.chat_id == chat_id:
                return poll_id, poll_info
        return None, None

    def add_poll_result(self, chat_id: int, result: str) -> bool:
        try:
            if not result or not result.strip():
                return False

            if chat_id not in self.poll_results:
                self.poll_results[chat_id] = ""

            self.poll_results[chat_id] += '\n' + result.strip()
            return True

        except Exception as e:
            logging.error(f"Ошибка добавления результата: {e}")
            return False

    def get_poll_results(self, chat_id: int) -> str:
        return self.poll_results.get(chat_id, "")

    def clear_poll_results(self, chat_id: int) -> bool:
        if chat_id in self.poll_results:
            del self.poll_results[chat_id]
            return True
        return False

    def get_all_active_polls(self) -> Dict[str, PollDataModel]:
        return self.active_polls.copy()
