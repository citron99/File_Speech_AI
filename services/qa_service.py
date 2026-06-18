"""Сервис ответов на вопросы по содержимому документа (OpenAI)."""

from __future__ import annotations

import logging
import os
from typing import Optional

from utils.constants import OPENAI_CHAT_MODEL, OPENAI_MAX_TOKENS_QA

logger = logging.getLogger("file_speech_lab.qa")

MAX_SOURCE_CHARS = 12000


def _truncate(text: str) -> str:
    if len(text) <= MAX_SOURCE_CHARS:
        return text
    return text[:MAX_SOURCE_CHARS] + "\n\n[...текст обрезан...]"


SYSTEM_PROMPT = (
    "Ты — внимательный ассистент. Отвечай на вопрос пользователя строго на основе "
    "приведённого текста документа. Если ответа в тексте нет — честно скажи: "
    "'В документе нет информации по этому вопросу.' Не выдумывай факты. "
    "Отвечай на русском языке, кратко и по сути. Можно использовать цитаты из текста."
)


class QAService:
    """Отвечает на вопросы пользователя по извлечённому тексту."""

    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or os.getenv("OPENAI_API_KEY", "")

    def ask(self, document_text: str, question: str) -> str:
        """Возвращает ответ на вопрос по тексту документа."""
        if not self._api_key:
            raise RuntimeError(
                "OPENAI_API_KEY не задан. Укажите его в .env, переменной "
                "окружения или в настройках приложения."
            )
        if not document_text or not document_text.strip():
            raise ValueError("Нет текста документа для анализа.")
        if not question or not question.strip():
            raise ValueError("Вопрос пустой.")

        from openai import OpenAI  # noqa: WPS433

        client = OpenAI(api_key=self._api_key)
        user_prompt = (
            f"Текст документа:\n\"\"\"\n{_truncate(document_text)}\n\"\"\"\n\n"
            f"Вопрос: {question.strip()}"
        )
        logger.info("QA-запрос к OpenAI ...")
        response = client.chat.completions.create(
            model=OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=OPENAI_MAX_TOKENS_QA,
            temperature=0.2,
        )
        return response.choices[0].message.content.strip()
