import logging
import sqlite3
import json
from typing import Dict, Optional, Tuple, List
from datetime import datetime
from contextlib import contextmanager

from src.models.models import PollDataModel, PollResultModel


class StorageService:
    def __init__(self, db_path: str = "poll_bot.db"):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        with self._get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS active_polls (
                    poll_id TEXT PRIMARY KEY,
                    message_id INTEGER NOT NULL,
                    chat_id INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    options TEXT NOT NULL,
                    start_time REAL NOT NULL,
                    duration INTEGER NOT NULL,
                    creator_id INTEGER,
                    chat_id_for_next INTEGER,
                    bot_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.execute('''
                CREATE TABLE IF NOT EXISTS poll_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER NOT NULL,
                    result_text TEXT NOT NULL,
                    poll_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.execute('''
                CREATE TABLE IF NOT EXISTS poll_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    poll_id TEXT NOT NULL,
                    chat_id INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    winner_text TEXT NOT NULL,
                    total_voters INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.execute('CREATE INDEX IF NOT EXISTS idx_active_polls_chat_id ON active_polls(chat_id)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_poll_results_chat_id ON poll_results(chat_id)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_poll_history_chat_id ON poll_history(chat_id)')

    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def add_active_poll(self, poll_id: str, poll_data: Dict) -> bool:
        try:
            validated_data = PollDataModel(**poll_data)

            with self._get_connection() as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO active_polls 
                    (poll_id, message_id, chat_id, question, options, start_time, duration, creator_id, chat_id_for_next, bot_data)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    poll_id,
                    validated_data.message_id,
                    validated_data.chat_id,
                    validated_data.question,
                    json.dumps(validated_data.options),
                    validated_data.start_time.timestamp() if hasattr(validated_data.start_time, 'timestamp') else validated_data.start_time,
                    validated_data.duration,
                    validated_data.creator_id,
                    getattr(validated_data, 'chat_id_for_next', validated_data.chat_id),
                    json.dumps({'bot': 'stored'})
                ))
            return True

        except Exception as e:
            logging.error(f"Ошибка при добавлении активного опроса: {e}")
            return False

    def remove_active_poll(self, poll_id: str) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.execute('DELETE FROM active_polls WHERE poll_id = ?', (poll_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logging.error(f"Ошибка при удалении активного опроса: {e}")
            return False

    def get_active_poll_by_chat(self, chat_id: int) -> Tuple[Optional[str], Optional[PollDataModel]]:
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    'SELECT * FROM active_polls WHERE chat_id = ? ORDER BY created_at DESC LIMIT 1',
                    (chat_id,)
                )
                row = cursor.fetchone()

                if row:
                    options = json.loads(row['options'])

                    start_time = datetime.fromtimestamp(row['start_time'])

                    poll_data = PollDataModel(
                        message_id=row['message_id'],
                        chat_id=row['chat_id'],
                        question=row['question'],
                        options=options,
                        start_time=start_time,
                        duration=row['duration'],
                        creator_id=row['creator_id'],
                        chat_id_for_next=row['chat_id_for_next']
                    )

                    return row['poll_id'], poll_data

                return None, None

        except Exception as e:
            logging.error(f"Ошибка при получении активного опроса: {e}")
            return None, None

    def get_active_poll_by_id(self, poll_id: str) -> Optional[PollDataModel]:
        try:
            with self._get_connection() as conn:
                cursor = conn.execute('SELECT * FROM active_polls WHERE poll_id = ?', (poll_id,))
                row = cursor.fetchone()

                if row:
                    options = json.loads(row['options'])
                    start_time = datetime.fromtimestamp(row['start_time'])

                    return PollDataModel(
                        message_id=row['message_id'],
                        chat_id=row['chat_id'],
                        question=row['question'],
                        options=options,
                        start_time=start_time,
                        duration=row['duration'],
                        creator_id=row['creator_id'],
                        chat_id_for_next=row['chat_id_for_next']
                    )

                return None

        except Exception as e:
            logging.error(f"Ошибка при получении опроса по ID: {e}")
            return None

    def add_poll_result(self, chat_id: int, result: str, poll_id: Optional[str] = None) -> bool:
        try:
            if not result or not result.strip():
                return False

            with self._get_connection() as conn:
                conn.execute(
                    'INSERT INTO poll_results (chat_id, result_text, poll_id) VALUES (?, ?, ?)',
                    (chat_id, result.strip(), poll_id)
                )
            return True

        except Exception as e:
            logging.error(f"Ошибка при добавлении результата опроса: {e}")
            return False

    def get_poll_results(self, chat_id: int) -> str:
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    'SELECT result_text FROM poll_results WHERE chat_id = ? ORDER BY created_at',
                    (chat_id,)
                )
                results = [row['result_text'] for row in cursor.fetchall()]
                return '\n'.join(results) if results else ""

        except Exception as e:
            logging.error(f"Ошибка при получении результатов опроса: {e}")
            return ""

    def clear_poll_results(self, chat_id: int) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.execute('DELETE FROM poll_results WHERE chat_id = ?', (chat_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logging.error(f"Ошибка при очистке результатов опроса: {e}")
            return False

    def get_all_active_polls(self) -> Dict[str, PollDataModel]:
        try:
            with self._get_connection() as conn:
                cursor = conn.execute('SELECT * FROM active_polls')
                polls = {}

                for row in cursor.fetchall():
                    options = json.loads(row['options'])
                    start_time = datetime.fromtimestamp(row['start_time'])

                    poll_data = PollDataModel(
                        message_id=row['message_id'],
                        chat_id=row['chat_id'],
                        question=row['question'],
                        options=options,
                        start_time=start_time,
                        duration=row['duration'],
                        creator_id=row['creator_id'],
                        chat_id_for_next=row['chat_id_for_next']
                    )

                    polls[row['poll_id']] = poll_data

                return polls

        except Exception as e:
            logging.error(f"Ошибка при получении всех активных опросов: {e}")
            return {}

    def add_to_poll_history(self, poll_id: str, chat_id: int, question: str, winner_text: str, total_voters: int = 0):
        try:
            with self._get_connection() as conn:
                conn.execute(
                    'INSERT INTO poll_history (poll_id, chat_id, question, winner_text, total_voters) VALUES (?, ?, ?, ?, ?)',
                    (poll_id, chat_id, question, winner_text, total_voters)
                )
            return True
        except Exception as e:
            logging.error(f"Ошибка при добавлении в историю опросов: {e}")
            return False

    def get_poll_history(self, chat_id: int, limit: int = 10) -> List[Dict]:
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    'SELECT * FROM poll_history WHERE chat_id = ? ORDER BY created_at DESC LIMIT ?',
                    (chat_id, limit)
                )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logging.error(f"Ошибка при получении истории опросов: {e}")
            return []

    def cleanup_old_polls(self, older_than_hours: int = 24):
        try:
            with self._get_connection() as conn:
                conn.execute(
                    'DELETE FROM active_polls WHERE datetime(created_at) < datetime("now", ?)',
                    (f"-{older_than_hours} hours",)
                )
                logging.info("Очистка старых опросов выполнена")
        except Exception as e:
            logging.error(f"Ошибка при очистке старых опросов: {e}")
