"""Сервис аналитики: агрегации по датам, категориям и месяцам."""

from __future__ import annotations

from calendar import monthrange
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
import sqlite3

from coinly.repositories.category_repository import CategoryRepository
from coinly.repositories.transaction_repository import TransactionRepository

_MONTH_NAMES_RU = (
    "",
    "Январь",
    "Февраль",
    "Март",
    "Апрель",
    "Май",
    "Июнь",
    "Июль",
    "Август",
    "Сентябрь",
    "Октябрь",
    "Ноябрь",
    "Декабрь",
)


@dataclass
class DateAmount:
    """Сумма расходов за одну дату."""

    date: str
    amount: float


@dataclass
class CategoryAmount:
    """Сумма расходов по категории с долей от общей суммы."""

    category_id: int
    name: str
    color: str | None
    amount: float
    percent: float


@dataclass
class MonthSummary:
    """Итоги за календарный месяц (YYYY-MM)."""

    year_month: str
    label: str
    income: float
    expense: float

    @property
    def balance(self) -> float:
        return self.income - self.expense


@dataclass
class PeriodComparison:
    """Сравнение двух месяцев: абсолютные значения и дельта расходов."""

    current: MonthSummary
    previous: MonthSummary
    expense_delta: float
    expense_delta_percent: float | None
    income_delta: float
    income_delta_percent: float | None


def month_label(year_month: str) -> str:
    """'2026-07' → 'Июль 2026'."""
    year, month = year_month.split("-")
    return f"{_MONTH_NAMES_RU[int(month)]} {year}"


def month_bounds(year_month: str) -> tuple[str, str]:
    """Границы месяца: (первый день, последний день) в ISO."""
    year, month = map(int, year_month.split("-"))
    last_day = monthrange(year, month)[1]
    return f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}-{last_day:02d}"


class AnalyticsService:
    """Агрегации для графиков и сравнения периодов. Без SQL в UI."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._transactions = TransactionRepository(conn)
        self._categories = CategoryRepository(conn)

    def available_months(self) -> list[str]:
        """Список YYYY-MM, в которых есть операции (новые сверху)."""
        months = {tx.date[:7] for tx in self._transactions.get_all() if tx.date}
        return sorted(months, reverse=True)

    def expenses_by_date(
        self,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> list[DateAmount]:
        """Расходы по дням (для линейного графика), по возрастанию даты."""
        totals: dict[str, float] = defaultdict(float)
        categories = {c.id: c for c in self._categories.get_all() if c.id is not None}

        for tx in self._transactions.get_all():
            category = categories.get(tx.category_id)
            if category is None or category.type != "expense":
                continue
            if date_from and tx.date < date_from:
                continue
            if date_to and tx.date > date_to:
                continue
            totals[tx.date] += tx.amount

        return [
            DateAmount(date=day, amount=amount)
            for day, amount in sorted(totals.items())
        ]

    def expenses_by_category(
        self,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> list[CategoryAmount]:
        """Расходы по категориям (для donut), убывание суммы."""
        totals: dict[int, float] = defaultdict(float)
        categories = {c.id: c for c in self._categories.get_all() if c.id is not None}

        for tx in self._transactions.get_all():
            category = categories.get(tx.category_id)
            if category is None or category.type != "expense":
                continue
            if date_from and tx.date < date_from:
                continue
            if date_to and tx.date > date_to:
                continue
            totals[tx.category_id] += tx.amount

        grand_total = sum(totals.values())
        result: list[CategoryAmount] = []
        for cat_id, amount in sorted(totals.items(), key=lambda x: x[1], reverse=True):
            category = categories[cat_id]
            percent = (amount / grand_total * 100.0) if grand_total > 0 else 0.0
            result.append(
                CategoryAmount(
                    category_id=cat_id,
                    name=category.name,
                    color=category.color,
                    amount=amount,
                    percent=percent,
                )
            )
        return result

    def month_summary(self, year_month: str) -> MonthSummary:
        """Итоги доходов/расходов за месяц."""
        date_from, date_to = month_bounds(year_month)
        categories = {c.id: c for c in self._categories.get_all() if c.id is not None}
        income = 0.0
        expense = 0.0
        for tx in self._transactions.get_all():
            if tx.date < date_from or tx.date > date_to:
                continue
            category = categories.get(tx.category_id)
            if category is None:
                continue
            if category.type == "income":
                income += tx.amount
            elif category.type == "expense":
                expense += tx.amount
        return MonthSummary(
            year_month=year_month,
            label=month_label(year_month),
            income=income,
            expense=expense,
        )

    def months_breakdown(self) -> list[MonthSummary]:
        """Разбивка по всем месяцам, где были операции."""
        return [self.month_summary(ym) for ym in self.available_months()]

    def compare_months(self, current_ym: str, previous_ym: str) -> PeriodComparison:
        """Сравнение двух месяцев (расходы и доходы)."""
        current = self.month_summary(current_ym)
        previous = self.month_summary(previous_ym)
        expense_delta = current.expense - previous.expense
        income_delta = current.income - previous.income
        return PeriodComparison(
            current=current,
            previous=previous,
            expense_delta=expense_delta,
            expense_delta_percent=_delta_percent(previous.expense, expense_delta),
            income_delta=income_delta,
            income_delta_percent=_delta_percent(previous.income, income_delta),
        )

    def previous_month(self, year_month: str) -> str:
        """Предыдущий календарный месяц относительно YYYY-MM."""
        year, month = map(int, year_month.split("-"))
        if month == 1:
            return f"{year - 1:04d}-12"
        return f"{year:04d}-{month - 1:02d}"

    @staticmethod
    def current_year_month() -> str:
        today = date.today()
        return f"{today.year:04d}-{today.month:02d}"


def _delta_percent(base: float, delta: float) -> float | None:
    if base == 0:
        return None
    return delta / base * 100.0
