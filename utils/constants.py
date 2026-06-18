"""Глобальные константы проекта File & Speech Lab."""

import os
from pathlib import Path

# Корень проекта
BASE_DIR = Path(__file__).resolve().parent.parent

# Каталоги
EXPORTS_DIR = BASE_DIR / "exports"
DB_PATH = BASE_DIR / "database" / "history.db"
RESULTS_DIR = BASE_DIR / "results"   # артефакты сквозного пайплайна
DATA_DIR = BASE_DIR / "data"         # исходные файлы для ноутбука
LOG_PATH = RESULTS_DIR / "log.json"  # структурированный лог пайплайна

# Поддерживаемые типы файлов
SUPPORTED_PDF_TYPES = ["pdf"]
SUPPORTED_IMAGE_TYPES = ["png", "jpg", "jpeg", "bmp", "webp", "tiff"]
SUPPORTED_AUDIO_TYPES = ["wav", "mp3", "m4a"]

# Порог для запуска OCR на PDF
PDF_OCR_THRESHOLD = 100  # символов

# Параметры Whisper
WHISPER_MODEL = "base"
WHISPER_MODEL_LABEL = "faster-whisper-base"   # человекочитаемое имя для log.json
STT_TIMESTAMP_INTERVAL = 30                    # секунд между таймкодами [HH:MM:SS]

# Языки для EasyOCR
OCR_LANGUAGES = ["ru", "en"]

# Модели OpenAI
OPENAI_CHAT_MODEL = "gpt-4o-mini"
OPENAI_MAX_TOKENS_SUMMARY = 800
OPENAI_MAX_TOKENS_DETAILED = 2000
OPENAI_MAX_TOKENS_QA = 1000
OPENAI_MAX_TOKENS_SYNTHESIS = 2500   # full_report.md (мультимодальный синтез)
OPENAI_MAX_TOKENS_CONCLUSION = 600   # перефразирование финального вывода (TTS-тон)

# TTS
TTS_VOICE = "ru-RU-SvetlanaNeural"
TTS_RATE = "+0%"

# QA Report пороги
QA_MIN_TEXT_LENGTH = 100
QA_SUSPICIOUS_LENGTH = 100000
QA_SPECIAL_CHAR_RATIO = 0.20  # 20% спецсимволов — подозрительно
QA_OCR_ERROR_RATIO = 0.15     # 15% "странных" символов — подозрительно

# Статусы обработки
STATUS_OK = "OK"
STATUS_WARNING = "WARNING"
STATUS_ERROR = "ERROR"

# Создаем нужные каталоги при импорте
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
(BASE_DIR / "database").mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)
