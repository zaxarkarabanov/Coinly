"""Демо-данные: 10 категорий и 10 операций (доходы + расходы)."""

from __future__ import annotations

from datetime import date, timedelta
import sqlite3

from coinly.services.category_service import CategoryService
from coinly.services.goal_service import GoalService
from coinly.services.transaction_service import TransactionService

# Ровно 10 категорий: доходы + расходы
_CATEGORIES: list[tuple[str, str, str, str]] = [
    ("Зарплата", "income", "#2dd4bf", "wallet"),
    ("Фриланс", "income", "#4caf50", "work"),
    ("Продукты", "expense", "#7c3aed", "cart"),
    ("Транспорт", "expense", "#ff9800", "bus"),
    ("Развлечения", "expense", "#e91e63", "fun"),
    ("Жильё", "expense", "#2196f3", "home"),
    ("Здоровье", "expense", "#f44336", "health"),
    ("Образование", "expense", "#9c27b0", "education"),
    ("Подарки", "expense", "#e91e63", "gift"),
    ("Путешествия", "expense", "#00bcd4", "travel"),
]


def ensure_demo_categories(cats: CategoryService) -> int:
    """Добавляет недостающие из набора 10 категорий. Возвращает сколько создано."""
    existing = {c.name for c in cats.get_all()}
    created = 0
    for name, cat_type, color, icon in _CATEGORIES:
        if name in existing:
            continue
        try:
            cats.create(name, cat_type, color, icon)
            created += 1
        except ValueError:
            pass
    return created


def seed_demo_data(conn: sqlite3.Connection, *, clear_transactions: bool = False) -> str:
    """Заполняет БД: 10 категорий и 10 операций. Возвращает краткий отчёт."""
    cats = CategoryService(conn)
    cats.ensure_defaults()
    created_cats = ensure_demo_categories(cats)

    tx = TransactionService(conn)
    goals = GoalService(conn)

    if clear_transactions:
        for row in tx.list_filtered():
            tx.delete(row.id)

    by_name = {c.name: c for c in cats.get_all() if c.id is not None}
    today = date.today()

    def cat_id(name: str) -> int:
        c = by_name.get(name)
        if c is None or c.id is None:
            raise ValueError(f"Нет категории «{name}»")
        return c.id

    # Ровно 10 разных операций: доходы и расходы
    samples: list[tuple[str, float, date, str]] = [
        ("Зарплата", 120300, today - timedelta(days=1), "Основной доход"),
        ("Фриланс", 18500, today - timedelta(days=3), "Заказ на сайт"),
        ("Продукты", 1230, today, "Пятёрочка"),
        ("Транспорт", 560, today, "Метро и такси"),
        ("Развлечения", 2500, today - timedelta(days=2), "Кино"),
        ("Жильё", 28500, today.replace(day=1), "Аренда + коммуналка"),
        ("Здоровье", 3200, today - timedelta(days=5), "Аптека"),
        ("Образование", 4900, today - timedelta(days=7), "Онлайн-курс"),
        ("Подарки", 4500, today - timedelta(days=9), "День рождения"),
        ("Путешествия", 12000, today - timedelta(days=12), "Билеты"),
    ]

    created_tx = 0
    for name, amount, when, desc in samples:
        if name not in by_name:
            continue
        tx.create(cat_id(name), amount, when.isoformat(), desc)
        created_tx += 1

    created_goals = 0
    if not any(g.name == "Новый ноутбук" for g in goals.get_all()):
        goals.create("Новый ноутбук", 80000, 35000)
        created_goals += 1
    if not any(g.name == "Отпуск" for g in goals.get_all()):
        goals.create("Отпуск", 60000, 20000)
        created_goals += 1

    return (
        f"Категорий добавлено: {created_cats}, "
        f"операций: {created_tx}, целей: {created_goals}"
    )


if __name__ == "__main__":
    from coinly.db.database import get_connection

    connection = get_connection()
    print(seed_demo_data(connection))
    connection.close()
