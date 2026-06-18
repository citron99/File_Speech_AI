# 🧪 File & Speech Lab

**Production-ready** приложение на Python + Streamlit для обработки **PDF**, **изображений** и **аудио**:
извлечение текста, OCR, распознавание речи (STT), AI-резюме, вопросы по документу, озвучка (TTS), экспорт результатов и история обработок.

---

## ✨ Возможности

| Модуль | Технология | Что делает |
|--------|------------|------------|
| 📄 PDF | `pdfplumber` + `pdf2image` + `EasyOCR` | Извлекает текстовый слой; если текста мало (<100 симв.) — автоматически запускает OCR |
| 🖼 Изображения | `EasyOCR` (ru + en) | Распознаёт текст на PNG/JPG/BMP/WEBP/TIFF |
| 🎙 Аудио | `faster-whisper` (модель **base**, локально) | Перевод WAV/MP3/M4A в текст **без Google API** |
| 🧹 Очистка | встроенный модуль | Удаляет лишние пробелы, пустые строки, нормализует текст |
| 🤖 Резюме | OpenAI API | Краткое и подробное резюме документа |
| ❓ Вопросы | OpenAI API | Ответы на вопросы строго по содержимому документа |
| 🔊 Озвучка | `edge-tts` | Синтез речи (MP3) и воспроизведение прямо в интерфейсе |
| 📊 QA-отчёт | встроенный модуль | Проверка качества: короткий текст, спецсимволы, OCR-ошибки |
| 💾 Экспорт | `reportlab` + JSON | TXT / PDF / JSON в папку `exports/YYYYMMDD_HHMMSS/` |
| 📜 История | SQLite | Сохраняет дату, имя файла, тип, текст, резюме |
| 🧬 Синтез | OpenAI + edge-tts | Сквозной пайплайн: аудио+PDF+изображение → `full_report.md` → `final_summary.mp3`, `log.json` |

---

## 📁 Структура проекта

```
file_speech_lab/
├── app.py                      # Главное приложение Streamlit (9 вкладок)
├── requirements.txt
├── README.md
├── services/
│   ├── pdf_service.py          # PDF: текстовый слой + OCR-фолбэк
│   ├── image_service.py        # OCR изображений (EasyOCR)
│   ├── audio_service.py        # STT (faster-whisper) + таймкоды
│   ├── summary_service.py      # AI-резюме (OpenAI)
│   ├── qa_service.py           # Вопросы по документу (OpenAI)
│   ├── tts_service.py          # Озвучка (edge-tts)
│   ├── export_service.py       # Экспорт TXT/PDF/JSON
│   ├── qa_report_service.py    # QA-отчёт качества
│   ├── synthesizer_service.py  # Синтез 3 источников -> full_report.md
│   ├── pipeline_service.py     # Сквозной пайплайн (STT+PDF+IMG -> TTS)
│   ├── logger_service.py       # log.json (RunLogger)
│   ├── pdfextractor.py         # alias: extract_pdf_text()
│   ├── imageocr.py             # alias: ocr_image()
│   ├── audiostt.py             # alias: transcribe_audio()
│   ├── summarizer.py           # alias: synthesize_full_report()/run_pdf_qa()/...
│   ├── tts.py                  # alias: synthesize_tts() + apply_tts_tone()
│   └── logger.py               # alias: log_step()/start_run()/save_log()
├── database/
│   ├── db.py                   # Работа с SQLite
│   └── history.db              # БД (создаётся автоматически)
├── utils/
│   ├── constants.py            # Константы и пути
│   ├── text_cleaner.py         # Очистка/нормализация текста
│   ├── file_utils.py           # Утилиты для файлов
│   ├── prompts.py              # Промты STT/QA/синтеза/TTS-тонов
│   └── text_tags.py            # tag_source(), таймкоды
├── notebooks/
│   └── file_speech_lab_golden_path.ipynb   # учебный сквозной сценарий
├── data/                       # исходные файлы для ноутбука
├── results/                    # артефакты пайплайна (full_report.md, log.json, mp3...)
└── exports/                    # папки экспорта YYYYMMDD_HHMMSS/ (создаётся автоматически)
```

