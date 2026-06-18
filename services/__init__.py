"""Пакет сервисов File & Speech Lab.

Используется «ленивый» импорт (PEP 562): тяжёлые зависимости
(pdfplumber, easyocr, faster-whisper, openai, edge-tts, reportlab)
подгружаются только тогда, когда соответствующий сервис действительно нужен.
Это делает пакет устойчивым — сбой одной опциональной библиотеки
не ломает остальные сервисы.
"""

from __future__ import annotations

import importlib
from typing import Any

# Карта: публичное имя → (модуль, атрибут)
_LAZY = {
    "PdfService": ("services.pdf_service", "PdfService"),
    "ImageService": ("services.image_service", "ImageService"),
    "AudioService": ("services.audio_service", "AudioService"),
    "SummaryService": ("services.summary_service", "SummaryService"),
    "QAService": ("services.qa_service", "QAService"),
    "TTSService": ("services.tts_service", "TTSService"),
    "ExportService": ("services.export_service", "ExportService"),
    "QAReportService": ("services.qa_report_service", "QAReportService"),
    # Новые сервисы пайплайна (тоже лениво)
    "SynthesizerService": ("services.synthesizer_service", "SynthesizerService"),
    "RunLogger": ("services.logger_service", "RunLogger"),
    "PipelineService": ("services.pipeline_service", "PipelineService"),
}

__all__ = list(_LAZY.keys())


def __getattr__(name: str) -> Any:
    """Лениво импортирует сервис при первом обращении."""
    if name in _LAZY:
        module_name, attr = _LAZY[name]
        module = importlib.import_module(module_name)
        value = getattr(module, attr)
        globals()[name] = value  # кэшируем
        return value
    raise AttributeError(f"модуль 'services' не имеет атрибута {name!r}")


def __dir__() -> list:
    return sorted(list(globals().keys()) + __all__)
