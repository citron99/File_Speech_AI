"""Сервис озвучки текста (Text-to-Speech) через edge-tts."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Optional

from utils.constants import TTS_RATE, TTS_VOICE

logger = logging.getLogger("file_speech_lab.tts")

# Защита: edge-tts плохо переваривает огромный текст — ограничим.
MAX_TTS_CHARS = 5000


def _truncate(text: str) -> str:
    if len(text) <= MAX_TTS_CHARS:
        return text
    return text[:MAX_TTS_CHARS]


class TTSService:
    """Синтезирует речь из текста и сохраняет в mp3."""

    def __init__(self, voice: str = TTS_VOICE, rate: str = TTS_RATE):
        self.voice = voice
        self.rate = rate

    def synthesize(
        self, text: str, output_path: Path
    ) -> Path:
        """Озвучивает текст и сохраняет mp3 по указанному пути."""
        if not text or not text.strip():
            raise ValueError("Нет текста для озвучки.")

        import edge_tts  # noqa: WPS433

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        communicate = edge_tts.Communicate(
            _truncate(text), voice=self.voice, rate=self.rate
        )
        # edge-tts асинхронный — запустим в event-loop
        logger.info("Синтез речи (%s) -> %s", self.voice, output_path.name)
        asyncio.run(communicate.save(str(output_path)))
        return output_path

    def list_voices(self) -> list:
        """Возвращает список доступных голосов edge-tts (для справки)."""
        import edge_tts  # noqa: WPS433

        try:
            voices = asyncio.run(edge_tts.list_voices())
            return [v["ShortName"] for v in voices]
        except Exception as exc:  # pragma: no cover
            logger.warning("Не удалось получить список голосов: %s", exc)
            return []

    def synthesize_to_bytes(self, text: str) -> Optional[bytes]:
        """Возвращает mp3 как байты (удобно для st.audio без файла)."""
        if not text or not text.strip():
            raise ValueError("Нет текста для озвучки.")
        import edge_tts  # noqa: WPS433

        communicate = edge_tts.Communicate(
            _truncate(text), voice=self.voice, rate=self.rate
        )
        buffer = bytearray()
        try:
            async def _gather():
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        buffer.extend(chunk["data"])
            asyncio.run(_gather())
        except Exception as exc:  # pragma: no cover
            logger.error("Ошибка TTS-стрима: %s", exc)
            return None
        return bytes(buffer)
