"""Сервис категорий — CRUD и стартовый набор для UI."""

from __future__ import annotations

import sqlite3

from coinly.models.category import Category
from coinly.repositories.category_repository import CategoryRepository
from coinly.repositories.transaction_repository import TransactionRepository

_DEFAULT_CATEGORIES: list[tuple[str, str, str, str]] = [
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

_ALLOWED_TYPES = frozenset({"income", "expense"})


class CategoryService:
    """Бизнес-логика категорий. UI не ходит в репозиторий напрямую."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._repo = CategoryRepository(conn)
        self._transactions = TransactionRepository(conn)

    def ensure_defaults(self) -> None:
        """Если категорий нет — добавляет базовый набор."""
        if self._repo.get_all():
            return
        for name, cat_type, color, icon in _DEFAULT_CATEGORIES:
            self._repo.create(
                Category(id=None, name=name, type=cat_type, color=color, icon=icon)
            )

    def get_all(self) -> list[Category]:
        return self._repo.get_all()

    def get(self, category_id: int) -> Category | None:
        return self._repo.get(category_id)

    def create(
        self,
        name: str,
        cat_type: str,
        color: str | None = None,
        icon: str | None = None,
    ) -> Category:
        """Создаёт категорию после проверки полей."""
        name, cat_type, color, icon = self._validate(name, cat_type, color, icon)
        return self._repo.create(
            Category(id=None, name=name, type=cat_type, color=color, icon=icon)
        )

    def update(
        self,
        category_id: int,
        name: str,
        cat_type: str,
        color: str | None = None,
        icon: str | None = None,
    ) -> Category:
        """Обновляет существующую категорию."""
        existing = self._repo.get(category_id)
        if existing is None:
            raise ValueError(f"Категория id={category_id} не найдена")
        name, cat_type, color, icon = self._validate(name, cat_type, color, icon)
        if existing.type != cat_type:
            linked = [
                tx
                for tx in self._transactions.get_all()
                if tx.category_id == category_id
            ]
            if linked:
                raise ValueError(
                    "Нельзя сменить тип категории: есть связанные операции. "
                    "Сначала удалите или переназначьте их."
                )
        return self._repo.update(
            Category(
                id=category_id,
                name=name,
                type=cat_type,
                color=color,
                icon=icon,
            )
        )

    def delete(self, category_id: int) -> None:
        """Удаляет категорию, если на неё нет операций."""
        if self._repo.get(category_id) is None:
            raise ValueError(f"Категория id={category_id} не найдена")
        linked = [
            tx for tx in self._transactions.get_all() if tx.category_id == category_id
        ]
        if linked:
            raise ValueError(
                "Нельзя удалить категорию: есть связанные операции. "
                "Сначала удалите или переназначьте их."
            )
        self._repo.delete(category_id)

    @staticmethod
    def _validate(
        name: str,
        cat_type: str,
        color: str | None,
        icon: str | None,
    ) -> tuple[str, str, str | None, str | None]:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValueError("Название категории обязательно")
        if cat_type not in _ALLOWED_TYPES:
            raise ValueError("Тип должен быть income или expense")
        cleaned_color = color.strip() if color else None
        if cleaned_color == "":
            cleaned_color = None
        cleaned_icon = icon.strip() if icon else None
        if cleaned_icon == "":
            cleaned_icon = None
        return cleaned_name, cat_type, cleaned_color, cleaned_icon
