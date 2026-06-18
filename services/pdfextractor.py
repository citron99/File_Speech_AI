"""Alias-модуль для PDF-извлечения (имя из примера ноутбука).

Тонкая обёртка над PdfService — реэкспортирует класс под именем PdfExtractor
и добавляет модульную функцию extract_pdf_text().
"""

from __future__ import annotations

from pathlib import Path

from services.pdf_service import PdfService


class PdfExtractor(PdfService):
    """PdfService под именем, используемым в ноутбуке golden path."""

    __doc__ = PdfService.__doc__


def extract_pdf_text(path, mode: str = "auto") -> str:
    """Извлекает текст из PDF.

    mode:
      - "auto" : текстовый слой, при нехватке (< 100 симв.) — OCR
      - "text" : только текстовый слой
      - "ocr"  : только OCR
    """
    return PdfExtractor().extract_pdf_text(Path(path), mode=mode)


__all__ = ["PdfExtractor", "extract_pdf_text"]