---

## 🚀 Установка

### 1. Клонируйте / распакуйте проект

```bash
cd file_speech_lab
```

### 2. Создайте виртуальное окружение (рекомендуется)

**Windows:**
```cmd
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Установите зависимости

```bash
pip install -r requirements.txt
```

> ⚠️ **Важно про PyTorch (для EasyOCR):**
> EasyOCR требует `torch`. Если при установке возникают проблемы или вы хотите
> экономить место, установите CPU-версию вручную **до** установки easyocr:
>
> ```bash
> pip install torch --index-url https://download.pytorch.org/whl/cpu
> pip install easyocr
> ```

### 4. Poppler — НЕ обязателен, но рекомендуется для OCR PDF

Модуль `pdf2image` (для OCR скан-копий PDF) использует системную утилиту **poppler**.

- **Windows:** скачайте `poppler-windows` (Release) с GitHub, распакуйте и добавьте
  папку `Library\bin` в `PATH`. Например:
  https://github.com/oschwartz10612/poppler-windows/releases
- **Linux:** `sudo apt-get install poppler-utils`
- **macOS:** `brew install poppler`

> Если у вас **только PDF с текстовым слоем** (не сканы) — poppler не нужен.
> OCR изображений работает без poppler.

### 5. ❗ Устанавливать Tesseract НЕ нужно

В проекте используется **EasyOCR** (нейросетевой OCR), а не Tesseract.
Никакая отдельная установка OCR-движка не требуется — всё ставится через `pip`.

---

## 🔑 Настройка OpenAI API

AI-резюме и вопросы по документу используют OpenAI API. Нужен API-ключ.

**Способ 1 — переменная окружения (рекомендуется):**

Создайте в корне проекта файл `.env` или задайте переменную перед запуском:

**Windows (cmd):**
```cmd
set OPENAI_API_KEY=sk-ваш_ключ_здесь
```

**Windows (PowerShell):**
```powershell
$env:OPENAI_API_KEY="sk-ваш_ключ_здесь"
```

**Linux / macOS:**
```bash
export OPENAI_API_KEY="sk-ваш_ключ_здесь"
```

**Способ 2 — прямо в интерфейсе:**

При запуске приложения в левом сайдбаре есть поле **«OpenAI API Key»**.
Введите ключ туда (он не сохраняется на сервере, живёт только в текущей сессии).

> Получить ключ: https://platform.openai.com/api-keys

---

## ▶️ Запуск

Из папки проекта:

```bash
streamlit run app.py
```

Откроется браузер с приложением по адресу `http://localhost:8501`.

---

## 🧭 Как пользоваться (примеры)

### Пример 1. Распознать скан PDF
1. Вкладка **📂 Загрузка** → перетащите PDF (можно несколько файлов).
2. **📝 Извлечение** → нажмите **«🚀 Запустить извлечение»**.
   Если текстового слоя мало — автоматически запустится OCR.
3. **📊 QA** → проверьте качество распознавания.
4. **🤖 Резюме** → «Сделать краткое резюме» или «Сделать подробное резюме».
5. **💾 Экспорт** → выберите формат, нажмите «Экспортировать».
   Результаты сохранятся в `exports/YYYYMMDD_HHMMSS/`.

### Пример 2. Распознать аудиозапись (лекция, интервью)
1. **📂 Загрузка** → перетащите `.mp3`/`.wav`/`.m4a`.
2. **📝 Извлечение** → запустите обработку (модель `base` загрузится один раз).
3. **🔊 Озвучка** → при желании озвучьте распознанный текст другим голосом.
4. **💾 Экспорт** → сохраните транскрипт + резюме.

### Пример 3. Задать вопрос по документу
1. Обработайте документ на вкладке **Извлечение**.
2. **❓ Вопросы** → введите вопрос (например, *«Какие сроки указаны в договоре?»*).
3. Получите ответ, основанный **только** на содержимом документа.

---

## 📊 Что входит в QA-отчёт

