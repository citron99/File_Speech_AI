"""Очистка и нормализация извлечённого текста."""

import re
import unicodedata


def clean_text(text: str) -> str:
    """Основная функция очистки текста.

    Удаляет:
      - лишние пробелы
      - повторяющиеся переносы строк
      - пустые строки
      - табуляцию в начале строк

    Нормализует юникод.
    """
    if not text:
        return ""

    # Нормализуем юникод (NFKC) — соединяет совместимые символы
    text = unicodedata.normalize("NFKC", text)

    # Windows/mac переносы строк → \n
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Заменяем табы и вертикальные пробелы на пробел
    text = re.sub(r"[\t\v\f]", " ", text)

    # Десятичные пробелы (неразрывные) → обычный пробел
    text = text.replace("\xa0", " ")

    # Несколько пробелов подряд → один
    text = re.sub(r"[ ]{2,}", " ", text)

    # Пробелы в начале/конце строк
    text = re.sub(r"^[ ]+|[ ]+$", "", text, flags=re.MULTILINE)

    # 3+ переноса строки → 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Убираем строки, состоящие только из пробелов/точек/дефисов
    text = "\n".join(
        line for line in text.split("\n")
        if line.strip() and not re.fullmatch(r"[\s.\-_=*~]+", line.strip())
    )

    return text.strip()


def normalize_whitespace(text: str) -> str:
    """Сжимает все пробельные последовательности в один пробел (для inline)."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def count_words(text: str) -> int:
    """Количество слов в тексте."""
    if not text:
        return 0
    return len(text.split())
