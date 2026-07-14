"""CRUD для таблицы settings (key/value)."""

from __future__ import annotations

import sqlite3


class SettingsRepository:
    """Доступ к настройкам через sqlite3. Модель — пара key/value."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def create(self, key: str, value: str | None) -> tuple[str, str | None]:
        """Добавляет настройку. Падает, если ключ уже есть."""
        self._conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?)",
            (key, value),
        )
        self._conn.commit()
        return key, value

    def get(self, key: str) -> str | None:
        """Возвращает value по key или None, если ключа нет."""
        row = self._conn.execute(
            "SELECT value FROM settings WHERE key = ?",
            (key,),
        ).fetchone()
        if row is None:
            return None
        return row["value"]

    def get_all(self) -> dict[str, str | None]:
        """Возвращает все настройки как словарь key → value."""
        rows = self._conn.execute(
            "SELECT key, value FROM settings ORDER BY key"
        ).fetchall()
        return {row["key"]: row["value"] for row in rows}

    def update(self, key: str, value: str | None) -> tuple[str, str | None]:
        """Обновляет value по существующему key."""
        cursor = self._conn.execute(
            "UPDATE settings SET value = ? WHERE key = ?",
            (value, key),
        )
        self._conn.commit()
        if cursor.rowcount == 0:
            raise KeyError(f"Настройка с ключом '{key}' не найдена")
        return key, value

    def delete(self, key: str) -> None:
        """Удаляет настройку по key."""
        self._conn.execute("DELETE FROM settings WHERE key = ?", (key,))
        self._conn.commit()
