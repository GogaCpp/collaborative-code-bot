from langchain_amvera import AmveraLLM
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import logging

from src.config import settings


class OllamaLangChainService:
    def __init__(self, model: str = "llama3.1:8b", base_url: str = "http://localhost:11434", temperature: float = 0.7):
        self.model_name = model
        self.base_url = base_url
        self.temperature = temperature
        self.llm = None
        self._initialize_llm()

    def _initialize_llm(self):
        """Инициализация LLM через langchain-ollama"""
        try:
            self.llm = AmveraLLM(
                amvera_api_token=settings.AMVERA_API_TOKEN,
                model=settings.AMVERA_MODEL,
                temperature=settings.AMVER_TEMPERATURE,
            )
            logging.info(f"Успешно инициализирована модель {self.model_name}")
        except Exception as e:
            logging.error(f"Ошибка инициализации модели: {e}")
            raise

    def generate_code_options(self, code_context: str) -> list[str]:
        try:
            prompt_template = ChatPromptTemplate.from_messages([
                ("system", """Ты опытный программист-помощник. Сгенерируй ровно 4 варианта следующей строки кода на основе предоставленного контекста.

Требования:
- Каждая строка должна быть синтаксически корректной
- Длина каждой строки не более 95 символов
- Строки должны логически продолжать существующий код
- Варианты должны быть разнообразными
- Верни ТОЛЬКО 4 строки кода, разделенные символом '|'
- Не забывай про табуляцию
- Не добавляй пояснения или другие тексты
- Если передана пустая строка, то придумай с чего можно начать код

Пример формата ответа:
print("Hello") | x = 5 | return result | def new_function():"""),
                ("human", "Существующий код:\n{context}\n\nСгенерируй 4 варианта следующей строки:")
            ])

            chain = prompt_template | self.llm | StrOutputParser()

            response = chain.invoke({"context": code_context})
            logging.error(response)
            options = self._parse_options(response)

            logging.info(f"Сгенерировано вариантов: {len(options)}")
            return options

        except Exception as e:
            logging.error(f"Ошибка генерации кода: {e}")
            return self._get_fallback_options()

    def _parse_options(self, response: str) -> list[str]:

        options = [opt for opt in response.split("|")][:4]

        while len(options) < 4:
            options.append("pass")

        final_options = []
        for opt in options:
            if len(opt) > 95:  # на всякий
                trimmed = opt[:92] + "..."
                final_options.append(trimmed)
            else:
                final_options.append(opt)

        return final_options

    def complete_code(self, incomplete_code: str) -> str:
        try:
            prompt_template = ChatPromptTemplate.from_messages([
                ("system", """Ты опытный программист. Доделай предоставленный код до полного, компилируемого (или интерпретируемого) состояния.

Важные требования:
- НЕ добавляй новую логику или функциональность
- Исправь ТОЛЬКО синтаксические ошибки
- Добавь недостающие закрывающие скобки, кавычки, двоеточия
- Если нужно, добавь только необходимые стандартные импорты
- Сохрани исходную логику кода без изменений
- Верни только готовый код, без пояснений"""),
                ("human", "Неполный код:\n{code}\n\nДоделанный код:")
            ])
            chain = prompt_template | self.llm | StrOutputParser()
            completed_code = chain.invoke({"code": incomplete_code})

            return completed_code.strip()

        except Exception as e:
            logging.error(f"Ошибка завершения кода: {e}")
            return incomplete_code + "\n# Ошибка при завершении кода"

    def _get_fallback_options(self) -> list[str]:
        return [
            "print('Hello, World!')",
            "result = calculate()",
            "return True",
            "continue"
        ]
