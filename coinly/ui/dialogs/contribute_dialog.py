"""Диалог пополнения копилки цели."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QWidget,
)

from coinly.models.goal import Goal
from coinly.services.goal_service import goal_progress_percent
from coinly.ui.dialogs.base import add_dialog_buttons, apply_dialog_chrome
from coinly.ui.message import show_warning
from coinly.ui.money import format_money


class ContributeDialog(QDialog):
    """Форма: сколько положить в копилку выбранной цели."""

    def __init__(self, goal: Goal, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._goal = goal
        remaining = max(0.0, goal.target_amount - goal.current_amount)

        self.setWindowTitle("Пополнить копилку")
        card = apply_dialog_chrome(
            self,
            title=f"Копилка: {goal.name}",
            hint=(
                f"Сейчас {format_money(goal.current_amount)} из "
                f"{format_money(goal.target_amount)} "
                f"({goal_progress_percent(goal):.0f}%). "
                f"До цели осталось {format_money(remaining)}."
            ),
        )

        form = QFormLayout()
        form.setSpacing(10)

        self._amount = QDoubleSpinBox()
        self._amount.setRange(0.01, max(remaining, 0.01))
        self._amount.setDecimals(2)
        self._amount.setValue(min(1000.0, remaining) if remaining > 0 else 0.01)
        self._amount.setMinimumHeight(36)
        self._amount.setSuffix(" ₽")

        form.addRow("Сумма пополнения", self._amount)
        card.addLayout(form)

        if remaining <= 0:
            done = QLabel("Цель уже достигнута — пополнять некуда.")
            done.setObjectName("dialogHint")
            card.addWidget(done)
            self._amount.setEnabled(False)

        add_dialog_buttons(self, on_accept=self._on_accept)

    def _on_accept(self) -> None:
        if self._amount.value() <= 0:
            show_warning(self, "Введите сумму больше нуля.")
            return
        remaining = self._goal.target_amount - self._goal.current_amount
        if self._amount.value() > remaining + 1e-9:
            show_warning(
                self,
                f"Нельзя положить больше, чем осталось до цели "
                f"({format_money(remaining)}).",
            )
            return
        self.accept()

    def amount(self) -> float:
        return float(self._amount.value())
