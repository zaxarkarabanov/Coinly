"""CRUD для таблицы goals."""

from __future__ import annotations

import sqlite3

from coinly.models.goal import Goal


class GoalRepository:
    """Доступ к целям накоплений через sqlite3."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def create(self, goal: Goal) -> Goal:
        """Добавляет цель, возвращает с заполненным id."""
        cursor = self._conn.execute(
            """
            INSERT INTO goals (name, target_amount, current_amount, deadline)
            VALUES (?, ?, ?, ?)
            """,
            (goal.name, goal.target_amount, goal.current_amount, goal.deadline),
        )
        self._conn.commit()
        return Goal(
            id=cursor.lastrowid,
            name=goal.name,
            target_amount=goal.target_amount,
            current_amount=goal.current_amount,
            deadline=goal.deadline,
        )

    def get(self, goal_id: int) -> Goal | None:
        """Возвращает цель по id или None."""
        row = self._conn.execute(
            """
            SELECT id, name, target_amount, current_amount, deadline
            FROM goals WHERE id = ?
            """,
            (goal_id,),
        ).fetchone()
        return self._row_to_model(row) if row else None

    def get_all(self) -> list[Goal]:
        """Возвращает все цели."""
        rows = self._conn.execute(
            """
            SELECT id, name, target_amount, current_amount, deadline
            FROM goals ORDER BY id
            """
        ).fetchall()
        return [self._row_to_model(row) for row in rows]

    def update(self, goal: Goal) -> Goal:
        """Обновляет цель по id."""
        if goal.id is None:
            raise ValueError("goal.id обязателен для update")
        self._conn.execute(
            """
            UPDATE goals
            SET name = ?, target_amount = ?, current_amount = ?, deadline = ?
            WHERE id = ?
            """,
            (
                goal.name,
                goal.target_amount,
                goal.current_amount,
                goal.deadline,
                goal.id,
            ),
        )
        self._conn.commit()
        return goal

    def delete(self, goal_id: int) -> None:
        """Удаляет цель по id."""
        self._conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
        self._conn.commit()

    @staticmethod
    def _row_to_model(row: sqlite3.Row) -> Goal:
        return Goal(
            id=row["id"],
            name=row["name"],
            target_amount=row["target_amount"],
            current_amount=row["current_amount"],
            deadline=row["deadline"],
        )
