"""Работа с базой данных SQLite для хранения истории обработок."""

import sqlite3
from datetime import datetime
from typing import List, Optional

from utils.constants import DB_PATH


def _get_connection() -> sqlite3.Connection:
    """Создаёт соединение с БД и включает поддержку FK."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Создаёт таблицу истории, если её ещё нет."""
    conn = _get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at  TEXT    NOT NULL,
                file_name   TEXT    NOT NULL,
                file_type   TEXT    NOT NULL,
                file_size   INTEGER,
                text        TEXT,
                summary     TEXT,
                qa_report   TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def add_record(
    file_name: str,
    file_type: str,
    text: str,
    summary: str = "",
    qa_report: str = "",
    file_size: Optional[int] = None,
) -> int:
    """Добавляет запись в историю. Возвращает id новой записи."""
    init_db()
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            INSERT INTO history
                (created_at, file_name, file_type, file_size, text, summary, qa_report)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                file_name,
                file_type,
                file_size,
                text,
                summary,
                qa_report,
            ),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def update_summary(record_id: int, summary: str) -> None:
    """Обновляет резюме записи."""
    init_db()
    conn = _get_connection()
    try:
        conn.execute(
            "UPDATE history SET summary = ? WHERE id = ?",
            (summary, record_id),
        )
        conn.commit()
    finally:
        conn.close()


def update_qa_report(record_id: int, qa_report: str) -> None:
    """Обновляет QA-отчёт записи."""
    init_db()
    conn = _get_connection()
    try:
        conn.execute(
            "UPDATE history SET qa_report = ? WHERE id = ?",
            (qa_report, record_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_records() -> List[sqlite3.Row]:
    """Возвращает все записи истории (от новых к старым)."""
    init_db()
    conn = _get_connection()
    try:
        return conn.execute(
            "SELECT * FROM history ORDER BY id DESC"
        ).fetchall()
    finally:
        conn.close()


def get_record(record_id: int) -> Optional[sqlite3.Row]:
    """Возвращает запись по id."""
    init_db()
    conn = _get_connection()
    try:
        return conn.execute(
            "SELECT * FROM history WHERE id = ?", (record_id,)
        ).fetchone()
    finally:
        conn.close()


def delete_record(record_id: int) -> None:
    """Удаляет запись из истории."""
    init_db()
    conn = _get_connection()
    try:
        conn.execute("DELETE FROM history WHERE id = ?", (record_id,))
        conn.commit()
    finally:
        conn.close()


def clear_history() -> None:
    """Полностью очищает историю."""
    init_db()
    conn = _get_connection()
    try:
        conn.execute("DELETE FROM history")
        conn.commit()
    finally:
        conn.close()
