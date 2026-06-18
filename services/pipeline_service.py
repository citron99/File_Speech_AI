"""Сквозной пайплайн: аудио + PDF + изображение -> синтез -> TTS.

Оркестрирует 5 шагов и пишет артефакты в results/:
  transcript.txt, qareport.md, image_summary.txt, full_report.md,
  final_summary.mp3, log.json

Внимание: пайплайн ПЕРЕИСПОЛЬЗУЕТ уже извлечённые тексты (извлечение текста/
OCR/STT выполняется на вкладке «Извлечение»), поэтому здесь повторного
тяжёлого распознавания не происходит — только LLM-шаги и TTS.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from services.logger_service import RunLogger
from services.synthesizer_service import SynthesizerService
from utils.constants import (
    OPENAI_CHAT_MODEL,
    RESULTS_DIR,
    STT_TIMESTAMP_INTERVAL,
    TTS_VOICE,
    WHISPER_MODEL_LABEL,
)
from utils.prompts import (
    DEFAULT_TTS_TONE,
    IMAGE_SUMMARY_PROMPT,
    PDF_QA_PROMPT_TEMPLATE,
    STT_POSTPROCESS_PROMPT,
    STT_TASK_DESCRIPTION,
    TTS_TONE_PROMPTS,
)
from utils.file_utils import write_text

logger = logging.getLogger("file_speech_lab.pipeline")

# Дефолтные вопросы PDF QA, если пользователь не задал свои.
DEFAULT_QUESTIONS: List[str] = [
    "Какие ключевые выводы и числовые показатели приведены в документе?",
    "Какие разделы, таблицы или схемы содержат главные доказательства?",
    "Какие риски или ограничения отмечены в документе?",
]


@dataclass
class PipelineResult:
    """Результат прогона пайплайна."""
    run_id: str
    results_dir: Path
    transcript: str = ""
    pdf_qa: str = ""
    image_summary: str = ""
    full_report: str = ""
    final_conclusion: str = ""
    final_summary_mp3: Optional[Path] = None
    log_path: Optional[Path] = None
    errors: List[str] = field(default_factory=list)

    def artifact(self, name: str) -> Path:
        return Path(self.results_dir) / name


class PipelineService:
    """Запускает полный мультимодальный пайплайн."""

    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or os.getenv("OPENAI_API_KEY", "")

    # ------------------------------------------------------------------ #
    def run(
        self,
        transcript: str = "",
        pdf_text: str = "",
        image_text: str = "",
        questions: Optional[List[str]] = None,
        tts_voice: str = TTS_VOICE,
        tts_tone: str = DEFAULT_TTS_TONE,
        label_speakers: bool = False,
        results_dir: Optional[Path] = None,
    ) -> PipelineResult:
        """Прогоняет 5 шагов и возвращает PipelineResult с артефактами.

        Параметры:
          transcript   : уже извлечённый текст аудио (STT).
          pdf_text     : уже извлечённый текст PDF.
          image_text   : уже извлечённый текст изображения (OCR).
          questions    : вопросы для PDF QA (иначе DEFAULT_QUESTIONS).
          tts_voice    : голос edge-tts для final_summary.mp3.
          tts_tone     : 'neutral' / 'emotional' / 'formal' — влияет на интонацию
                         (через LLM-перефразирование финального вывода).
          label_speakers: размечать спикеров в транскрипте (LLM-шаг).
        """
        run_logger = RunLogger()
        run_id = run_logger.new_run()

        out_dir = Path(results_dir) if results_dir else (RESULTS_DIR / run_id.replace(":", "-"))
        out_dir.mkdir(parents=True, exist_ok=True)

        result = PipelineResult(run_id=run_id, results_dir=out_dir)
        questions = questions or list(DEFAULT_QUESTIONS)

        # ---- Шаг 1: STT (постобработка транскрипта) ----
        result.transcript = self._step_stt(
            run_logger, out_dir, transcript, label_speakers, result.errors
        )

        # ---- Шаг 2: PDF QA ----
        result.pdf_qa = self._step_pdf_qa(
            run_logger, out_dir, pdf_text, questions, result.errors
        )

        # ---- Шаг 3: Image OCR summary ----
        result.image_summary = self._step_image_summary(
            run_logger, out_dir, image_text, result.errors
        )

        # ---- Шаг 4: Синтез ----
        result.full_report = self._step_synthesis(
            run_logger, out_dir, result.transcript, result.pdf_qa,
            result.image_summary, result.errors,
        )

        # ---- Шаг 5: TTS финального вывода ----
        result.final_conclusion = SynthesizerService.extract_final_conclusion(
            result.full_report
        )
        result.final_summary_mp3 = self._step_tts(
            run_logger, out_dir, result.final_conclusion,
            tts_voice, tts_tone, result.errors,
        )

        # ---- Сохраняем log.json ----
        result.log_path = run_logger.save(out_dir / "log.json")
        return result

    # ------------------------------------------------------------------ #
    #   Шаги
    # ------------------------------------------------------------------ #
    def _call_llm(self, system_prompt: str, user_content: str, max_tokens: int) -> str:
        """Базовый вызов OpenAI chat completion."""
        if not self._api_key:
            raise RuntimeError(
                "OPENAI_API_KEY не задан. Укажите его в .env, переменной "
                "окружения или в настройках приложения."
            )
        from openai import OpenAI  # noqa: WPS433

        client = OpenAI(api_key=self._api_key)
        response = client.chat.completions.create(
            model=OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            max_tokens=max_tokens,
            temperature=0.4,
        )
        return response.choices[0].message.content.strip()

    def _step_stt(self, log, out_dir, transcript, label_speakers, errors) -> str:
        text = transcript or ""
        prompt = STT_TASK_DESCRIPTION.format(interval=STT_TIMESTAMP_INTERVAL)
        output_file = out_dir / "transcript.txt"

        if label_speakers and text.strip():
            try:
                text = self._call_llm(STT_POSTPROCESS_PROMPT, text, max_tokens=2000)
            except Exception as exc:
                errors.append(f"stt_speakers: {exc}")
                logger.warning("STT speaker labeling failed: %s", exc)

        write_text(output_file, text)
        log.log_step(
            step="stt",
            input_file="data/audio.*",
            output_file=str(output_file),
            prompt=prompt,
            model=WHISPER_MODEL_LABEL,
        )
        return text

    def _step_pdf_qa(self, log, out_dir, pdf_text, questions, errors) -> str:
        output_file = out_dir / "qareport.md"
        if not (pdf_text or "").strip():
            write_text(output_file, "(PDF: данных нет)")
            log.log_step(
                step="pdf_qa", input_file="data/*.pdf",
                output_file=str(output_file), questions=questions,
                model=OPENAI_CHAT_MODEL,
            )
            return "(PDF: данных нет)"

        prompt = PDF_QA_PROMPT_TEMPLATE.format(
            n=len(questions), document=pdf_text[:8000]
        )
        try:
            qa = self._call_llm(
                "Ты — внимательный аналитик. Отвечай на русском языке по заданной "
                "структуре, со ссылками на разделы/таблицы документа.",
                _build_pdf_qa_user(questions, pdf_text),
                max_tokens=2000,
            )
        except Exception as exc:
            errors.append(f"pdf_qa: {exc}")
            logger.warning("PDF QA failed: %s", exc)
            qa = "(Ошибка генерации QA по PDF.)"

        write_text(output_file, qa)
        log.log_step(
            step="pdf_qa", input_file="data/*.pdf",
            output_file=str(output_file), questions=questions,
            prompt=prompt, model=OPENAI_CHAT_MODEL,
        )
        return qa

    def _step_image_summary(self, log, out_dir, image_text, errors) -> str:
        output_file = out_dir / "image_summary.txt"
        if not (image_text or "").strip():
            write_text(output_file, "(Изображение: данных нет)")
            log.log_step(
                step="image_ocr", input_file="data/*.png",
                output_file=str(output_file), prompt=IMAGE_SUMMARY_PROMPT,
            )
            return "(Изображение: данных нет)"

        try:
            summary = self._call_llm(IMAGE_SUMMARY_PROMPT, image_text[:6000], max_tokens=1000)
        except Exception as exc:
            errors.append(f"image_summary: {exc}")
            logger.warning("Image summary failed: %s", exc)
            summary = image_text  # fallback: вернём «сырой» OCR

        write_text(output_file, summary)
        log.log_step(
            step="image_ocr", input_file="data/*.png",
            output_file=str(output_file), prompt=IMAGE_SUMMARY_PROMPT,
        )
        return summary

    def _step_synthesis(self, log, out_dir, transcript, pdf_qa, image_summary, errors) -> str:
        output_file = out_dir / "full_report.md"
        synth = SynthesizerService(api_key=self._api_key)
        try:
            report = synth.synthesize_full_report(
                transcript=transcript, pdf_qa=pdf_qa, image_summary=image_summary,
            )
        except Exception as exc:
            errors.append(f"synthesis: {exc}")
            logger.warning("Synthesis failed: %s", exc)
            # Fallback-отчёт, чтобы артефакт существовал
            report = _fallback_report(transcript, pdf_qa, image_summary)

        write_text(output_file, report)
        log.log_step(
            step="synthesis",
            input_files=[
                str(out_dir / "transcript.txt"),
                str(out_dir / "qareport.md"),
                str(out_dir / "image_summary.txt"),
            ],
            output_file=str(output_file),
            prompt="Combine audio, PDF QA, and image summary into a single coherent report...",
            model=OPENAI_CHAT_MODEL,
        )
        return report

    def _step_tts(self, log, out_dir, conclusion, voice, tone, errors):
        output_file = out_dir / "final_summary.mp3"
        tone = tone or DEFAULT_TTS_TONE
        tone_prompt = TTS_TONE_PROMPTS.get(tone, TTS_TONE_PROMPTS[DEFAULT_TTS_TONE])

        text_to_speak = conclusion
        # Применяем «тон»: LLM перефразирует финальный вывод под нужную интонацию.
        if (conclusion or "").strip():
            try:
                text_to_speak = self._call_llm(tone_prompt, conclusion, max_tokens=600)
            except Exception as exc:
                errors.append(f"tts_tone: {exc}")
                logger.warning("TTS tone rewrite failed: %s", exc)
                text_to_speak = conclusion

        # Озвучиваем через edge-tts.
        try:
            from services.tts_service import TTSService  # noqa: WPS433

            tts = TTSService(voice=voice)
            tts.synthesize(text_to_speak, output_file)
            result_path = output_file
        except Exception as exc:
            errors.append(f"tts: {exc}")
            logger.warning("TTS failed: %s", exc)
            result_path = None

        log.log_step(
            step="tts",
            input_file=str(out_dir / "full_report.md"),
            output_file=str(output_file),
            prompt=tone_prompt,
            voice=voice,
        )
        return result_path


# ---------------------------------------------------------------------- #
#  Хелперы
# ---------------------------------------------------------------------- #
def _build_pdf_qa_user(questions: List[str], document: str) -> str:
    """Собирает user-сообщение для PDF QA из списка вопросов."""
    q_block = "\n".join(f"{i}. {q}" for i, q in enumerate(questions, 1))
    return (
        f"Текст документа:\n\"\"\"\n{document[:8000]}\n\"\"\"\n\n"
        f"Вопросы ({len(questions)}):\n{q_block}"
    )


def _fallback_report(transcript, pdf_qa, image_summary) -> str:
    """Простой отчёт без LLM, если синтез недоступен (нет ключа/ошибка)."""
    return (
        "# Full Multi-Source Report\n\n"
        "## Источник 1: Аудио (STT)\n"
        f"{transcript or '(аудио: данных нет)'}\n\n"
        "## Источник 2: PDF (QA)\n"
        f"{pdf_qa or '(PDF: данных нет)'}\n\n"
        "## Источник 3: Изображение (инфографика/схема)\n"
        f"{image_summary or '(изображение: данных нет)'}\n\n"
        "## Итоговый вывод\n\n"
        "(Синтез недоступен — проверьте OPENAI_API_KEY.)\n"
    )
