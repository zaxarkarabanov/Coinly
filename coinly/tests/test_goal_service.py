"""Тесты CRUD и прогресса целей."""

from __future__ import annotations

from pathlib import Path

import pytest

from coinly.db.database import get_connection
from coinly.services.goal_service import GoalService, goal_progress_percent


@pytest.fixture
def goals(tmp_path: Path):
    conn = get_connection(tmp_path / "goals_test.db")
    service = GoalService(conn)
    yield service
    conn.close()


def test_goal_crud_and_progress(goals: GoalService) -> None:
    created = goals.create("Ноутбук", 80000, 35000, "2026-12-01")
    assert created.id is not None
    assert abs(goal_progress_percent(created) - 43.75) < 0.01

    updated = goals.update(created.id, "Новый ноутбук", 80000, 40000, "2026-12-01")
    assert updated.name == "Новый ноутбук"
    assert goals.get(created.id).current_amount == 40000

    goals.create("Отпуск", 60000, 20000)
    assert len(goals.get_all()) == 2

    goals.delete(created.id)
    assert goals.get(created.id) is None
    assert len(goals.get_all()) == 1


def test_goal_validation(goals: GoalService) -> None:
    with pytest.raises(ValueError, match="Название"):
        goals.create("  ", 1000, 0)
    with pytest.raises(ValueError, match="Целевая сумма"):
        goals.create("X", 0, 0)
    with pytest.raises(ValueError, match="превышать"):
        goals.create("X", 100, 150)


def test_add_to_piggy(goals: GoalService) -> None:
    created = goals.create("Отпуск", 60000, 20000)
    assert created.id is not None

    updated = goals.add_to_piggy(created.id, 5000)
    assert updated.current_amount == 25000

    with pytest.raises(ValueError, match="больше нуля"):
        goals.add_to_piggy(created.id, 0)

    with pytest.raises(ValueError, match="не больше"):
        goals.add_to_piggy(created.id, 50000)

    filled = goals.add_to_piggy(created.id, 35000)
    assert filled.current_amount == 60000

    with pytest.raises(ValueError, match="достигнута"):
        goals.add_to_piggy(created.id, 1)
