"""CRUD для таблицы transactions."""

from __future__ import annotations

import sqlite3

from coinly.models.transaction import Transaction


class TransactionRepository:
    """Доступ к транзакциям через sqlite3."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def create(self, transaction: Transaction, *, commit: bool = True) -> Transaction:
        """Добавляет транзакцию, возвращает с заполненным id."""
        cursor = self._conn.execute(
            """
            INSERT INTO transactions (category_id, amount, date, description)
            VALUES (?, ?, ?, ?)
            """,
            (
                transaction.category_id,
                transaction.amount,
                transaction.date,
                transaction.description,
            ),
        )
        if commit:
            self._conn.commit()
        return Transaction(
            id=cursor.lastrowid,
            category_id=transaction.category_id,
            amount=transaction.amount,
            date=transaction.date,
            description=transaction.description,
        )

    def get(self, transaction_id: int) -> Transaction | None:
        """Возвращает транзакцию по id или None."""
        row = self._conn.execute(
            """
            SELECT id, category_id, amount, date, description
            FROM transactions WHERE id = ?
            """,
            (transaction_id,),
        ).fetchone()
        return self._row_to_model(row) if row else None

    def get_all(self) -> list[Transaction]:
        """Возвращает все транзакции."""
        rows = self._conn.execute(
            """
            SELECT id, category_id, amount, date, description
            FROM transactions ORDER BY date DESC, id DESC
            """
        ).fetchall()
        return [self._row_to_model(row) for row in rows]

    def update(self, transaction: Transaction) -> Transaction:
        """Обновляет транзакцию по id."""
        if transaction.id is None:
            raise ValueError("transaction.id обязателен для update")
        self._conn.execute(
            """
            UPDATE transactions
            SET category_id = ?, amount = ?, date = ?, description = ?
            WHERE id = ?
            """,
            (
                transaction.category_id,
                transaction.amount,
                transaction.date,
                transaction.description,
                transaction.id,
            ),
        )
        self._conn.commit()
        return transaction

    def delete(self, transaction_id: int) -> None:
        """Удаляет транзакцию по id."""
        self._conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
        self._conn.commit()

    @staticmethod
    def _row_to_model(row: sqlite3.Row) -> Transaction:
        return Transaction(
            id=row["id"],
            category_id=row["category_id"],
            amount=row["amount"],
            date=row["date"],
            description=row["description"],
        )
