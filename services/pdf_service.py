"""Сервис обработки PDF: извлечение текстового слоя + OCR-фолбэк."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional

import pdfplumber

from utils.constants import OCR_LANGUAGES, PDF_OCR_THRESHOLD
from utils.text_cleaner import clean_text

logger = logging.getLogger("file_speech_lab.pdf")


# Кэш EasyOCR-ридера (создаётся один раз за сессию)
_easyocr_reader = None


def _get_easyocr_reader():
    """Ленивая инициализация EasyOCR. Возвращает None при недоступности."""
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


def _pdf_pages_to_images(pdf_path: Path, dpi: int = 300) -> List:
    """Конвертирует страницы PDF в PIL-изображения через pdf2image."""
    from pdf2image import convert_from_path  # noqa: WPS433

    return convert_from_path(str(pdf_path), dpi=dpi)


def _ocr_image(image) -> str:
    """Распознаёт текст на одном PIL-изображении через EasyOCR."""
    reader = _get_easyocr_reader()
    if reader is None:
        return ""
    try:
        result = reader.readtext(image, detail=0, paragraph=True)
    except Exception as exc:  # pragma: no cover
        logger.error("Ошибка OCR страницы: %s", exc)
        return ""
    return "\n".join(result)


class PdfService:
    """Извлекает текст из PDF: сначала текстовый слой, при необходимости — OCR."""

    def extract_text(self, pdf_path: Path) -> str:
        """Возвращает очищенный текст PDF.

        Если текстового слоя мало (< PDF_OCR_THRESHOLD символов),
        автоматически запускается OCR (pdf2image + EasyOCR).
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF не найден: {pdf_path}")

        text = self._extract_text_layer(pdf_path)

        if len(text.strip()) < PDF_OCR_THRESHOLD:
            logger.info(
                "Текстового слоя мало (%d симв.) — запускаю OCR для %s",
                len(text.strip()),
                pdf_path.name,
            )
            ocr_text = self._extract_text_ocr(pdf_path)
            if ocr_text.strip():
                # Если есть хоть какой-то текстовый слой, объединим
                if text.strip():
                    text = text + "\n\n" + ocr_text
                else:
                    text = ocr_text

        return clean_text(text)

    def _extract_text_layer(self, pdf_path: Path) -> str:
        """Читает текстовый слой через pdfplumber."""
        chunks: List[str] = []
        with pdfplumber.open(str(pdf_path)) as pdf:
            for page in pdf.pages:
                try:
                    page_text = page.extract_text() or ""
                except Exception as exc:  # pragma: no cover
                    logger.warning("Ошибка чтения страницы: %s", exc)
                    page_text = ""
                if page_text:
                    chunks.append(page_text)
        return "\n\n".join(chunks)

    def _extract_text_ocr(self, pdf_path: Path) -> str:
        """Распознаёт текст во всех страницах PDF через OCR."""
        try:
            images = _pdf_pages_to_images(pdf_path)
        except Exception as exc:
            logger.error("pdf2image недоступен: %s", exc)
            return ""
        ocr_chunks: List[str] = []
        for idx, image in enumerate(images, start=1):
            logger.info("OCR страницы %d/%d ...", idx, len(images))
            page_text = _ocr_image(image)
            if page_text:
                ocr_chunks.append(page_text)
        return "\n\n".join(ocr_chunks)

    def get_page_count(self, pdf_path: Path) -> Optional[int]:
        """Возвращает количество страниц PDF (или None при ошибке)."""
        try:
            with pdfplumber.open(str(pdf_path)) as pdf:
                return len(pdf.pages)
        except Exception as exc:  # pragma: no cover
            logger.warning("Не удалось посчитать страницы: %s", exc)
            return None

    # --- Публичные обёртки над приватными методами (для пайплайна/ноутбука) ---

    def extract_text_layer(self, pdf_path: Path) -> str:
        """Только текстовый слой (pdfplumber), без OCR. Текст не очищается."""
        return self._extract_text_layer(Path(pdf_path))

    def extract_text_ocr(self, pdf_path: Path) -> str:
        """Только OCR всех страниц (pdf2image + EasyOCR). Текст не очищается."""
        return self._extract_text_ocr(Path(pdf_path))

    def extract_pdf_text(self, pdf_path: Path, mode: str = "auto") -> str:
        """Универсальный экстрактор с режимами.

        mode:
          - "auto"  : сначала текстовый слой, при нехватке — OCR (как extract_text)
          - "text"  : только текстовый слой
          - "ocr"   : только OCR
        Возвращает очищенный текст.
        """
        pdf_path = Path(pdf_path)
        mode = (mode or "auto").lower()
        if mode == "text":
            return clean_text(self._extract_text_layer(pdf_path))
        if mode == "ocr":
            return clean_text(self._extract_text_ocr(pdf_path))
        if mode == "auto":
            return self.extract_text(pdf_path)
        raise ValueError(f"Неизвестный режим: {mode!r} (ожидаются auto/text/ocr)")
