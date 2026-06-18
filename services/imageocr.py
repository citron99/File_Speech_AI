"""Alias-модуль для OCR изображений (имя из примера ноутбука).

Тонкая обёртка над ImageService: класс ImageOCR + функция ocr_image().
"""

from __future__ import annotations

from pathlib import Path

from services.image_service import ImageService


class ImageOCR(ImageService):
    """ImageService под именем, используемым в ноутбуке golden path."""

    __doc__ = ImageService.__doc__


def ocr_image(path, lang=None) -> str:
    """Распознаёт текст на изображении (EasyOCR, ru+en по умолчанию).

    lang сейчас не используется напрямую (языки заданы в константах),
    но принят для совместимости с примером ноутбука.
    """
    _ = lang  # сохраняем сигнатуру для совместимости с примером
    return ImageOCR().extract_text(Path(path))


__all__ = ["ImageOCR", "ocr_image"]
