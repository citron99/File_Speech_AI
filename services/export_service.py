"""Сервис экспорта результатов обработки в TXT / PDF / JSON."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from utils.constants import EXPORTS_DIR
from utils.file_utils import make_export_dir, write_text

logger = logging.getLogger("file_speech_lab.export")


class ExportService:
    """Сохраняет результаты обработки в папку exports/YYYYMMDD_HHMMSS/.

    Внутри папки всегда создаются:
      - extracted.txt   (извлечённый текст)
      - summary.txt     (резюме, если есть)
      - qa_report.txt   (QA-отчёт)
      - metadata.json   (метаданные)
    """

    def export(
        self,
        file_name: str,
        file_type: str,
        extracted_text: str,
        summary: str = "",
        qa_report: str = "",
        extra: Optional[dict] = None,
    ) -> Path:
        """Создаёт папку экспорта и сохраняет все файлы. Возвращает путь папки."""
        export_dir = make_export_dir(EXPORTS_DIR)
        logger.info("Экспорт в папку: %s", export_dir)

        # Извлечённый текст
        write_text(export_dir / "extracted.txt", extracted_text or "")

        # Резюме
        write_text(export_dir / "summary.txt", summary or "")

        # QA-отчёт
        write_text(export_dir / "qa_report.txt", qa_report or "")

        # Метаданные
        metadata = {
            "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source_file": file_name,
            "file_type": file_type,
            "extracted_chars": len(extracted_text or ""),
            "summary_chars": len(summary or ""),
            "has_qa_report": bool(qa_report and qa_report.strip()),
        }
        if extra:
            metadata.update(extra)
        with open(export_dir / "metadata.json", "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        # Также — единый JSON со всем содержимым (удобно для импорта)
        bundle = {
            "metadata": metadata,
            "extracted_text": extracted_text or "",
            "summary": summary or "",
            "qa_report": qa_report or "",
        }
        with open(export_dir / "result.json", "w", encoding="utf-8") as f:
            json.dump(bundle, f, ensure_ascii=False, indent=2)

        return export_dir

    def export_text_as_pdf(self, text: str, output_path: Path) -> Path:
        """Сохраняет текст в простой PDF (отчёт) через reportlab."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        from reportlab.lib.pagesizes import A4  # noqa: WPS433
        from reportlab.lib.styles import getSampleStyleSheet  # noqa: WPS433
        from reportlab.platypus import (  # noqa: WPS433
            SimpleDocTemplate,
            Paragraph,
            Spacer,
        )
        from reportlab.lib.units import cm  # noqa: WPS433

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )
        styles = getSampleStyleSheet()
        story = []
        for line in (text or "").split("\n"):
            safe = (line.replace("&", "&amp;")
                        .replace("<", "&lt;")
                        .replace(">", "&gt;")) or "&nbsp;"
            story.append(Paragraph(safe, styles["Normal"]))
            story.append(Spacer(1, 4))
        doc.build(story)
        return output_path

    def export_bundle_as_pdf(
        self,
        export_dir: Path,
        extracted_text: str,
        summary: str,
        qa_report: str,
        file_name: str,
    ) -> Path:
        """Собирает красивый PDF-отчёт по всем результатам."""
        output_path = Path(export_dir) / "report.pdf"
        combined = (
            f"FILE & SPEECH LAB — ОТЧЁТ\n"
            f"Источник: {file_name}\n"
            f"{'—' * 40}\n\n"
            f"## QA REPORT\n{qa_report or '—'}\n\n"
            f"{'—' * 40}\n\n"
            f"## РЕЗЮМЕ\n{summary or '—'}\n\n"
            f"{'—' * 40}\n\n"
            f"## ИЗВЛЕЧЁННЫЙ ТЕКСТ\n{extracted_text or '—'}\n"
        )
        return self.export_text_as_pdf(combined, output_path)
