"""CRUD для таблицы categories."""

from __future__ import annotations

import sqlite3

from coinly.models.category import Category


class CategoryRepository:
    """Доступ к категориям через sqlite3."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def create(self, category: Category, *, commit: bool = True) -> Category:
        """Добавляет категорию, возвращает с заполненным id."""
        cursor = self._conn.execute(
            """
            INSERT INTO categories (name, type, color, icon)
            VALUES (?, ?, ?, ?)
            """,
            (category.name, category.type, category.color, category.icon),
        )
        if commit:
            self._conn.commit()
        return Category(
            id=cursor.lastrowid,
            name=category.name,
            type=category.type,
            color=category.color,
            icon=category.icon,
        )

    def get(self, category_id: int) -> Category | None:
        """Возвращает категорию по id или None."""
        row = self._conn.execute(
            "SELECT id, name, type, color, icon FROM categories WHERE id = ?",
            (category_id,),
        ).fetchone()
        return self._row_to_model(row) if row else None

    def get_all(self) -> list[Category]:
        """Возвращает все категории."""
        rows = self._conn.execute(
            "SELECT id, name, type, color, icon FROM categories ORDER BY id"
        ).fetchall()
        return [self._row_to_model(row) for row in rows]

    def update(self, category: Category) -> Category:
        """Обновляет категорию по id."""
        if category.id is None:
            raise ValueError("category.id обязателен для update")
        self._conn.execute(
            """
            UPDATE categories
            SET name = ?, type = ?, color = ?, icon = ?
            WHERE id = ?
            """,
            (category.name, category.type, category.color, category.icon, category.id),
        )
        self._conn.commit()
        return category

    def delete(self, category_id: int) -> None:
        """Удаляет категорию по id."""
        self._conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        self._conn.commit()

    @staticmethod
    def _row_to_model(row: sqlite3.Row) -> Category:
        return Category(
            id=row["id"],
            name=row["name"],
            type=row["type"],
            color=row["color"],
            icon=row["icon"],
        )
