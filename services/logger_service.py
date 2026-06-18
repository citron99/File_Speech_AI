"""Структурированный лог пайплайна -> results/log.json.

Формат log.json (см. README):
{
  "run_id": "2026-06-15T12:45:00",
  "steps": [
    {"step": "stt",    "input_file": ..., "output_file": ..., "prompt": ..., "model": ..., "timestamp": ...},
    {"step": "pdf_qa", ...},
    {"step": "image_ocr", ...},
    {"step": "synthesis", "input_files": [...], "output_file": ..., "prompt": ..., "timestamp": ...},
    {"step": "tts", "input_file": ..., "output_file": ..., "prompt": ..., "voice": ..., "timestamp": ...}
  ]
}
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, List, Optional

from utils.constants import LOG_PATH

logger = logging.getLogger("file_speech_lab.run_logger")


class RunLogger:
    """Накапливает шаги пайплайна и сохраняет их в log.json."""

    def __init__(self, log_path: Optional[Path] = None):
        self.log_path = Path(log_path) if log_path else LOG_PATH
        self.run_id: str = ""
        self.steps: List[dict] = []

    # ------------------------------------------------------------------ #
    def new_run(self) -> str:
        """Начинает новый прогон: генерирует run_id, очищает шаги."""
        self.run_id = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        self.steps = []
        logger.info("Новый прогон пайплайна: %s", self.run_id)
        return self.run_id

    def log_step(self, step: str, **fields: Any) -> dict:
        """Добавляет шаг в лог. Все поля гибкие (см. схему выше).

        Автоматически проставляет 'timestamp' (если не задано) и 'step'.
        """
        record = {"step": step}
        record.update(fields)
        record.setdefault("timestamp", datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))
        self.steps.append(record)
        logger.info("log_step: %s", step)
        return record

    def save(self, log_path: Optional[Path] = None) -> Path:
        """Сохраняет log.json. Если run_id пуст — генерирует новый."""
        if not self.run_id:
            self.new_run()
        target = Path(log_path) if log_path else self.log_path
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {"run_id": self.run_id, "steps": self.steps}
        with open(target, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        logger.info("log.json сохранён: %s", target)
        return target

    def to_dict(self) -> dict:
        return {"run_id": self.run_id, "steps": list(self.steps)}

    # ------------------------------------------------------------------ #
    def reset(self) -> None:
        """Сброс лога (для повторного использования объекта)."""
        self.run_id = ""
        self.steps = []