Отчёт проверяет распознанный текст по нескольким критериям:

| Код | Когда срабатывает |
|-----|-------------------|
| `TOO_SHORT` | Текст короче 100 символов |
| `TOO_LONG` | Подозрительно большое количество символов (>100 000) |
| `SPECIAL_CHARS` | Доля спецсимволов превышает 20% |
| `OCR_ERRORS` | Много «мусорных» символов, характерных для плохого OCR |
| `EMPTY` | Текст пустой |

Пример вывода:
```
QA REPORT
========================================

Статистика:
  • Символов: 52
  • Слов: 8
  • Доля спецсимволов: 12.0%
  • Доля OCR-шума: 3.0%

Проверки:
  ⚠ [TOO_SHORT] Слишком короткий текст — возможно, распознан не весь документ.
  ✅ [LENGTH_OK] (пропущено)
  ⚠ [OVERALL] Проверьте качество исходного файла.
========================================
```

---

## 💾 Экспорт

При каждом экспорте создаётся папка **`exports/YYYYMMDD_HHMMSS/`** со следующими файлами:

```
exports/20260615_143022/
├── extracted.txt      # извлечённый текст
├── summary.txt        # резюме (если сгенерировано)
├── qa_report.txt      # QA-отчёт
├── metadata.json      # метаданные обработки
├── result.json        # всё вместе в одном JSON
└── report.pdf         # сводный PDF-отчёт
```

Дополнительно можно скачать **PDF-отчёт** или **единый JSON** прямо из интерфейса.

---

## 📜 История

Все экспортируемые обработки сохраняются в SQLite (`database/history.db`).
На вкладке **📜 История** можно:
- просматривать записи (файл, тип, дата, текст, резюме, QA-отчёт);
- удалять отдельные записи;
- очистить всю историю.

---

## 🧬 Сквозной мультимодальный пайплайн (Синтез)

Отдельный сценарий: объединить **аудио + PDF + изображение** в один отчёт, а финальный вывод — озвучить.

**Поток данных:**

```
Аудио (STT) ─┐
PDF (QA)    ─┼─► SynthesizerService ─► full_report.md ─► Итоговый вывод ─► TTS ─► final_summary.mp3
Изображение ─┘   (связывает источники,                    (вход для озвучки)
                 тегирует [SOURCE: ...])
```

**Два способа запуска:**

### А) Вкладка «🧬 Синтез» в Streamlit
1. Обработайте аудио, PDF и изображение на вкладке **📝 Извлечение** (тексты сохранятся в сессии).
2. На вкладке **🧬 Синтез** выберите источники, вопросы, голос и тон.
3. Нажмите **«🚀 Запустить синтез»**. Тексты переиспользуются — повторного OCR/STT нет.
4. Смотрите `full_report.md`, слушайте `final_summary.mp3`, скачивайте артефакты.

### Б) Ноутбук `notebooks/file_speech_lab_golden_path.ipynb`
Положите файлы в `data/` (`audio_podcast.mp3`, `report.pdf`, `infographic.png`), задайте `OPENAI_API_KEY` и запустите все ячейки. В `results/` появятся все артефакты.

### Артефакты пайплайна (`results/`)

```
results/
├── transcript.txt         # транскрипт аудио (с таймкодами, опц. спикеры)
├── qareport.md            # ответы на вопросы по PDF
├── image_summary.txt      # описание инфографики/схемы
├── full_report.md         # сводный отчёт (3 источника + итоговый вывод)
├── final_summary.mp3      # озвучка итогового вывода
└── log.json               # структурированный лог всех шагов
```

### `log.json` — схема

