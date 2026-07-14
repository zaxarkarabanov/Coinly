"""Мини-карточка цели с прогресс-баром."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from coinly.models.goal import Goal
from coinly.services.goal_service import goal_progress_percent
from coinly.ui.money import format_money


class GoalMiniCard(QFrame):
    """Компактный блок цели для Главной и списков."""

    def __init__(self, goal: Goal, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.goal = goal
        self.setObjectName("goalPreviewCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        percent = goal_progress_percent(goal)

        header = QHBoxLayout()
        name = QLabel(goal.name)
        name.setObjectName("sectionTitle")
        pct = QLabel(f"{percent:.0f}%")
        pct.setObjectName("accentLabel")
        header.addWidget(name)
        header.addStretch()
        header.addWidget(pct)
        layout.addLayout(header)

        amounts = QLabel(
            f"{format_money(goal.current_amount)} из {format_money(goal.target_amount)}"
        )
        amounts.setObjectName("pageDescription")
        layout.addWidget(amounts)

        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(int(percent))
        bar.setTextVisible(False)
        bar.setFixedHeight(6)
        layout.addWidget(bar)
