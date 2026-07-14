"""Тесты настроек и CSV импорта/экспорта."""

from __future__ import annotations

from pathlib import Path

import pytest

from coinly.db.database import get_connection
from coinly.services.category_service import CategoryService
from coinly.services.csv_service import CsvService
from coinly.services.settings_service import SettingsService
from coinly.services.transaction_service import TransactionService
from coinly.ui.money import format_money, set_currency


@pytest.fixture
def conn(tmp_path: Path):
    connection = get_connection(tmp_path / "settings_csv.db")
    CategoryService(connection).ensure_defaults()
    yield connection
    connection.close()


def test_settings_theme_and_currency(conn) -> None:
    settings = SettingsService(conn)
    settings.ensure_defaults()
    assert settings.get_theme() == "dark"
    assert settings.get_currency() == "RUB"
    assert settings.get_display_name() == "Алексей"

    settings.set_theme("dark")
    settings.set_currency("USD")
    settings.set_display_name("Иван")
    assert settings.get_theme() == "dark"
    assert settings.get_currency() == "USD"
    assert settings.currency_symbol() == "$"
    assert settings.get_display_name() == "Иван"


def test_format_money_uses_currency() -> None:
    set_currency("EUR")
    assert format_money(12.5).endswith("€")
    set_currency("RUB")
    assert "₽" in format_money(100)
    set_currency("BYN")
    assert "Б" in format_money(10)


def test_csv_export_import_roundtrip(conn, tmp_path: Path) -> None:
    cats = {c.name: c for c in CategoryService(conn).get_all()}
    txs = TransactionService(conn)
    txs.create(cats["Продукты"].id, 1230, "2026-07-12", "Пятёрочка")
    txs.create(cats["Зарплата"].id, 50000, "2026-07-10", "Аванс")

    csv_service = CsvService(conn)
    export_path = tmp_path / "out.csv"
    assert csv_service.export_transactions(export_path) == 2

    # Импорт в чистую БД
    conn2 = get_connection(tmp_path / "import.db")
    CategoryService(conn2).ensure_defaults()
    imported = CsvService(conn2).import_transactions(export_path)
    assert imported == 2
    views = TransactionService(conn2).list_filtered()
    assert len(views) == 2
    amounts = sorted(v.amount for v in views)
    assert amounts == [1230.0, 50000.0]
    conn2.close()


def test_csv_import_rolls_back_on_bad_row(conn, tmp_path: Path) -> None:
    before = len(TransactionService(conn).list_filtered())
    bad = tmp_path / "bad.csv"
    bad.write_text(
        "date,amount,category,type,description\n"
        "2026-07-01,100,Продукты,expense,ok\n"
        "not-a-date,50,Продукты,expense,bad\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        CsvService(conn).import_transactions(bad)
    assert len(TransactionService(conn).list_filtered()) == before


def test_transaction_rejects_bad_date(conn) -> None:
    cats = CategoryService(conn).get_all()
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        TransactionService(conn).create(cats[0].id, 10, "12.07.2026", None)
