"""Помощники для разметки источников и форматирования таймкодов."""

from __future__ import annotations


def tag_source(text: str, source: str) -> str:
    """Оборачивает фрагмент тегом источника для последующего сведения.

    tag_source('Продажи выросли на 12%', 'pdf') ->
        '[SOURCE: PDF]\nПродажи выросли на 12%\n'
    """
    label = (source or "").strip().upper()
    if not label:
        return text or ""
    return f"[SOURCE: {label}]\n{text or ''}\n"


def format_timestamp(seconds: float) -> str:
    """Секунды (float) -> 'HH:MM:SS'.

    >>> format_timestamp(90)
    '00:01:30'
    >>> format_timestamp(3725.7)
    '01:02:05'
    """
    try:
        total = int(round(float(seconds)))
    except (TypeError, ValueError):
        total = 0
    if total < 0:
        total = 0
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def build_timestamped_transcript(segments, interval: int = 30) -> str:
    """Собирает транскрипт с таймкодами [HH:MM:SS] каждые `interval` секунд.

    segments — итерируемый объект с атрибутами .start и .text
    (так faster-whisper отдаёт сегменты).
    Таймкод вставляется в начале строки, как только проходит `interval` секунд.
    """
    interval = max(1, int(interval))
    out_lines = []
    next_mark = 0  # следующий порог для таймкода (в секундах)

    for seg in segments:
        start = getattr(seg, "start", 0.0) or 0.0
        text = (getattr(seg, "text", "") or "").strip()
        if not text:
            continue
        # Вставляем все таймкоды, которые «накопились» к этому сегменту
        while start >= next_mark:
            stamp = format_timestamp(next_mark)
            out_lines.append(f"[{stamp}]")
            next_mark += interval
        out_lines.append(text)

    return "\n".join(out_lines).strip()
