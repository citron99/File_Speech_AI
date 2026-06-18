"""Alias-модуль логирования (имя из примера ноутбука).

Модульные функции поверх singleton RunLogger, чтобы в ноутбуке писать просто:

    from services.logger import log_step, start_run, save_log
    start_run()
    ...
    log_step("stt", input_file=..., output_file=..., prompt=..., model=...)
    save_log()
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from services.logger_service import RunLogger

# Singleton на модуль — один прогон пайплайна = один лог.
_logger = RunLogger()


def start_run() -> str:
    """Начинает новый прогон, возвращает run_id."""
    return _logger.new_run()


def log_step(step: str, **fields) -> dict:
    """Добавляет шаг в лог (все поля гибкие). Авто-проставляет timestamp."""
    return _logger.log_step(step, **fields)


def save_log(log_path: Optional[Path] = None) -> Path:
    """Сохраняет log.json. Если run_id пуст — стартует новый прогон."""
    return _logger.save(log_path)


def get_logger() -> RunLogger:
    """Доступ к underlying-объекту (например, для to_dict())."""
    return _logger


__all__ = ["start_run", "log_step", "save_log", "get_logger", "RunLogger"]
