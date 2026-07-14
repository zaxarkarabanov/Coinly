"""Инициализация и подключение к SQLite-базе «Coinly».

При первом запуске создаёт coinly.db рядом с программой и применяет schema.sql.
При повторном запуске просто открывает существующий файл.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from coinly.paths import default_db_path, schema_path

DEFAULT_DB_PATH = default_db_path()


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Открывает соединение с БД и при необходимости создаёт схему."""
    path = Path(db_path) if db_path is not None else default_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    """Применяет schema.sql, если таблиц ещё нет (IF NOT EXISTS в скрипте)."""
    schema_sql = schema_path().read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    conn.commit()
