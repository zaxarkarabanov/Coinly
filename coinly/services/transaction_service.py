"""Сервис транзакций: CRUD, фильтры и подсчёт сумм."""

from __future__ import annotations

from dataclasses import dataclass
import sqlite3

from coinly.models.transaction import Transaction
from coinly.repositories.category_repository import CategoryRepository
from coinly.repositories.transaction_repository import TransactionRepository


@dataclass
class TransactionView:
    """Транзакция с данными категории для отображения в UI."""

    id: int
    category_id: int
    category_name: str
    category_type: str
    amount: float
    date: str
    description: str | None
    category_color: str | None = None
    category_icon: str | None = None


class TransactionService:
    """Бизнес-логика операций. UI обращается только сюда, не в репозиторий."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._transactions = TransactionRepository(conn)
        self._categories = CategoryRepository(conn)

    def create(
        self,
        category_id: int,
        amount: float,
        date: str,
        description: str | None = None,
        *,
        commit: bool = True,
    ) -> Transaction:
        """Создаёт операцию после базовой проверки."""
        self._validate(category_id, amount, date)
        return self._transactions.create(
            Transaction(
                id=None,
                category_id=category_id,
                amount=amount,
                date=date,
                description=description or None,
            ),
            commit=commit,
        )

    def update(
        self,
        transaction_id: int,
        category_id: int,
        amount: float,
        date: str,
        description: str | None = None,
    ) -> Transaction:
        """Обновляет существующую операцию."""
        existing = self._transactions.get(transaction_id)
        if existing is None:
            raise ValueError(f"Транзакция id={transaction_id} не найдена")
        self._validate(category_id, amount, date)
        return self._transactions.update(
            Transaction(
                id=transaction_id,
                category_id=category_id,
                amount=amount,
                date=date,
                description=description or None,
            )
        )

    def delete(self, transaction_id: int) -> None:
        """Удаляет операцию по id."""
        if self._transactions.get(transaction_id) is None:
            raise ValueError(f"Транзакция id={transaction_id} не найдена")
        self._transactions.delete(transaction_id)

    def get(self, transaction_id: int) -> Transaction | None:
        return self._transactions.get(transaction_id)

    def list_filtered(
        self,
        date_from: str | None = None,
        date_to: str | None = None,
        category_id: int | None = None,
        category_type: str | None = None,
    ) -> list[TransactionView]:
        """Возвращает операции с фильтром по дате, категории и типу."""
        categories = {c.id: c for c in self._categories.get_all() if c.id is not None}
        views: list[TransactionView] = []

        for tx in self._transactions.get_all():
            if tx.id is None:
                continue
            category = categories.get(tx.category_id)
            if category is None:
                continue

            if date_from and tx.date < date_from:
                continue
            if date_to and tx.date > date_to:
                continue
            if category_id is not None and tx.category_id != category_id:
                continue
            if category_type and category.type != category_type:
                continue

            views.append(
                TransactionView(
                    id=tx.id,
                    category_id=tx.category_id,
                    category_name=category.name,
                    category_type=category.type,
                    amount=tx.amount,
                    date=tx.date,
                    description=tx.description,
                    category_color=category.color,
                    category_icon=category.icon,
                )
            )
        return views

    def total_income(self, items: list[TransactionView] | None = None) -> float:
        """Сумма доходов (по отфильтрованному списку или по всем)."""
        data = items if items is not None else self.list_filtered()
        return sum(v.amount for v in data if v.category_type == "income")

    def total_expense(self, items: list[TransactionView] | None = None) -> float:
        """Сумма расходов."""
        data = items if items is not None else self.list_filtered()
        return sum(v.amount for v in data if v.category_type == "expense")

    def balance(self, items: list[TransactionView] | None = None) -> float:
        """Баланс = доходы − расходы."""
        data = items if items is not None else self.list_filtered()
        return self.total_income(data) - self.total_expense(data)

    def recent(self, limit: int = 10) -> list[TransactionView]:
        """Последние операции (уже отсортированы по дате убыв.)."""
        return self.list_filtered()[: max(0, limit)]

    def _validate(self, category_id: int, amount: float, date: str) -> None:
        if amount <= 0:
            raise ValueError("Сумма должна быть больше нуля")
        if not date:
            raise ValueError("Дата обязательна")
        if len(date) != 10 or date[4] != "-" or date[7] != "-":
            raise ValueError("Дата должна быть в формате YYYY-MM-DD")
        try:
            year, month, day = int(date[0:4]), int(date[5:7]), int(date[8:10])
            from datetime import date as date_cls

            date_cls(year, month, day)
        except ValueError as exc:
            raise ValueError("Некорректная дата") from exc
        if self._categories.get(category_id) is None:
            raise ValueError(f"Категория id={category_id} не найдена")