```json
{
  "run_id": "2026-06-15T12:45:00",
  "steps": [
    { "step": "stt",       "input_file": "...", "output_file": "results/transcript.txt",
      "prompt": "...", "model": "faster-whisper-base", "timestamp": "..." },
    { "step": "pdf_qa",    "input_file": "...", "output_file": "results/qareport.md",
      "questions": ["...","..."], "model": "gpt-4o-mini", "timestamp": "..." },
    { "step": "image_ocr", "input_file": "...", "output_file": "results/image_summary.txt",
      "prompt": "...", "timestamp": "..." },
    { "step": "synthesis", "input_files": ["...","...","..."], "output_file": "results/full_report.md",
      "prompt": "...", "model": "gpt-4o-mini", "timestamp": "..." },
    { "step": "tts",       "input_file": "results/full_report.md", "output_file": "results/final_summary.mp3",
      "prompt": "...", "voice": "ru-RU-SvetlanaNeural", "timestamp": "..." }
  ]
}
```

### Связка источников (`tag_source`)
Фрагменты помечаются тегом происхождения — `[SOURCE: AUDIO]` / `[SOURCE: PDF]` / `[SOURCE: IMAGE]`. Синтезатор ссылается на них явно, например: *«В аудио спикер говорит X, что подтверждается данными из таблицы 2 в PDF (значения Y)»*. См. `utils/text_tags.py`.

### TTS «промт» и интонация
`edge-tts` не принимает текстовые промты, поэтому **тон** (`neutral` / `emotional` / `formal`) реализован как LLM-перефразирование финального вывода **до** озвучки (`utils/prompts.py` → `TTS_TONE_PROMPTS`, `services/tts.py` → `apply_tts_tone`). В ноутбуке есть ячейка сравнения `neutral` vs `emotional` — получите два разных mp3 и услышите разницу в интонации.

### STT: таймкоды и спикеры
- **Таймкоды `[HH:MM:SS]`** — берутся точно из `segment.start` faster-whisper, вставляются каждые 30 сек (`AudioService.transcribe_timestamped`, `utils/text_tags.build_timestamped_transcript`).
- **Разметка спикеров `[СПИКЕР 1]/[2]`** — опциональная LLM-постобработка (faster-whisper diarization сам не делает): `label_speakers=True`.

---

## ⚙️ Настройки по умолчанию (можно менять в `utils/constants.py`)

| Параметр | Значение |
|----------|----------|
| Порог OCR для PDF | `100` символов |
| Модель Whisper | `base` (CPU, int8) |
| Интервал таймкодов STT | `30` секунд |
| Языки OCR | `ru`, `en` |
| Модель OpenAI | `gpt-4o-mini` |
| Голос TTS | `ru-RU-SvetlanaNeural` |
| Каталог результатов пайплайна | `results/` |
| Каталог экспорта | `exports/` |

---

## 🧩 Программный доступ (alias-модули)

Для скриптов и ноутбука есть тонкие обёртки над сервисами (имена — как в golden path):

```python
from services.pdfextractor import extract_pdf_text   # mode='auto'|'text'|'ocr'
from services.imageocr import ocr_image
from services.audiostt import transcribe_audio        # timestamps, label_speakers
from services.summarizer import synthesize_full_report, run_pdf_qa, summarize_image, extract_final_conclusion
from services.tts import synthesize_tts, apply_tts_tone
from services.logger import start_run, log_step, save_log
```

Низкоуровневые сервисы (для UI и сложных сценариев): `PdfService`, `ImageService`, `AudioService`, `SummaryService`, `QAService`, `TTSService`, `SynthesizerService`, `PipelineService`, `RunLogger` — все импортируются из `services`.

---

## 🛠 Решение проблем

- **OCR работает медленно в первый раз** — EasyOCR скачивает веса моделей при первом запуске (один раз).
- **`faster-whisper` долго стартует** — модель `base` (~150 МБ) скачивается и кэшируется при первом запуске.
- **OCR PDF падает с ошибкой poppler** — установите poppler (см. раздел установки) или используйте PDF с текстовым слоем.
- **Резюме/вопросы/синтез не работают** — проверьте, что задан `OPENAI_API_KEY`.
- **Разметка спикеров/тоны TTS не применяются** — нужен `OPENAI_API_KEY` (LLM-шаги).
- **CUDA недоступна** — всё работает на CPU по умолчанию (`gpu=False`, `device="cpu"`).

---

## 📜 Лицензия

MIT — используйте свободно.
