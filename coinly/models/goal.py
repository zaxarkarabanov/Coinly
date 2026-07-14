"""Модель цели накоплений."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Goal:
    """Цель: name, target_amount, current_amount, deadline."""

    id: int | None
    name: str
    target_amount: float
    current_amount: float = 0.0
    deadline: str | None = None
