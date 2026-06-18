"""Alias-агрегатор для пайплайна (имя из примера ноутбука).

Сводит в один модуль функции, используемые в ноутбуке golden path:
  - synthesize_full_report(transcript, pdf_qa, image_summary)
  - run_pdf_qa(document, questions)
  - summarize_image(image_text)
  - extract_final_conclusion(full_report)
"""

from __future__ import annotations

import os
from typing import List, Optional

from services.synthesizer_service import SynthesizerService
from utils.constants import OPENAI_CHAT_MODEL
from utils.prompts import IMAGE_SUMMARY_PROMPT


def _key(api_key: Optional[str]) -> str:
    return api_key or os.getenv("OPENAI_API_KEY", "")


def synthesize_full_report(
    transcript: str = "",
    pdf_qa: str = "",
    image_summary: str = "",
    api_key: Optional[str] = None,
) -> str:
    """Объединяет 3 источника в единый markdown-отчёт full_report.md."""
    return SynthesizerService(api_key=_key(api_key)).synthesize_full_report(
        transcript=transcript, pdf_qa=pdf_qa, image_summary=image_summary,
    )


def run_pdf_qa(
    document: str,
    questions: Optional[List[str]] = None,
    api_key: Optional[str] = None,
) -> str:
    """Отвечает на список вопросов по тексту PDF (QA-отчёт qareport.md)."""
    questions = questions or [
        "Какие ключевые выводы и числовые показатели приведены в документе?",
        "Какие разделы, таблицы или схемы содержат главные доказательства?",
        "Какие риски или ограничения отмечены в документе?",
    ]
    return _multi_question_pdf(document, questions, api_key)


def summarize_image(image_text: str, api_key: Optional[str] = None) -> str:
    """Описывает структуру/ключевые элементы инфографики по OCR-тексту."""
    from openai import OpenAI  # noqa: WPS433

    key = _key(api_key)
    if not key:
        raise RuntimeError("OPENAI_API_KEY не задан.")
    if not (image_text or "").strip():
        return "(Изображение: данных нет)"
    client = OpenAI(api_key=key)
    response = client.chat.completions.create(
        model=OPENAI_CHAT_MODEL,
        messages=[
            {"role": "system", "content": IMAGE_SUMMARY_PROMPT},
            {"role": "user", "content": image_text[:6000]},
        ],
        max_tokens=1000,
        temperature=0.4,
    )
    return response.choices[0].message.content.strip()


def extract_final_conclusion(full_report: str) -> str:
    """Достаёт блок «## Итоговый вывод» — вход для final_summary.mp3."""
    return SynthesizerService.extract_final_conclusion(full_report)


# ---------------------------------------------------------------------- #
def _multi_question_pdf(
    document: str, questions: List[str], api_key: Optional[str]
) -> str:
    """Прямой LLM-вызов: ответы на несколько вопросов по PDF."""
    from openai import OpenAI  # noqa: WPS433

    key = _key(api_key)
    if not key:
        raise RuntimeError("OPENAI_API_KEY не задан.")
    q_block = "\n".join(f"{i}. {q}" for i, q in enumerate(questions, 1))
    user_msg = (
        f"Текст документа:\n\"\"\"\n{document[:8000]}\n\"\"\"\n\n"
        f"Вопросы ({len(questions)}):\n{q_block}\n\n"
        "Для каждого вопроса — заголовок '### Вопрос N' и ответ (2-5 абзацев) "
        "со ссылками на разделы/таблицы документа. Отвечай на русском."
    )
    client = OpenAI(api_key=key)
    response = client.chat.completions.create(
        model=OPENAI_CHAT_MODEL,
        messages=[
            {
                "role": "system",
                "content": "Ты — внимательный аналитик. Отвечай на русском языке.",
            },
            {"role": "user", "content": user_msg},
        ],
        max_tokens=2000,
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


__all__ = [
    "synthesize_full_report",
    "run_pdf_qa",
    "summarize_image",
    "extract_final_conclusion",
]
