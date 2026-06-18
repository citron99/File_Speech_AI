"""Alias-модуль для распознавания речи (STT, имя из примера ноутбука).

Обёртка над AudioService: класс AudioSTT + функция transcribe_audio().
transcribe_audio() поддерживает таймкоды и (опционально) LLM-разметку спикеров.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

from services.audio_service import AudioService
from utils.constants import STT_TIMESTAMP_INTERVAL
from utils.prompts import STT_POSTPROCESS_PROMPT


class AudioSTT(AudioService):
    """AudioService под именем, используемым в ноутбуке golden path."""

    __doc__ = AudioService.__doc__


def transcribe_audio(
    path,
    language: Optional[str] = None,
    timestamps: bool = True,
    interval: int = STT_TIMESTAMP_INTERVAL,
    label_speakers: bool = False,
    api_key: Optional[str] = None,
) -> str:
    """Транскрибирует аудио в текст.

    timestamps=True   — добавлять таймкоды [HH:MM:SS] каждые `interval` секунд
                        (берутся точно из segment.start).
    label_speakers=True — постобработка LLM для разметки [СПИКЕР 1]/[2]
                        (требует api_key / OPENAI_API_KEY).
    """
    svc = AudioSTT()

    if timestamps:
        text = svc.transcribe_timestamped(Path(path), interval=interval, language=language)
    else:
        text = svc.transcribe_with_language(Path(path), language=language)

    if label_speakers and text.strip():
        api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        if api_key:
            try:
                text = _label_speakers_llm(text, api_key)
            except Exception as exc:  # не падаем — вернём транскрипт без разметки
                _ = exc
    return text


def _label_speakers_llm(text: str, api_key: str) -> str:
    """LLM-разметка спикеров по готовому транскрипту."""
    from openai import OpenAI  # noqa: WPS433

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": STT_POSTPROCESS_PROMPT},
            {"role": "user", "content": text},
        ],
        max_tokens=2000,
        temperature=0.2,
    )
    return response.choices[0].message.content.strip()


__all__ = ["AudioSTT", "transcribe_audio"]
