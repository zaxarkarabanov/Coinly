"""Модель категории доходов/расходов."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Category:
    """Категория: name, type (income/expense), color, icon."""

    id: int | None
    name: str
    type: str
    color: str | None = None
    icon: str | None = None
