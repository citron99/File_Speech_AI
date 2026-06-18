"""Сервис генерации резюме текста через OpenAI API."""

from __future__ import annotations

import logging
import os
from typing import Optional

from utils.constants import (
    OPENAI_CHAT_MODEL,
    OPENAI_MAX_TOKENS_DETAILED,
    OPENAI_MAX_TOKENS_SUMMARY,
)

logger = logging.getLogger("file_speech_lab.summary")


SHORT_PROMPT = (
    "Ты — профессиональный редактор. Сделай краткое резюме следующего текста "
    "на русском языке: выдели 3-7 главных тезисов маркированным списком, "
    "пиши ёмко и по делу. Не выдумывай факты, которых нет в тексте."
)

DETAILED_PROMPT = (
    "Ты — профессиональный аналитик. Сделай подробное резюме следующего текста "
    "на русском языке. Структура ответа:\n"
    "1. Краткий обзор (1 абзац).\n"
    "2. Ключевые темы и тезисы (маркированный список).\n"
    "3. Важные детали и цифры.\n"
    "4. Выводы. Не выдумывай факты, которых нет в тексте."
)

# Защита от слишком длинного контекста — обрежем исходный текст
MAX_SOURCE_CHARS = 12000


def _truncate(text: str) -> str:
    if len(text) <= MAX_SOURCE_CHARS:
        return text
    return text[:MAX_SOURCE_CHARS] + "\n\n[...текст обрезан...]"


class SummaryService:
    """Генерирует краткие и подробные резюме через OpenAI."""

    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or os.getenv("OPENAI_API_KEY", "")

    def _call_openai(self, system_prompt: str, text: str, max_tokens: int) -> str:
        """Вызывает chat.completions через новый клиент openai>=1.0."""
        if not self._api_key:
            raise RuntimeError(
                "OPENAI_API_KEY не задан. Укажите его в .env, переменной "
                "окружения или в настройках приложения."
            )

        from openai import OpenAI  # noqa: WPS433

        client = OpenAI(api_key=self._api_key)
        logger.info("Запрос к OpenAI (%s) ...", OPENAI_CHAT_MODEL)
        response = client.chat.completions.create(
            model=OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": _truncate(text)},
            ],
            max_tokens=max_tokens,
            temperature=0.4,
        )
        return response.choices[0].message.content.strip()

    def make_short(self, text: str) -> str:
        """Краткое резюме."""
        if not text or not text.strip():
            raise ValueError("Нет текста для резюме.")
        return self._call_openai(
            SHORT_PROMPT, text, OPENAI_MAX_TOKENS_SUMMARY
        )

    def make_detailed(self, text: str) -> str:
        """Подробное резюме."""
        if not text or not text.strip():
            raise ValueError("Нет текста для резюме.")
        return self._call_openai(
            DETAILED_PROMPT, text, OPENAI_MAX_TOKENS_DETAILED
        )
