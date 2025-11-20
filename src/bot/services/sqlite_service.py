import logging
import sqlite3

from src.models.models import PollDataModel


class SQLiteStorageService:
    def __init__(self, db_path: str = "storage.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Инициализация базы данных и создание таблиц"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS active_polls (
                    poll_id TEXT PRIMARY KEY,
                    chat_id INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    options TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS poll_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER NOT NULL,
                    result TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.commit()

    def add_active_poll(self, poll_id: str, poll_data: dict) -> bool:
        try:
            validated_data = PollDataModel(**poll_data)

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO active_polls 
                    (poll_id, chat_id, question, options) 
                    VALUES (?, ?, ?, ?)
                ''', (
                    poll_id, 
                    validated_data.chat_id, 
                    validated_data.question,
                    ','.join(validated_data.options) if validated_data.options else ''
                ))
                conn.commit()
            return True
        except Exception as e:
            logging.error(f"Ошибка валидации данных опроса: {e}")
            return False

    def remove_active_poll(self, poll_id: str) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM active_polls WHERE poll_id = ?', (poll_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logging.error(f"Ошибка удаления опроса: {e}")
            return False

    def get_active_poll_by_chat(self, chat_id: int) -> tuple[str | None, PollDataModel | None]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT poll_id, chat_id, question, options FROM active_polls WHERE chat_id = ?', 
                    (chat_id,)
                )
                row = cursor.fetchone()

                if row:
                    poll_id, chat_id, question, options_str = row
                    options = options_str.split(',') if options_str else []

                    poll_data = PollDataModel(
                        chat_id=chat_id,
                        question=question,
                        options=options
                    )
                    return poll_id, poll_data

                return None, None
        except Exception as e:
            logging.error(f"Ошибка получения опроса по chat_id: {e}")
            return None, None

    def add_poll_result(self, chat_id: int, result: str) -> bool:
        try:
            if not result or not result.strip():
                return False

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO poll_results (chat_id, result) VALUES (?, ?)',
                    (chat_id, result.strip())
                )
                conn.commit()
            return True

        except Exception as e:
            logging.error(f"Ошибка добавления результата: {e}")
            return False

    def get_poll_results(self, chat_id: int) -> str:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT result FROM poll_results WHERE chat_id = ? ORDER BY created_at',
                    (chat_id,)
                )
                results = [row[0] for row in cursor.fetchall()]
                return '\n'.join(results) if results else ""
        except Exception as e:
            logging.error(f"Ошибка получения результатов: {e}")
            return ""

    def clear_poll_results(self, chat_id: int) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM poll_results WHERE chat_id = ?', (chat_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logging.error(f"Ошибка очистки результатов: {e}")
            return False

    def get_all_active_polls(self) -> dict[str, PollDataModel]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT poll_id, chat_id, question, options FROM active_polls')
                rows = cursor.fetchall()

                active_polls = {}
                for row in rows:
                    poll_id, chat_id, question, options_str = row
                    options = options_str.split(',') if options_str else []

                    poll_data = PollDataModel(
                        chat_id=chat_id,
                        question=question,
                        options=options
                    )
                    active_polls[poll_id] = poll_data

                return active_polls
        except Exception as e:
            logging.error(f"Ошибка получения всех активных опросов: {e}")
            return {}
