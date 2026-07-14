"""Карточка-строка операции для полноэкранной ленты."""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from coinly.services.transaction_service import TransactionView
from coinly.ui.design_tokens import INCOME, PRIMARY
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


class TransactionRowCard(QFrame):
    """Особая строка: accent-полоска, badge, тип-pill, крупная сумма."""

    clicked = Signal(int)
    double_clicked = Signal(int)

    def __init__(self, view: TransactionView, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.view = view
        self.setObjectName("txRowCard")
        self.setProperty("kind", view.category_type)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_selected(False)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        accent = QFrame()
        accent.setObjectName("txRowAccent")
        accent.setFixedWidth(4)
        root.addWidget(accent)

        body = QHBoxLayout()
        body.setContentsMargins(14, 12, 16, 12)
        body.setSpacing(14)
        root.addLayout(body, stretch=1)

        color = view.category_color or (
            INCOME if view.category_type == "income" else PRIMARY
        )
        badge = QLabel()
        badge.setFixedSize(40, 40)
        badge.setPixmap(category_badge_pixmap(view.category_icon, color=color, size=40))
        body.addWidget(badge)

        mid = QVBoxLayout()
        mid.setContentsMargins(0, 0, 0, 0)
        mid.setSpacing(4)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        name = QLabel(view.category_name)
        name.setObjectName("sectionTitle")
        title_row.addWidget(name)
        pill = QLabel("Доход" if view.category_type == "income" else "Расход")
        pill.setObjectName("typePill")
        pill.setProperty("kind", view.category_type)
        pill.style().unpolish(pill)
        pill.style().polish(pill)
        title_row.addWidget(pill)
        title_row.addStretch()
        mid.addLayout(title_row)

        detail = QLabel(view.description or "Без описания")
        detail.setObjectName("pageDescription")
        mid.addWidget(detail)
        body.addLayout(mid, stretch=1)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(4)
        sign = "+" if view.category_type == "income" else "−"
        amount = QLabel(f"{sign}{format_money(view.amount)}")
        amount.setObjectName(
            "amountIncome" if view.category_type == "income" else "txRowAmount"
        )
        amount.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        when = QLabel(_friendly_date(view.date))
        when.setObjectName("pageDescription")
        when.setAlignment(Qt.AlignmentFlag.AlignRight)
        right.addWidget(amount)
        right.addWidget(when)
        body.addLayout(right)

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.view.id is not None:
            self.clicked.emit(self.view.id)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.view.id is not None:
            self.double_clicked.emit(self.view.id)
        super().mouseDoubleClickEvent(event)
