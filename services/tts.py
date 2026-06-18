"""Alias-модуль для озвучки (имя из примера ноутбука).

Обёртка над TTSService + LLM-перефразирование тона перед синтезом.

«TTS-промт» реализован как LLM-переписывание текста под нужную интонацию:
edge-tts сам по себе промты не принимает, поэтому «тон» (neutral/emotional/formal)
сначала применяется к тексту, а затем edge-tts озвучивает результат.
Это позволяет реально влиять на интонацию (см. ноутбук: сравнение тонов).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from services.tts_service import TTSService
from utils.constants import OPENAI_CHAT_MODEL, TTS_VOICE
from utils.prompts import DEFAULT_TTS_TONE, TTS_TONE_PROMPTS


def apply_tts_tone(text: str, tone: str = DEFAULT_TTS_TONE,
                   api_key: Optional[str] = None) -> str:
    """Перефразирует текст под нужный тон интонации через LLM.

    Если ключа нет или тон неизвестен — возвращает исходный текст как есть.
    """
    if not (text or "").strip():
        return text
    tone = tone or DEFAULT_TTS_TONE
    if tone not in TTS_TONE_PROMPTS:
        return text

    key = api_key or os.getenv("OPENAI_API_KEY", "")
    if not key:
        return text  # без ключа — озвучиваем как есть

    from openai import OpenAI  # noqa: WPS433

    client = OpenAI(api_key=key)
    response = client.chat.completions.create(
        model=OPENAI_CHAT_MODEL,
        messages=[
            {"role": "system", "content": TTS_TONE_PROMPTS[tone]},
            {"role": "user", "content": text},
        ],
        max_tokens=600,
        temperature=0.5,
    )
    return response.choices[0].message.content.strip()


def synthesize_tts(
    text: str,
    out_path,
    voice: str = TTS_VOICE,
    tone: Optional[str] = None,
    api_key: Optional[str] = None,
):
    """Озвучивает текст и сохраняет mp3 по пути out_path.

    Если задан tone — текст сначала перефразируется под интонацию (apply_tts_tone).
    Возвращает Path готового mp3.
    """
    text = (text or "").strip()
    if not text:
        raise ValueError("Нет текста для озвучки.")

    if tone:
        text = apply_tts_tone(text, tone, api_key=api_key)

    out_path = Path(out_path)
    return TTSService(voice=voice).synthesize(text, out_path)


__all__ = ["synthesize_tts", "apply_tts_tone"]
