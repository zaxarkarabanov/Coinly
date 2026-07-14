"""Экспорт и импорт транзакций в CSV."""

from __future__ import annotations

import csv
from pathlib import Path
import sqlite3

from coinly.models.category import Category
from coinly.repositories.category_repository import CategoryRepository
from coinly.services.transaction_service import TransactionService

_CSV_FIELDS = ("date", "amount", "category", "type", "description")


class CsvService:
    """Обмен операциями с CSV-файлом через сервисный слой."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._tx_service = TransactionService(conn)
        self._categories = CategoryRepository(conn)

    def export_transactions(self, path: Path | str) -> int:
        """Пишет все операции в CSV. Возвращает число строк."""
        rows = self._tx_service.list_filtered()
        path = Path(path)
        with path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=_CSV_FIELDS)
            writer.writeheader()
            for view in rows:
                writer.writerow(
                    {
                        "date": view.date,
                        "amount": f"{view.amount:.2f}",
                        "category": view.category_name,
                        "type": view.category_type,
                        "description": view.description or "",
                    }
                )
        return len(rows)

    def import_transactions(self, path: Path | str) -> int:
        """Читает CSV и создаёт операции. При ошибке откатывает весь импорт."""
        rows = self._parse_file(Path(path))
        if not rows:
            return 0

        try:
            for date, amount, category_name, cat_type, description in rows:
                category = self._find_or_create_category(
                    category_name, cat_type, commit=False
                )
                assert category.id is not None
                self._tx_service.create(
                    category.id, amount, date, description, commit=False
                )
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise
        return len(rows)

    def _parse_file(
        self, path: Path
    ) -> list[tuple[str, float, str, str, str | None]]:
        """Читает и валидирует CSV до записи в БД."""
        parsed: list[tuple[str, float, str, str, str | None]] = []
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if not reader.fieldnames:
                raise ValueError("CSV пустой или без заголовка")
            missing = [
                f
                for f in ("date", "amount", "category", "type")
                if f not in reader.fieldnames
            ]
            if missing:
                raise ValueError(
                    "В CSV нужны колонки: date, amount, category, type "
                    "(description — опционально)"
                )
            for row in reader:
                date = (row.get("date") or "").strip()
                amount_raw = (row.get("amount") or "").strip().replace(",", ".")
                category_name = (row.get("category") or "").strip()
                cat_type = (row.get("type") or "").strip().lower()
                description = (row.get("description") or "").strip() or None

                if not date and not amount_raw and not category_name:
                    continue
                if not date or not amount_raw or not category_name:
                    raise ValueError("В строке CSV не хватает date/amount/category")
                if cat_type not in ("income", "expense"):
                    raise ValueError(
                        f"Некорректный type «{cat_type}» (нужно income или expense)"
                    )
                try:
                    amount = float(amount_raw)
                except ValueError as exc:
                    raise ValueError(f"Некорректная сумма: {amount_raw}") from exc
                if amount <= 0:
                    raise ValueError("Сумма должна быть больше нуля")
                if len(date) != 10 or date[4] != "-" or date[7] != "-":
                    raise ValueError(
                        f"Дата «{date}» должна быть в формате YYYY-MM-DD"
                    )
                parsed.append((date, amount, category_name, cat_type, description))
        return parsed

    def _find_or_create_category(
        self, name: str, cat_type: str, *, commit: bool = True
    ) -> Category:
        for category in self._categories.get_all():
            if category.name == name and category.type == cat_type:
                return category
        return self._categories.create(
            Category(id=None, name=name, type=cat_type, color="#7c3aed", icon="other"),
            commit=commit,
        )
