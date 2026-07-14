"""Тесты сервисного слоя категорий."""

from __future__ import annotations

from pathlib import Path

import pytest

from coinly.db.database import get_connection
from coinly.services.category_service import CategoryService
from coinly.services.transaction_service import TransactionService


@pytest.fixture
def cat_service(tmp_path: Path):
    conn = get_connection(tmp_path / "categories_test.db")
    service = CategoryService(conn)
    yield service, conn
    conn.close()


def test_category_crud(cat_service) -> None:
    service, _ = cat_service
    created = service.create("Подписка", "expense", "#9c27b0", "other")
    assert created.id is not None
    assert created.name == "Подписка"

    updated = service.update(created.id, "Подписки", "expense", "#7c3aed", "fun")
    assert updated.name == "Подписки"
    assert service.get(created.id).icon == "fun"

    service.create("Фриланс", "income", "#2dd4bf", "work")
    assert len(service.get_all()) == 2

    service.delete(created.id)
    assert service.get(created.id) is None
    assert len(service.get_all()) == 1


def test_cannot_delete_category_with_transactions(cat_service) -> None:
    service, conn = cat_service
    category = service.create("Такси", "expense", "#ff9800", "bus")
    tx_service = TransactionService(conn)
    tx_service.create(category.id, 300, "2026-07-12", "Поездка")

    with pytest.raises(ValueError, match="связанные операции"):
        service.delete(category.id)
