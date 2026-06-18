"""Утилиты для работы с файлами."""

import os
import shutil
import time
from pathlib import Path
from typing import Optional

from utils.constants import (
    SUPPORTED_AUDIO_TYPES,
    SUPPORTED_IMAGE_TYPES,
    SUPPORTED_PDF_TYPES,
)


def get_file_extension(filename: str) -> str:
    """Возвращает расширение файла без точки в нижнем регистре."""
    return Path(filename).suffix.lower().lstrip(".")


def detect_file_type(filename: str) -> Optional[str]:
    """Определяет тип файла по имени.

    Возвращает одну из категорий: 'pdf', 'image', 'audio' или None.
    """
    ext = get_file_extension(filename)
    if ext in SUPPORTED_PDF_TYPES:
        return "pdf"
    if ext in SUPPORTED_IMAGE_TYPES:
        return "image"
    if ext in SUPPORTED_AUDIO_TYPES:
        return "audio"
    return None


def save_uploaded_file(uploaded_file, dest_dir: Path) -> Path:
    """Сохраняет загруженный Streamlit файл на диск и возвращает путь."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(uploaded_file.name).name
    dest_path = dest_dir / safe_name
    with open(dest_path, "wb") as f:
        shutil.copyfileobj(uploaded_file, f)
    return dest_path


def make_export_dir(base_exports: Path) -> Path:
    """Создает уникальную папку экспорта exports/YYYYMMDD_HHMMSS/."""
    stamp = time.strftime("%Y%m%d_%H%M%S")
    export_dir = base_exports / stamp
    # Если папка уже есть (маловероятно), добавим суффикс
    counter = 1
    while export_dir.exists():
        export_dir = base_exports / f"{stamp}_{counter}"
        counter += 1
    export_dir.mkdir(parents=True, exist_ok=True)
    return export_dir


def write_text(path: Path, text: str, encoding: str = "utf-8") -> None:
    """Записывает текст в файл."""
    with open(path, "w", encoding=encoding) as f:
        f.write(text or "")


def read_text(path: Path, encoding: str = "utf-8") -> str:
    """Читает текст из файла."""
    if not path.exists():
        return ""
    with open(path, "r", encoding=encoding) as f:
        return f.read()


def format_file_size(num_bytes: int) -> str:
    """Человекочитаемый размер файла."""
    if num_bytes is None:
        return "—"
    size = float(num_bytes)
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"
