"""Сервис целей накоплений: CRUD и прогресс."""

from __future__ import annotations

from dataclasses import dataclass
import sqlite3

from coinly.models.goal import Goal
from coinly.repositories.goal_repository import GoalRepository


@dataclass
class GoalsSummary:
    """Сводка по целям для карточки на дашборде."""

    count: int
    active_count: int
    current_total: float
    target_total: float

    @property
    def progress_percent(self) -> float:
        if self.target_total <= 0:
            return 0.0
        return min(100.0, self.current_total / self.target_total * 100.0)


def goal_progress_percent(goal: Goal) -> float:
    """Прогресс одной цели: current / target в процентах."""
    if goal.target_amount <= 0:
        return 0.0
    return min(100.0, goal.current_amount / goal.target_amount * 100.0)


class GoalService:
    """Бизнес-логика целей. UI обращается только сюда."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._repo = GoalRepository(conn)

    def get_all(self) -> list[Goal]:
        return self._repo.get_all()

    def get(self, goal_id: int) -> Goal | None:
        return self._repo.get(goal_id)

    def create(
        self,
        name: str,
        target_amount: float,
        current_amount: float = 0.0,
        deadline: str | None = None,
    ) -> Goal:
        name, target_amount, current_amount, deadline = self._validate(
            name, target_amount, current_amount, deadline
        )
        return self._repo.create(
            Goal(
                id=None,
                name=name,
                target_amount=target_amount,
                current_amount=current_amount,
                deadline=deadline,
            )
        )

    def update(
        self,
        goal_id: int,
        name: str,
        target_amount: float,
        current_amount: float,
        deadline: str | None = None,
    ) -> Goal:
        if self._repo.get(goal_id) is None:
            raise ValueError(f"Цель id={goal_id} не найдена")
        name, target_amount, current_amount, deadline = self._validate(
            name, target_amount, current_amount, deadline
        )
        return self._repo.update(
            Goal(
                id=goal_id,
                name=name,
                target_amount=target_amount,
                current_amount=current_amount,
                deadline=deadline,
            )
        )

    def add_to_piggy(self, goal_id: int, amount: float) -> Goal:
        """Добавляет сумму в копилку цели (current_amount), не выше target."""
        goal = self._repo.get(goal_id)
        if goal is None:
            raise ValueError(f"Цель id={goal_id} не найдена")
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть больше нуля")
        remaining = goal.target_amount - goal.current_amount
        if remaining <= 0:
            raise ValueError("Цель уже достигнута")
        if amount > remaining:
            raise ValueError(
                f"Можно положить не больше {remaining:.2f} — иначе превысится цель"
            )
        new_current = goal.current_amount + amount
        return self._repo.update(
            Goal(
                id=goal.id,
                name=goal.name,
                target_amount=goal.target_amount,
                current_amount=new_current,
                deadline=goal.deadline,
            )
        )

    def delete(self, goal_id: int) -> None:
        if self._repo.get(goal_id) is None:
            raise ValueError(f"Цель id={goal_id} не найдена")
        self._repo.delete(goal_id)

    def summary(self) -> GoalsSummary:
        """Считает число целей и суммы current/target."""
        goals = self._repo.get_all()
        active = sum(1 for g in goals if g.current_amount < g.target_amount)
        return GoalsSummary(
            count=len(goals),
            active_count=active,
            current_total=sum(g.current_amount for g in goals),
            target_total=sum(g.target_amount for g in goals),
        )

    @staticmethod
    def _validate(
        name: str,
        target_amount: float,
        current_amount: float,
        deadline: str | None,
    ) -> tuple[str, float, float, str | None]:
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("Название цели обязательно")
        if target_amount <= 0:
            raise ValueError("Целевая сумма должна быть больше нуля")
        if current_amount < 0:
            raise ValueError("Текущая сумма не может быть отрицательной")
        if current_amount > target_amount:
            raise ValueError("Текущая сумма не может превышать целевую")
        cleaned_deadline = deadline.strip() if deadline else None
        if cleaned_deadline == "":
            cleaned_deadline = None
        return cleaned, target_amount, current_amount, cleaned_deadline
