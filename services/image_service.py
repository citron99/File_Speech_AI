"""Сервис OCR изображений через EasyOCR (ru + en)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List

from utils.constants import OCR_LANGUAGES
from utils.text_cleaner import clean_text

logger = logging.getLogger("file_speech_lab.image")


_easyocr_reader = None


def _get_easyocr_reader():
    """Ленивая инициализация EasyOCR. Один ридер на сессию."""
    global _easyocr_reader
    if _easyocr_reader is not None:
        return _easyocr_reader
    try:
        import easyocr  # noqa: WPS433
    except Exception as exc:  # pragma: no cover
        logger.error("EasyOCR не установлен: %s", exc)
        return None
    _easyocr_reader = easyocr.Reader(OCR_LANGUAGES, gpu=False)
    return _easyocr_reader


class ImageService:
    """Распознаёт текст на изображениях."""

    def extract_text(self, image_path: Path) -> str:
        """Возвращает очищенный текст, распознанный на изображении."""
        image_path = Path(image_path)
        if not image_path.exists():
            raise FileNotFoundError(f"Изображение не найдено: {image_path}")

        reader = _get_easyocr_reader()
        if reader is None:
            raise RuntimeError(
                "EasyOCR недоступен. Установите: pip install easyocr"
            )

        logger.info("OCR изображения: %s", image_path.name)
        result: List = reader.readtext(str(image_path), detail=0, paragraph=True)
        raw_text = "\n".join(result)
        return clean_text(raw_text)

    def extract_text_from_pil(self, pil_image) -> str:
        """Распознаёт текст напрямую из PIL-изображения."""
        reader = _get_easyocr_reader()
        if reader is None:
            raise RuntimeError(
                "EasyOCR недоступен. Установите: pip install easyocr"
            )
        result: List = reader.readtext(pil_image, detail=0, paragraph=True)
        return clean_text("\n".join(result))
