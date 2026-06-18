"""
File & Speech Lab — главное приложение Streamlit.

Обработка PDF, изображений и аудио:
извлечение текста, OCR, STT, AI-резюме, вопросы по документу,
озвучка, экспорт результатов и история обработок.
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
from pathlib import Path

# Делаем корень проекта доступным для импортов вида `from utils...`
sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st

# ---------- Конфигурация страницы (ДО других команд Streamlit) ----------
st.set_page_config(
    page_title="File & Speech Lab",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

from database import db
from services import (
    AudioService,
    ExportService,
    ImageService,
    PdfService,
    PipelineService,
    QAReportService,
    QAService,
    SummaryService,
    TTSService,
)
from utils.constants import (
    EXPORTS_DIR,
    RESULTS_DIR,
    SUPPORTED_AUDIO_TYPES,
    SUPPORTED_IMAGE_TYPES,
    SUPPORTED_PDF_TYPES,
    TTS_VOICE,
)
from utils.file_utils import (
    detect_file_type,
    format_file_size,
    get_file_extension,
    save_uploaded_file,
)
from utils.text_cleaner import count_words

# ---------- Логирование ----------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("file_speech_lab")

# ---------- Инициализация БД ----------
db.init_db()


# =====================================================================
#                          СТИЛИ / ХЕЛПЕРЫ UI
# =====================================================================

CUSTOM_CSS = """
<style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    h1, h2, h3 {letter-spacing: -0.02em;}
    .stCard {
        background: #ffffff;
        border: 1px solid #e6e6e6;
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .metric-pill {
        display:inline-block; padding:4px 12px; border-radius:999px;
        background:#eef2ff; color:#3730a3; font-weight:600; font-size:.85rem;
        margin-right:6px; margin-bottom:6px;
    }
    .qa-warn  {color:#b45309; font-weight:600;}
    .qa-ok    {color:#047857; font-weight:600;}
    .file-chip {
        display:inline-block; padding:3px 10px; border-radius:8px;
        background:#f1f5f9; color:#0f172a; font-size:.8rem; margin:2px;
    }
    div[data-baseweb="tab"] {font-weight:600;}
</style>
"""


def render_css():
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def metric_pills(items: dict):
    """Рисует набор 'пилюль' с метриками."""
    html = "".join(
        f'<span class="metric-pill">{k}: {v}</span>' for k, v in items.items()
    )
    st.markdown(html, unsafe_allow_html=True)


def file_chip(label: str, color: str = "#f1f5f9"):
    st.markdown(
        f'<span class="file-chip" style="background:{color};">{label}</span>',
        unsafe_allow_html=True,
    )


# =====================================================================
#                          SESSION STATE
# =====================================================================

def init_state():
    """Инициализация session_state."""
    defaults = {
        "processed": {},          # {file_name: {text, type, summary, qa_report, size}}
        "active_file": None,      # имя активного файла
        "tts_audio": None,        # bytes последней озвучки
        "export_dir": None,       # путь последнего экспорта
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def get_active_result():
    """Возвращает результат обработки активного файла или None."""
    active = st.session_state.active_file
    if not active:
        return None
    return st.session_state.processed.get(active)

def select_active_file():
    processed = st.session_state.processed
    """Виджет выбора активного файла (если их несколько)."""
    if not processed:
        st.caption("Нет обработанных файлов")
        return None

    names = list(processed.keys())

    if st.session_state.active_file not in names:
        st.session_state.active_file = names[0]

    choice = st.selectbox(
        "📂 Активный файл",
        names,
        index=names.index(st.session_state.active_file),
        key="sidebar_active_file",
    )

    st.session_state.active_file = choice
    return choice

# =====================================================================
#                          ВКЛАДКИ
# =====================================================================

def tab_upload():
    """📂 Загрузка файлов (drag-and-drop, несколько файлов)."""
    st.header("📂 Загрузка файлов")

    accepted = SUPPORTED_PDF_TYPES + SUPPORTED_IMAGE_TYPES + SUPPORTED_AUDIO_TYPES
    st.caption(
        "Поддерживаются: **PDF**, изображения "
        f"({', '.join(SUPPORTED_IMAGE_TYPES)}), аудио ({', '.join(SUPPORTED_AUDIO_TYPES)}). "
        "Можно загрузить несколько файлов сразу."
    )

    uploaded = st.file_uploader(
        "Перетащите файлы сюда или нажмите «Обзор»",
        type=accepted,
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded:
        st.subheader("Выбранные файлы")
        for f in uploaded:
            ftype = detect_file_type(f.name) or "—"
            color = {
                "pdf": "#fee2e2",
                "image": "#dcfce7",
                "audio": "#e0e7ff",
            }.get(ftype, "#f1f5f9")
            cols = st.columns([6, 2, 2])
            with cols[0]:
                file_chip(f"📄 {f.name}", color=color)
            with cols[1]:
                st.caption(ftype.upper())
            with cols[2]:
                st.caption(format_file_size(f.size))

        if st.button("✅ Загрузить и подготовить", type="primary", use_container_width=True):
            tmp_dir = Path(tempfile.mkdtemp(prefix="fsl_"))
            st.session_state["_tmp_dir"] = str(tmp_dir)
            st.session_state["_pending_files"] = []
            for f in uploaded:
                path = save_uploaded_file(f, tmp_dir)
                st.session_state["_pending_files"].append(
                    {"name": f.name, "path": str(path), "size": f.size}
                )
            st.success(f"Загружено файлов: {len(uploaded)}. Перейдите на вкладку «Извлечение».")
    else:
        st.info("Файлы ещё не выбраны.")


def _process_one(item: dict) -> dict:
    """Обрабатывает один файл и возвращает словарь результата."""
    name = item["name"]
    path = Path(item["path"])
    ftype = detect_file_type(name)

    result = {
        "name": name,
        "type": ftype,
        "size": item.get("size"),
        "path": str(path),
        "text": "",
        "summary": "",
        "qa_report": "",
        "error": None,
    }

    try:
        if ftype == "pdf":
            text = PdfService().extract_text(path)
        elif ftype == "image":
            text = ImageService().extract_text(path)
        elif ftype == "audio":
            text = AudioService().transcribe(path)
        else:
            raise ValueError(f"Неподдерживаемый тип файла: {name}")

        qa_text = QAReportService().analyze_to_text(text)
        result["text"] = text
        result["qa_report"] = qa_text
    except Exception as exc:
        logger.exception("Ошибка обработки %s", name)
        result["error"] = str(exc)
    return result


def tab_extract():
    """📝 Извлечение текста / OCR / STT."""
    st.header("📝 Извлечение текста")

    pending = st.session_state.get("_pending_files", [])
    if not pending:
        st.info("Сначала загрузите файлы на вкладке «📂 Загрузка».")
        return

    st.subheader("Файлы в очереди")
    for item in pending:
        file_chip(item["name"])

    if st.button("🚀 Запустить извлечение", type="primary", use_container_width=True):
        progress = st.progress(0.0, text="Обработка...")
        total = len(pending)
        for i, item in enumerate(pending, start=1):
            res = _process_one(item)
            st.session_state.processed[res["name"]] = res
            progress.progress(i / total, text=f"Готово {i}/{total}: {res['name']}")
        # Активный файл — первый из обработанных
        if st.session_state.processed:
            st.session_state.active_file = next(iter(st.session_state.processed))
        progress.empty()
        st.success("Готово! Перейдите к резюме, вопросам или экспорту.")

    # Просмотр результата
    if st.session_state.processed:
        st.divider()
        res = get_active_result()
        if res:
            _render_result_block(res)


def _render_result_block(res: dict):
    """Отображает блок результата для одного файла."""
    name = res["name"]
    ftype = res.get("type") or "—"
    text = res.get("text", "")
    err = res.get("error")

    st.subheader(f"📄 {name}")
    metric_pills({
        "Тип": ftype.upper(),
        "Символов": len(text),
        "Слов": count_words(text),
    })

    if err:
        st.error(f"Ошибка обработки: {err}")
        return

    if ftype == "image" and Path(res.get("path", "")).exists():
        st.image(res["path"], caption=name, use_container_width=True)

    st.text_area(
        "Распознанный текст",
        value=text,
        height=320,
        key=f"text_{name}",
    )

    if text:
        st.download_button(
            "⬇ Скачать .txt",
            data=text.encode("utf-8"),
            file_name=f"{Path(name).stem}_text.txt",
            mime="text/plain",
        )


def tab_summary():
    """🤖 AI Summary."""
    st.header("🤖 AI-резюме")

    api_key = st.session_state.get("openai_api_key", "")
    res = get_active_result()
    if not res:
        st.info("Сначала обработайте файл во вкладке «📝 Извлечение».")
        return

    text = res.get("text", "")
    st.caption(f"Активный файл: **{res['name']}**  •  символов: {len(text)}")

    if not text:
        st.warning("Нет текста для резюме.")
        return

    col1, col2 = st.columns(2)
    with col1:
        if st.button("📝 Сделать краткое резюме", use_container_width=True):
            _do_summary(res, api_key, detailed=False)
    with col2:
        if st.button("📚 Сделать подробное резюме", use_container_width=True):
            _do_summary(res, api_key, detailed=True)

    if res.get("summary"):
        st.subheader("Резюме")
        st.markdown(res["summary"])
        st.download_button(
            "⬇ Скачать резюме (.txt)",
            data=res["summary"].encode("utf-8"),
            file_name=f"{Path(res['name']).stem}_summary.txt",
            mime="text/plain",
        )


def _do_summary(res: dict, api_key: str, detailed: bool):
    try:
        with st.spinner("Генерация резюме..." if not detailed else "Генерация подробного резюме..."):
            svc = SummaryService(api_key=api_key)
            summary = svc.make_detailed(res["text"]) if detailed else svc.make_short(res["text"])
        res["summary"] = summary
        st.success("Готово!")
        st.rerun()
    except Exception as exc:
        st.error(f"Не удалось создать резюме: {exc}")


def tab_questions():
    """❓ Вопросы по документу."""
    st.header("❓ Вопросы по документу")

    api_key = st.session_state.get("_openai_key", "")
    res = get_active_result()
    if not res:
        st.info("Сначала обработайте файл во вкладке «📝 Извлечение».")
        return

    text = res.get("text", "")
    if not text:
        st.warning("Нет текста документа.")
        return

    st.caption(f"Активный файл: **{res['name']}**")

    question = st.text_input(
        "Введите вопрос",
        placeholder="Например: Какие ключевые выводы описаны в документе?",
    )

    if st.button("🔎 Задать вопрос", type="primary") and question:
        try:
            with st.spinner("Поиск ответа..."):
                answer = QAService(api_key=api_key).ask(text, question)
            st.subheader("Ответ")
            st.markdown(answer)
        except Exception as exc:
            st.error(f"Не удалось получить ответ: {exc}")


def tab_tts():
    """🔊 Озвучка текста (edge-tts)."""
    st.header("🔊 Озвучка текста")

    res = get_active_result()
    if not res:
        st.info("Сначала обработайте файл во вкладке «📝 Извлечение».")
        return

    text = res.get("text", "")
    if not text:
        st.warning("Нет текста для озвучки.")
        return

    st.caption(f"Активный файл: **{res['name']}**  •  символов: {len(text)}")

    col1, col2 = st.columns(2)
    with col1:
        voice = st.selectbox(
            "Голос",
            options=[
                "ru-RU-SvetlanaNeural",
                "ru-RU-DmitryNeural",
                "ru-RU-DariyaNeural",
                "ru-RU-YuriyNeural",
                "en-US-AriaNeural",
                "en-US-GuyNeural",
            ],
            index=0,
        )
    with col2:
        rate = st.select_slider(
            "Скорость",
            options=["-30%", "-15%", "+0%", "+15%", "+30%"],
            value="+0%",
        )

    snippet = st.text_area(
        "Текст для озвучки (можно отредактировать)",
        value=text[:5000],
        height=200,
    )

    if st.button("🔊 Озвучить текст", type="primary", use_container_width=True):
        try:
            with st.spinner("Синтез речи..."):
                tts = TTSService(voice=voice, rate=rate)
                audio_bytes = tts.synthesize_to_bytes(snippet)
            if audio_bytes:
                st.session_state.tts_audio = audio_bytes
                st.success("Готово!")
            else:
                st.error("Не удалось синтезировать речь.")
        except Exception as exc:
            st.error(f"Ошибка TTS: {exc}")

    if st.session_state.tts_audio:
        st.subheader("▶ Воспроизведение")
        st.audio(st.session_state.tts_audio, format="audio/mp3")
        st.download_button(
            "⬇ Скачать .mp3",
            data=st.session_state.tts_audio,
            file_name=f"{Path(res['name']).stem}_tts.mp3",
            mime="audio/mpeg",
        )


def tab_qa_report():
    """📊 QA-отчёт."""
    st.header("📊 QA-отчёт")

    res = get_active_result()
    if not res:
        st.info("Сначала обработайте файл во вкладке «📝 Извлечение».")
        return

    text = res.get("text", "")
    if not text and not res.get("qa_report"):
        st.warning("Нет данных для отчёта.")
        return

    # Перестроим отчёт из свежих данных
    report = QAReportService().analyze(text)

    # Метрики
    metric_pills({
        "Символов": report.stats.get("Символов", 0),
        "Слов": report.stats.get("Слов", 0),
        "Доля спецсимволов": report.stats.get("Доля спецсимволов", "0%"),
        "Доля OCR-шума": report.stats.get("Доля OCR-шума", "0%"),
    })

    st.subheader("Проверки")
    for f in report.findings:
        if f.level == "OK":
            st.markdown(f"✅ **[{f.code}]** {f.message}")
        else:
            st.markdown(f"⚠ **[{f.code}]** <span class='qa-warn'>{f.message}</span>",
                        unsafe_allow_html=True)

    st.divider()
    st.subheader("Полный отчёт")
    st.code(report.to_text(), language="text")

    # Сохраним отчёт обратно в результат, чтобы он попал в экспорт
    res["qa_report"] = report.to_text()


def tab_export():
    """💾 Экспорт результатов."""
    st.header("💾 Экспорт")

    res = get_active_result()
    if not res:
        st.info("Сначала обработайте файл во вкладке «📝 Извлечение».")
        return

    text = res.get("text", "")
    summary = res.get("summary", "")
    qa_report = res.get("qa_report") or QAReportService().analyze_to_text(text)
    res["qa_report"] = qa_report

    metric_pills({
        "Файл": res["name"],
        "Символов": len(text),
        "Есть резюме": "да" if summary else "нет",
    })

    fmt = st.radio(
        "Формат экспорта",
        options=["Папка (TXT + JSON + QA)", "PDF-отчёт", "JSON (один файл)"],
        horizontal=True,
    )

    if st.button("📥 Экспортировать", type="primary", use_container_width=True):
        try:
            exporter = ExportService()
            if fmt.startswith("Папка"):
                out_dir = exporter.export(
                    file_name=res["name"],
                    file_type=res.get("type", ""),
                    extracted_text=text,
                    summary=summary,
                    qa_report=qa_report,
                )
                # Дополнительно PDF-отчёт внутри папки
                exporter.export_bundle_as_pdf(
                    out_dir, text, summary, qa_report, res["name"]
                )
                st.session_state.export_dir = str(out_dir)
                st.success(f"Экспортировано в: `{out_dir}`")
            elif fmt.startswith("PDF"):
                with tempfile.TemporaryDirectory() as td:
                    pdf_path = Path(td) / "report.pdf"
                    exporter.export_bundle_as_pdf(
                        pdf_path.parent, text, summary, qa_report, res["name"]
                    )
                    # перечитаем байты
                    data = pdf_path.read_bytes()
                st.success("PDF-отчёт сформирован.")
                st.download_button(
                    "⬇ Скачать report.pdf",
                    data=data,
                    file_name=f"{Path(res['name']).stem}_report.pdf",
                    mime="application/pdf",
                )
            else:  # JSON
                import json
                bundle = {
                    "file_name": res["name"],
                    "file_type": res.get("type", ""),
                    "extracted_text": text,
                    "summary": summary,
                    "qa_report": qa_report,
                }
                data = json.dumps(bundle, ensure_ascii=False, indent=2).encode("utf-8")
                st.success("JSON сформирован.")
                st.download_button(
                    "⬇ Скачать result.json",
                    data=data,
                    file_name=f"{Path(res['name']).stem}_result.json",
                    mime="application/json",
                )

            # Сохраним в историю
            try:
                db.add_record(
                    file_name=res["name"],
                    file_type=res.get("type", ""),
                    text=text,
                    summary=summary,
                    qa_report=qa_report,
                    file_size=res.get("size"),
                )
                st.toast("Запись сохранена в историю.")
            except Exception as exc:
                logger.warning("Не удалось сохранить историю: %s", exc)

        except Exception as exc:
            st.error(f"Ошибка экспорта: {exc}")


def tab_history():
    """📜 История обработок."""
    st.header("📜 История обработок")

    records = db.get_all_records()
    if not records:
        st.info("История пуста. После экспорта записи появятся здесь.")
        return

    if st.button("🗑 Очистить всю историю"):
        db.clear_history()
        st.success("История очищена.")
        st.rerun()

    st.caption(f"Всего записей: {len(records)}")

    for rec in records:
        with st.expander(f"#{rec['id']} • {rec['created_at']} • {rec['file_name']}"):
            cols = st.columns([3, 1, 1, 1])
            with cols[0]:
                st.markdown(f"**Файл:** {rec['file_name']}")
            with cols[1]:
                st.caption(f"Тип: {rec['file_type']}")
            with cols[2]:
                st.caption(f"Символов: {len(rec['text'] or '')}")
            with cols[3]:
                if st.button("🗑 Удалить", key=f"del_{rec['id']}"):
                    db.delete_record(rec["id"])
                    st.rerun()

            if rec["summary"]:
                st.markdown("**Резюме:**")
                st.markdown(rec["summary"])
            if rec["qa_report"]:
                with st.expander("QA-отчёт"):
                    st.code(rec["qa_report"], language="text")
            with st.expander("Извлечённый текст"):
                st.text(rec["text"] or "—")


def _pick_processed_file(label: str, ftype: str):
    """Селектор уже обработанного файла нужного типа из session_state.processed.

    Возвращает словарь результата или None.
    """
    processed = st.session_state.processed
    candidates = [r for r in processed.values() if r.get("type") == ftype]
    if not candidates:
        st.caption(f"Нет обработанного {label.lower()}. Сначала обработайте файл во вкладке «📝 Извлечение».")
        return None
    names = [r["name"] for r in candidates]
    choice = st.selectbox(label, names, key=f"_pick_{ftype}")
    return next((r for r in candidates if r["name"] == choice), None)


def tab_synthesis():
    """🧬 Синтез — сквозной пайплайн аудио+PDF+изображение -> отчёт -> TTS."""
    st.header("🧬 Синтез (мультимодальный пайплайн)")
    st.caption(
        "Объединяет **аудио (STT)**, **PDF (QA)** и **изображение (OCR)** "
        "в единый отчёт `full_report.md`, финальный вывод озвучивается в `final_summary.mp3`. "
        "Тексты берутся из уже обработанных файлов — повторного OCR/STT не происходит."
    )

    api_key = st.session_state.get("_openai_key", "")

    # Выбор источников
    st.subheader("Источники")
    col_a, col_p, col_i = st.columns(3)
    with col_a:
        audio_res = _pick_processed_file("Аудио (STT)", "audio")
    with col_p:
        pdf_res = _pick_processed_file("PDF", "pdf")
    with col_i:
        image_res = _pick_processed_file("Изображение", "image")

    transcript = audio_res["text"] if audio_res else ""
    pdf_text = pdf_res["text"] if pdf_res else ""
    image_text = image_res["text"] if image_res else ""

    if not any([transcript, pdf_text, image_text]):
        st.info("Нужно хотя бы один обработанный файл. Загрузите и обработайте файлы на вкладках «📂 Загрузка» и «📝 Извлечение».")
        return

    # Параметры пайплайна
    st.subheader("Параметры")
    col_q1, col_q2 = st.columns([2, 1])
    with col_q1:
        questions_raw = st.text_area(
            "Вопросы для PDF QA (по одному в строке)",
            value="Какие ключевые выводы и числовые показатели приведены в документе?\n"
                  "Какие разделы, таблицы или схемы содержат главные доказательства?\n"
                  "Какие риски или ограничения отмечены в документе?",
            height=110,
        )
    with col_q2:
        tts_voice = st.selectbox(
            "Голос (TTS)",
            options=[
                "ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural",
                "ru-RU-DariyaNeural", "ru-RU-YuriyNeural",
            ],
            index=0,
        )
        tts_tone = st.selectbox(
            "Тон интонации",
            options=["neutral", "emotional", "formal"],
            index=0,
            help="Влияет на интонацию озвучки через LLM-перефразирование вывода.",
        )
        label_speakers = st.checkbox("Размечать спикеров в аудио", value=False)

    questions = [q.strip() for q in (questions_raw or "").splitlines() if q.strip()]

    if st.button("🚀 Запустить синтез", type="primary", use_container_width=True):
        try:
            with st.spinner("Прогон пайплайна (STT → PDF QA → изображение → синтез → TTS) ..."):
                result = PipelineService(api_key=api_key).run(
                    transcript=transcript,
                    pdf_text=pdf_text,
                    image_text=image_text,
                    questions=questions or None,
                    tts_voice=tts_voice,
                    tts_tone=tts_tone,
                    label_speakers=label_speakers,
                )
            st.session_state["_last_pipeline"] = result
            if result.errors:
                st.warning("Пайплайн завершён с предупреждениями: " + "; ".join(result.errors))
            else:
                st.success("Готово!")
        except Exception as exc:
            st.error(f"Ошибка пайплайна: {exc}")

    # Просмотр результата
    result = st.session_state.get("_last_pipeline")
    if result:
        st.divider()
        metric_pills({
            "run_id": result.run_id,
            "Артефактов": len(list(result.results_dir.glob("*"))),
            "Ошибок": len(result.errors),
        })

        st.subheader("📄 full_report.md")
        st.markdown(result.full_report or "—")

        # Финальный вывод (вход для TTS)
        with st.expander("Финальный вывод (вход для TTS)"):
            st.text(result.final_conclusion or "—")

        # Аудио финальной озвучки
        if result.final_summary_mp3 and Path(result.final_summary_mp3).exists():
            st.subheader("▶ final_summary.mp3")
            st.audio(str(result.final_summary_mp3), format="audio/mp3")

        # Список всех артефактов с загрузкой
        st.subheader("📁 Артефакты в results/")
        for artifact in sorted(result.results_dir.glob("*")):
            cols = st.columns([5, 2])
            with cols[0]:
                st.code(str(artifact.relative_to(RESULTS_DIR.parent)), language="text")
            with cols[1]:
                data = artifact.read_bytes()
                st.download_button(
                    "⬇ Скачать",
                    data=data,
                    file_name=artifact.name,
                    key=f"dl_{artifact.name}",
                )


def _api_key_input() -> str:
    """Виджет ввода OpenAI API-ключа (sidebar). Возвращает ключ."""
    env_key = os.getenv("OPENAI_API_KEY", "")
    default = env_key or st.session_state.get("_openai_key", "")
    key = st.text_input(
        "OpenAI API Key",
        value=default,
        type="password",
        key="openai_api_key",
        placeholder="sk-...",
        help="Ключ берётся из переменной окружения OPENAI_API_KEY "
             "или вводится здесь. Не сохраняется на сервере.",
    )
    if key:
        st.session_state["_openai_key"] = key
    return key


# =====================================================================
#                          MAIN
# =====================================================================

def main():
    render_css()
    init_state()

    # Шапка
    st.markdown(
        "<h1 style='display:flex;align-items:center;gap:10px;'>"
        "🧪 File & Speech Lab"
        "</h1>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Обработка PDF • Изображений • Аудио — извлечение текста, OCR, STT, "
        "AI-резюме, вопросы по документу, озвучка и экспорт."
    )

    # Sidebar
    with st.sidebar:
        st.markdown("### ⚙ Настройки")
        _api_key_input()
        st.divider()
        st.markdown("### 📂 Активный файл")

    if st.session_state.processed:
        select_active_file()
    else:
        st.caption("Файлы ещё не обработаны")
        st.divider()
        st.markdown("**Каталог экспорта**")
        st.code(str(EXPORTS_DIR), language="text")
        st.caption("При каждом экспорте создаётся папка `YYYYMMDD_HHMMSS/`.")
        st.divider()
        st.markdown(
            "**Стек:** pdfplumber • EasyOCR • faster-whisper • "
            "OpenAI • edge-tts • SQLite"
        )

    # Вкладки
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9 = st.tabs([
        "📂 Загрузка",
        "📝 Извлечение",
        "🤖 Резюме",
        "❓ Вопросы",
        "🔊 Озвучка",
        "📊 QA",
        "💾 Экспорт",
        "📜 История",
        "🧬 Синтез",
    ])

    with tab1:
        tab_upload()
    with tab2:
        tab_extract()
    with tab3:
        tab_summary()
    with tab4:
        tab_questions()
    with tab5:
        tab_tts()
    with tab6:
        tab_qa_report()
    with tab7:
        tab_export()
    with tab8:
        tab_history()
    with tab9:
        tab_synthesis()


if __name__ == "__main__":
    main()
