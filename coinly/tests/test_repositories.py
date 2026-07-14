"""Тесты репозиториев «Coinly» на временной SQLite-базе."""

from __future__ import annotations

from pathlib import Path

import pytest

from coinly.db.database import get_connection
from coinly.models.category import Category
from coinly.models.goal import Goal
from coinly.models.transaction import Transaction
from coinly.repositories.category_repository import CategoryRepository
from coinly.repositories.goal_repository import GoalRepository
from coinly.repositories.settings_repository import SettingsRepository
from coinly.repositories.transaction_repository import TransactionRepository


@pytest.fixture
def conn(tmp_path: Path):
    """Временная БД с применённой схемой."""
    db_file = tmp_path / "test_coinly.db"
    connection = get_connection(db_file)
    yield connection
    connection.close()


def test_category_repository_crud(conn) -> None:
    repo = CategoryRepository(conn)

    created = repo.create(
        Category(id=None, name="Продукты", type="expense", color="#4CAF50", icon="cart")
    )
    assert created.id is not None
    assert created.name == "Продукты"

    fetched = repo.get(created.id)
    assert fetched is not None
    assert fetched.type == "expense"
    assert fetched.color == "#4CAF50"

    created.name = "Еда"
    updated = repo.update(created)
    assert updated.name == "Еда"
    assert repo.get(created.id).name == "Еда"

    repo.create(Category(id=None, name="Зарплата", type="income", color="#2196F3", icon="cash"))
    all_cats = repo.get_all()
    assert len(all_cats) == 2

    repo.delete(created.id)
    assert repo.get(created.id) is None
    assert len(repo.get_all()) == 1


def test_transaction_and_goal_repositories(conn) -> None:
    categories = CategoryRepository(conn)
    transactions = TransactionRepository(conn)
    goals = GoalRepository(conn)

    food = categories.create(
        Category(id=None, name="Транспорт", type="expense", color="#FF9800", icon="bus")
    )
    salary = categories.create(
        Category(id=None, name="Зарплата", type="income", color="#4CAF50", icon="wallet")
    )

    t1 = transactions.create(
        Transaction(
            id=None,
            category_id=food.id,
            amount=150.0,
            date="2026-07-01",
            description="Метро",
        )
    )
    t2 = transactions.create(
        Transaction(
            id=None,
            category_id=salary.id,
            amount=50000.0,
            date="2026-07-05",
            description="Аванс",
        )
    )
    assert t1.id is not None
    assert transactions.get(t1.id).amount == 150.0
    assert len(transactions.get_all()) == 2

    t1.amount = 200.0
    transactions.update(t1)
    assert transactions.get(t1.id).amount == 200.0

    transactions.delete(t2.id)
    assert transactions.get(t2.id) is None

    goal = goals.create(
        Goal(
            id=None,
            name="Отпуск",
            target_amount=100000.0,
            current_amount=25000.0,
            deadline="2026-12-31",
        )
    )
    assert goal.id is not None
    assert goals.get(goal.id).name == "Отпуск"

    goal.current_amount = 40000.0
    goals.update(goal)
    assert goals.get(goal.id).current_amount == 40000.0

    goals.create(
        Goal(id=None, name="Ноутбук", target_amount=80000.0, current_amount=0.0)
    )
    assert len(goals.get_all()) == 2

    goals.delete(goal.id)
    assert goals.get(goal.id) is None


def test_settings_repository_crud(conn) -> None:
    repo = SettingsRepository(conn)

    repo.create("theme", "dark")
    repo.create("currency", "RUB")

    assert repo.get("theme") == "dark"
    assert repo.get_all() == {"currency": "RUB", "theme": "dark"}

    repo.update("theme", "light")
    assert repo.get("theme") == "light"

    repo.delete("currency")
    assert repo.get("currency") is None
    assert "theme" in repo.get_all()
