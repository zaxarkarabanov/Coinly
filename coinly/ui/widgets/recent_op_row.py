"""Строка последней операции для дашборда."""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from coinly.services.transaction_service import TransactionView
from coinly.ui.design_tokens import INCOME, PRIMARY, TEXT
from coinly.ui.icons import category_badge_pixmap
from coinly.ui.money import format_money


def _friendly_date(iso: str) -> str:
    today = date.today()
    try:
        y, m, d = map(int, iso.split("-"))
        value = date(y, m, d)
    except ValueError:
        return iso
    if value == today:
        return "Сегодня"
    if value == today - timedelta(days=1):
        return "Вчера"
    return iso


class RecentOpRow(QFrame):
    """Компактная строка: badge категории, название, сумма, дата."""

    def __init__(self, view: TransactionView, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("recentOpRow")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(12)

        color = view.category_color or (
            INCOME if view.category_type == "income" else PRIMARY
        )
        badge = QLabel()
        badge.setFixedSize(36, 36)
        badge.setPixmap(
            category_badge_pixmap(view.category_icon, color=color, size=36)
        )
        layout.addWidget(badge)

        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(2)
        name = QLabel(view.category_name)
        name.setObjectName("sectionTitle")
        detail = QLabel(
            view.description
            or ("Доход" if view.category_type == "income" else "Расход")
        )
        detail.setObjectName("pageDescription")
        col.addWidget(name)
        col.addWidget(detail)
        layout.addLayout(col, stretch=1)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(2)
        sign = "+" if view.category_type == "income" else "−"
        amount = QLabel(f"{sign}{format_money(view.amount)}")
        if view.category_type == "income":
            amount.setObjectName("amountIncome")
        else:
            amount.setObjectName("amountExpense")
            amount.setStyleSheet(f"color: {TEXT}; font-weight: 600;")
        amount.setAlignment(Qt.AlignmentFlag.AlignRight)
        when = QLabel(_friendly_date(view.date))
        when.setObjectName("pageDescription")
        when.setAlignment(Qt.AlignmentFlag.AlignRight)
        right.addWidget(amount)
        right.addWidget(when)
        layout.addLayout(right)
