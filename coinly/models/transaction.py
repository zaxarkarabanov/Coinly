"""Модель финансовой операции (транзакции)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Transaction:
    """Операция: category_id, amount, date, description."""

    id: int | None
    category_id: int
    amount: float
    date: str
    description: str | None = None
