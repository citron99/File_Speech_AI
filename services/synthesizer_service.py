"""Синтез-сервис: объединяет аудио/PDF/изображение в full_report.md.

Также умеет извлекать финальный вывод (блок «## Итоговый вывод»),
который затем передаётся в TTS для final_summary.mp3.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Optional

from utils.constants import OPENAI_CHAT_MODEL, OPENAI_MAX_TOKENS_SYNTHESIS
from utils.prompts import SYNTHESIS_PROMPT_TEMPLATE
from utils.text_tags import tag_source

logger = logging.getLogger("file_speech_lab.synthesizer")

# Каждый источник ужимаем, чтобы влезть в контекст модели.
MAX_SOURCE_CHARS = 8000


def _truncate(text: str, limit: int = MAX_SOURCE_CHARS) -> str:
    text = text or ""
    if len(text) <= limit:
        return text
    return text[:limit] + "\n\n[...текст обрезан...]"


def _empty_or_na(label: str) -> str:
    return f"({label}: данных нет)"


class SynthesizerService:
    """Генерирует мультимодальный отчёт из трёх источников."""

    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or os.getenv("OPENAI_API_KEY", "")

    # ------------------------------------------------------------------ #
    # Синтез полного отчёта
    # ------------------------------------------------------------------ #
    def synthesize_full_report(
        self,
        transcript: str = "",
        pdf_qa: str = "",
        image_summary: str = "",
    ) -> str:
        """Объединяет три источника в единый markdown-отчёт.

        Любой источник может быть пустым — в отчёте будет пометка «данных нет».
        Источники внутренне тегируются через tag_source, чтобы модель видела
        их происхождение и могла явно связывать данные.
        """
        if not self._api_key:
            raise RuntimeError(
                "OPENAI_API_KEY не задан. Укажите его в .env, переменной "
                "окружения или в настройках приложения."
            )

        transcript_block = tag_source(
            _truncate(transcript) or _empty_or_na("аудио"), "AUDIO"
        )
        pdf_block = tag_source(
            _truncate(pdf_qa) or _empty_or_na("PDF QA"), "PDF"
        )
        image_block = tag_source(
            _truncate(image_summary) or _empty_or_na("изображение"), "IMAGE"
        )

        prompt = SYNTHESIS_PROMPT_TEMPLATE.format(
            transcript=transcript_block,
            pdf_qa=pdf_block,
            image_summary=image_block,
        )

        from openai import OpenAI  # noqa: WPS433

        client = OpenAI(api_key=self._api_key)
        logger.info("Синтез full_report.md через %s ...", OPENAI_CHAT_MODEL)
        response = client.chat.completions.create(
            model=OPENAI_CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ты — синтаст-аналитик. Всегда отвечай на русском языке, "
                        "в формате markdown, строго по заданной структуре."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=OPENAI_MAX_TOKENS_SYNTHESIS,
            temperature=0.4,
        )
        report = response.choices[0].message.content.strip()

        # Подстраховка: если модель забыла итоговый блок — добавим плейсхолдер
        if not _has_conclusion(report):
            report = report.rstrip() + "\n\n## Итоговый вывод\n\n(Не сформирован.)"
        return report

    # ------------------------------------------------------------------ #
    # Извлечение финального вывода (вход для TTS)
    # ------------------------------------------------------------------ #
    @staticmethod
    def extract_final_conclusion(full_report: str) -> str:
        """Достаёт содержимое блока «## Итоговый вывод».

        Ищет заголовок в разных вариантах (## Итоговый вывод / ## Итог / etc.).
        Возвращает чистый текст без markdown-разметки блока.
        Если блок не найден — возвращает весь отчёт (лучше, чем пустота).
        """
        if not full_report:
            return ""
        text = full_report.strip()

        # Учитываем варианты написания и регистр
        pattern = re.compile(
            r"(?im)^[#*\s]*\b(итог(овый|овое)?\s*(вывод|заключение|резюме|summary)|"
            r"final\s*(conclusion|summary))\b\s*[:#.\-]*\s*$"
        )

        match = pattern.search(text)
        if not match:
            # Блока нет — вернём весь текст (очищенный от заголовков)
            return SynthesizerService._strip_markdown_headings(text)

        start = match.end()
        # Идём до следующего заголовка '## ' или конца
        rest = text[start:]
        next_heading = re.search(r"(?m)^#{1,6}\s+\S", rest)
        conclusion = rest[: next_heading.start()] if next_heading else rest
        return SynthesizerService._strip_markdown_headings(conclusion).strip()

    # ------------------------------------------------------------------ #
    @staticmethod
    def _strip_markdown_headings(text: str) -> str:
        """Убирает строки-заголовки markdown ('# ...', '## ...', '- - -')."""
        lines = []
        for line in (text or "").split("\n"):
            if re.match(r"^\s{0,3}#{1,6}\s+\S", line):
                continue
            lines.append(line)
        return "\n".join(lines).strip()


def _has_conclusion(report: str) -> bool:
    return bool(re.search(r"(?im)итог(овый|овое)?\s*(вывод|заключение)", report or ""))
