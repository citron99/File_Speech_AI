"""Сервис распознавания речи (STT) через faster-whisper (локально)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from utils.constants import STT_TIMESTAMP_INTERVAL, WHISPER_MODEL
from utils.text_cleaner import clean_text
from utils.text_tags import build_timestamped_transcript

logger = logging.getLogger("file_speech_lab.audio")


_whisper_model = None


def _get_whisper_model():
    """Ленивая загрузка модели faster-whisper. Один инстанс на сессию."""
    global _whisper_model
    if _whisper_model is not None:
        return _whisper_model
    try:
        from faster_whisper import WhisperModel  # noqa: WPS433
    except Exception as exc:  # pragma: no cover
        logger.error("faster-whisper не установлен: %s", exc)
        return None
    logger.info("Загрузка модели Whisper '%s' ...", WHISPER_MODEL)
    # compute_type=int8 → работает на CPU без дополнительных библиотек
    _whisper_model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    return _whisper_model


class AudioService:
    """Локальное распознавание аудио в текст (без Google API)."""

    def transcribe(self, audio_path: Path) -> str:
        """Возвращает очищенный транскрипт аудиофайла."""
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Аудио не найдено: {audio_path}")

        model = _get_whisper_model()
        if model is None:
            raise RuntimeError(
                "faster-whisper недоступен. Установите: pip install faster-whisper"
            )

        logger.info("Транскрипция аудио: %s", audio_path.name)
        segments, _info = model.transcribe(str(audio_path), beam_size=5)
        segments_text = " ".join(seg.text for seg in segments)
        return clean_text(segments_text)

    def transcribe_with_language(
        self, audio_path: Path, language: Optional[str] = None
    ) -> str:
        """Транскрипция с явным указанием языка ('ru'/'en')."""
        audio_path = Path(audio_path)
        model = _get_whisper_model()
        if model is None:
            raise RuntimeError("faster-whisper недоступен.")

        segments, _info = model.transcribe(
            str(audio_path), beam_size=5, language=language
        )
        segments_text = " ".join(seg.text for seg in segments)
        return clean_text(segments_text)

    def transcribe_segments(
        self, audio_path: Path, language: Optional[str] = None
    ) -> list:
        """Возвращает «сырые» сегменты faster-whisper с таймкодами.

        Каждый элемент — кортеж (start: float, end: float, text: str).
        Текст НЕ очищается (чтобы сохранить таймкоды/фрагменты как есть).
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Аудио не найдено: {audio_path}")
        model = _get_whisper_model()
        if model is None:
            raise RuntimeError(
                "faster-whisper недоступен. Установите: pip install faster-whisper"
            )
        segments, _info = model.transcribe(
            str(audio_path), beam_size=5, language=language
        )
        # faster-whisper возвращает генератор — материализуем в список
        return [
            (float(getattr(seg, "start", 0.0)),
             float(getattr(seg, "end", 0.0)),
             (getattr(seg, "text", "") or "").strip())
            for seg in segments
        ]

    def transcribe_timestamped(
        self,
        audio_path: Path,
        interval: int = STT_TIMESTAMP_INTERVAL,
        language: Optional[str] = None,
    ) -> str:
        """Транскрипт с таймкодами [HH:MM:SS] каждые `interval` секунд.

        Таймкоды берутся из segment.start (точно, без задержек).
        Текст очищается после (таймкоды сохраняются, т.к. это отдельные строки).
        """
        audio_path = Path(audio_path)
        segments = self.transcribe_segments(audio_path, language=language)

        # Лёгкие объекты для build_timestamped_transcript
        class _Seg:
            __slots__ = ("start", "text")

            def __init__(self, start, text):
                self.start = start
                self.text = text

        wrapped = [_Seg(start, text) for (start, _end, text) in segments]
        text = build_timestamped_transcript(wrapped, interval=interval)
        return clean_text(text)
