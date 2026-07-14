"""Тесты аналитики: агрегации и сравнение месяцев."""

from __future__ import annotations

from pathlib import Path

import pytest

from coinly.db.database import get_connection
from coinly.services.analytics_service import AnalyticsService
from coinly.services.category_service import CategoryService
from coinly.services.transaction_service import TransactionService


@pytest.fixture
def analytics(tmp_path: Path):
    conn = get_connection(tmp_path / "analytics_test.db")
    cats = CategoryService(conn)
    cats.ensure_defaults()
    txs = TransactionService(conn)
    service = AnalyticsService(conn)

    by_name = {c.name: c for c in cats.get_all()}
    txs.create(by_name["Зарплата"].id, 50000, "2026-06-05", "Июнь")
    txs.create(by_name["Продукты"].id, 3000, "2026-06-10", "Еда")
    txs.create(by_name["Транспорт"].id, 1000, "2026-06-15", "Метро")
    txs.create(by_name["Зарплата"].id, 52000, "2026-07-05", "Июль")
    txs.create(by_name["Продукты"].id, 4000, "2026-07-08", "Еда")
    txs.create(by_name["Развлечения"].id, 2000, "2026-07-12", "Кино")

    yield service
    conn.close()


def test_expenses_by_date_and_category(analytics: AnalyticsService) -> None:
    by_date = analytics.expenses_by_date("2026-07-01", "2026-07-31")
    assert len(by_date) == 2
    assert by_date[0].date == "2026-07-08"
    assert by_date[0].amount == 4000

    by_cat = analytics.expenses_by_category("2026-07-01", "2026-07-31")
    assert len(by_cat) == 2
    assert by_cat[0].name == "Продукты"
    assert abs(by_cat[0].percent - (4000 / 6000 * 100)) < 0.01


def test_months_and_comparison(analytics: AnalyticsService) -> None:
    months = analytics.available_months()
    assert months == ["2026-07", "2026-06"]

    breakdown = analytics.months_breakdown()
    assert breakdown[0].year_month == "2026-07"
    assert breakdown[0].expense == 6000
    assert breakdown[0].income == 52000

    cmp_ = analytics.compare_months("2026-07", "2026-06")
    assert cmp_.expense_delta == 2000  # 6000 - 4000
    assert cmp_.previous.expense == 4000
    assert cmp_.income_delta == 2000
