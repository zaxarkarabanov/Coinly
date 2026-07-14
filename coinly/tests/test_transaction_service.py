"""Тесты сервисного слоя транзакций."""

from __future__ import annotations

from pathlib import Path

import pytest

from coinly.db.database import get_connection
from coinly.services.category_service import CategoryService
from coinly.services.transaction_service import TransactionService


@pytest.fixture
def services(tmp_path: Path):
    conn = get_connection(tmp_path / "service_test.db")
    cats = CategoryService(conn)
    cats.ensure_defaults()
    txs = TransactionService(conn)
    yield txs, cats
    conn.close()


def test_create_filter_and_totals(services) -> None:
    tx_service, cat_service = services
    categories = {c.name: c for c in cat_service.get_all()}

    salary = categories["Зарплата"]
    food = categories["Продукты"]

    tx_service.create(salary.id, 50000, "2026-07-01", "Аванс")
    tx_service.create(food.id, 1200, "2026-07-03", "Магазин")
    tx_service.create(food.id, 800, "2026-07-10", "Рынок")

    all_rows = tx_service.list_filtered()
    assert len(all_rows) == 3
    assert tx_service.total_income(all_rows) == 50000
    assert tx_service.total_expense(all_rows) == 2000
    assert tx_service.balance(all_rows) == 48000

    expenses = tx_service.list_filtered(category_type="expense")
    assert len(expenses) == 2
    assert all(r.category_type == "expense" for r in expenses)

    july_early = tx_service.list_filtered(date_from="2026-07-01", date_to="2026-07-05")
    assert len(july_early) == 2

    by_food = tx_service.list_filtered(category_id=food.id)
    assert len(by_food) == 2


def test_update_and_delete(services) -> None:
    tx_service, cat_service = services
    food = next(c for c in cat_service.get_all() if c.name == "Продукты")

    created = tx_service.create(food.id, 500, "2026-07-12", "Кофе")
    updated = tx_service.update(created.id, food.id, 550, "2026-07-12", "Кофе x2")
    assert updated.amount == 550
    assert tx_service.get(created.id).description == "Кофе x2"

    tx_service.delete(created.id)
    assert tx_service.get(created.id) is None
