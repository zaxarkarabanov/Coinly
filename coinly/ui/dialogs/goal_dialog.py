"""Диалог добавления и редактирования цели накоплений."""

from __future__ import annotations

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QWidget,
)

from coinly.models.goal import Goal
from coinly.ui.dialogs.base import add_dialog_buttons, apply_dialog_chrome
from coinly.ui.message import show_warning


class GoalDialog(QDialog):
    """Форма: название, целевая/текущая сумма, дедлайн."""

    def __init__(
        self,
        parent: QWidget | None = None,
        goal: Goal | None = None,
    ) -> None:
        super().__init__(parent)
        is_edit = goal is not None
        self.setWindowTitle("Редактировать цель" if is_edit else "Новая цель")

        card = apply_dialog_chrome(
            self,
            title=self.windowTitle(),
            hint="Следите за прогрессом накоплений и сроком достижения цели.",
        )

        form = QFormLayout()
        form.setSpacing(10)
        form.setHorizontalSpacing(16)

        self._name = QLineEdit()
        self._name.setPlaceholderText("Например: Отпуск")
        self._name.setMinimumHeight(36)

        self._target = QDoubleSpinBox()
        self._target.setRange(0.01, 1_000_000_000)
        self._target.setDecimals(2)
        self._target.setValue(10000)
        self._target.setMinimumHeight(36)

        self._current = QDoubleSpinBox()
        self._current.setRange(0, 1_000_000_000)
        self._current.setDecimals(2)
        self._current.setValue(0)
        self._current.setMinimumHeight(36)

        self._has_deadline = QCheckBox("Указать срок")
        self._deadline = QDateEdit()
        self._deadline.setCalendarPopup(True)
        self._deadline.setDisplayFormat("dd.MM.yyyy")
        self._deadline.setDate(QDate.currentDate().addMonths(6))
        self._deadline.setEnabled(False)
        self._deadline.setMinimumHeight(36)
        self._has_deadline.toggled.connect(self._deadline.setEnabled)

        form.addRow("Название", self._name)
        form.addRow("Целевая сумма", self._target)
        form.addRow("Уже накоплено", self._current)
        form.addRow(self._has_deadline, self._deadline)
        card.addLayout(form)

        add_dialog_buttons(self, on_accept=self._on_accept)

        if goal is not None:
            self._fill(goal)

    def _fill(self, goal: Goal) -> None:
        self._name.setText(goal.name)
        self._target.setValue(goal.target_amount)
        self._current.setValue(goal.current_amount)
        if goal.deadline:
            parts = goal.deadline.split("-")
            if len(parts) == 3:
                self._has_deadline.setChecked(True)
                self._deadline.setDate(
                    QDate(int(parts[0]), int(parts[1]), int(parts[2]))
                )

    def _on_accept(self) -> None:
        if not self._name.text().strip():
            show_warning(self, "Введите название цели.")
            return
        if self._current.value() > self._target.value():
            show_warning(
                self, "Накопленная сумма не может быть больше целевой."
            )
            return
        self.accept()

    def result_data(self) -> tuple[str, float, float, str | None]:
        """Возвращает (name, target, current, deadline)."""
        deadline = (
            self._deadline.date().toString("yyyy-MM-dd")
            if self._has_deadline.isChecked()
            else None
        )
        return (
            self._name.text().strip(),
            float(self._target.value()),
            float(self._current.value()),
            deadline,
        )
