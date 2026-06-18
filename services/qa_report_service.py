"""Сервис формирования QA-отчёта о качестве распознанного текста."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

from utils.constants import (
    QA_MIN_TEXT_LENGTH,
    QA_OCR_ERROR_RATIO,
    QA_SPECIAL_CHAR_RATIO,
    QA_SUSPICIOUS_LENGTH,
)
from utils.text_cleaner import count_words


# Символы, которые часто появляются при плохом OCR
_OCR_NOISE_CHARS = re.compile(r"[░▒▓☐☑▪•|\\/<>\[\]{}~^]")


@dataclass
class QAFinding:
    """Одно наблюдение в QA-отчёте."""
    level: str          # OK / WARNING
    code: str           # машинный код
    message: str        # человекочитаемое сообщение


@dataclass
class QAReport:
    """Результат QA-анализа."""
    findings: List[QAFinding] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def is_clean(self) -> bool:
        return all(f.level == "OK" for f in self.findings)

    def to_text(self) -> str:
        """Формирует текстовый отчёт вида 'QA REPORT ...'."""
        lines = ["QA REPORT", "=" * 40, ""]

        # Статистика
        lines.append("Статистика:")
        for key, value in self.stats.items():
            lines.append(f"  • {key}: {value}")
        lines.append("")

        # Находки
        lines.append("Проверки:")
        if not self.findings:
            lines.append("  (нет данных)")
        for f in self.findings:
            mark = "✅" if f.level == "OK" else "⚠"
            lines.append(f"  {mark} [{f.code}] {f.message}")
        lines.append("")
        lines.append("=" * 40)
        return "\n".join(lines)


class QAReportService:
    """Анализирует текст и формирует QA-отчёт."""

    def analyze(self, text: str) -> QAReport:
        report = QAReport()
        text = text or ""
        length = len(text)
        words = count_words(text)
        chars_no_space = len(re.sub(r"\s", "", text))

        # Статистика
        special_ratio = self._special_char_ratio(text)
        ocr_noise_ratio = self._ocr_noise_ratio(text)
        report.stats = {
            "Символов": length,
            "Символов без пробелов": chars_no_space,
            "Слов": words,
            "Доля спецсимволов": f"{special_ratio * 100:.1f}%",
            "Доля OCR-шума": f"{ocr_noise_ratio * 100:.1f}%",
        }

        # Проверка 1: слишком короткий текст
        if length < QA_MIN_TEXT_LENGTH:
            report.findings.append(QAFinding(
                level="WARNING",
                code="TOO_SHORT",
                message="Слишком короткий текст — возможно, распознан не весь документ.",
            ))
        else:
            report.findings.append(QAFinding(
                level="OK", code="LENGTH_OK",
                message="Длина текста в норме.",
            ))

        # Проверка 2: подозрительно большое количество символов
        if length > QA_SUSPICIOUS_LENGTH:
            report.findings.append(QAFinding(
                level="WARNING",
                code="TOO_LONG",
                message="Подозрительно большое количество символов — проверьте исходный файл.",
            ))

        # Проверка 3: много спецсимволов
        if special_ratio > QA_SPECIAL_CHAR_RATIO:
            report.findings.append(QAFinding(
                level="WARNING",
                code="SPECIAL_CHARS",
                message="Много спецсимволов — возможно, повреждён текстовый слой.",
            ))

        # Проверка 4: OCR-ошибки / шум
        if ocr_noise_ratio > QA_OCR_ERROR_RATIO:
            report.findings.append(QAFinding(
                level="WARNING",
                code="OCR_ERRORS",
                message="Возможны ошибки OCR — проверьте качество исходного файла.",
            ))

        # Общий вердикт
        if report.is_clean:
            if length == 0:
                report.findings.append(QAFinding(
                    level="WARNING", code="EMPTY",
                    message="Проверьте качество исходного файла — текст пустой.",
                ))
            else:
                report.findings.append(QAFinding(
                    level="OK", code="OVERALL",
                    message="Серьёзных проблем не обнаружено.",
                ))
        else:
            report.findings.append(QAFinding(
                level="WARNING", code="OVERALL",
                message="Проверьте качество исходного файла.",
            ))

        return report

    def analyze_to_text(self, text: str) -> str:
        """Удобный метод: сразу возвращает текстовый отчёт."""
        return self.analyze(text).to_text()

    @staticmethod
    def _special_char_ratio(text: str) -> float:
        if not text:
            return 0.0
        # Всё, что не буква/цифра/пробел/базовая пунктуация — "спецсимвол"
        special = re.findall(r"[^\w\s.,!?;:()\"'\-—–%/]", text, flags=re.UNICODE)
        return len(special) / len(text)

    @staticmethod
    def _ocr_noise_ratio(text: str) -> float:
        if not text:
            return 0.0
        noise = _OCR_NOISE_CHARS.findall(text)
        return len(noise) / len(text)
