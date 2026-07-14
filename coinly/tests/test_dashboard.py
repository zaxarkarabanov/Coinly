"""Тесты сводки дашборда: recent + GoalsSummary."""

from __future__ import annotations

from pathlib import Path

import pytest

from coinly.db.database import get_connection
from coinly.services.category_service import CategoryService
from coinly.services.goal_service import GoalService
from coinly.services.transaction_service import TransactionService


@pytest.fixture
def dashboard_services(tmp_path: Path):
    conn = get_connection(tmp_path / "home_test.db")
    cats = CategoryService(conn)
    cats.ensure_defaults()
    txs = TransactionService(conn)
    goals = GoalService(conn)
    yield txs, cats, goals, conn
    conn.close()


def test_recent_and_totals(dashboard_services) -> None:
    tx_service, cat_service, _, _ = dashboard_services
    cats = {c.name: c for c in cat_service.get_all()}
    tx_service.create(cats["Зарплата"].id, 40000, "2026-07-01", "Зарплата")
    tx_service.create(cats["Продукты"].id, 1500, "2026-07-02", "Магазин")
    tx_service.create(cats["Транспорт"].id, 200, "2026-07-03", "Метро")

    recent = tx_service.recent(2)
    assert len(recent) == 2
    assert recent[0].date >= recent[1].date
    assert tx_service.balance() == 40000 - 1500 - 200


def test_goals_summary(dashboard_services) -> None:
    _, _, goal_service, _ = dashboard_services
    empty = goal_service.summary()
    assert empty.count == 0
    assert empty.progress_percent == 0.0

    goal_service.create("Отпуск", 100000, 25000, "2026-12-31")
    goal_service.create("Ноутбук", 80000, 40000)
    summary = goal_service.summary()
    assert summary.count == 2
    assert summary.active_count == 2
    assert summary.current_total == 65000
    assert summary.target_total == 180000
    assert abs(summary.progress_percent - (65000 / 180000 * 100)) < 0.01
