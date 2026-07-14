"""Диалог добавления и редактирования транзакции."""

from __future__ import annotations

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QWidget,
)

from coinly.models.category import Category
from coinly.models.transaction import Transaction
from coinly.ui.dialogs.base import add_dialog_buttons, apply_dialog_chrome
from coinly.ui.message import show_warning


class TransactionDialog(QDialog):
    """Форма: дата, категория, сумма, описание."""

    def __init__(
        self,
        categories: list[Category],
        parent: QWidget | None = None,
        transaction: Transaction | None = None,
    ) -> None:
        super().__init__(parent)
        self._categories = [c for c in categories if c.id is not None]
        self._transaction = transaction

        is_edit = transaction is not None
        self.setWindowTitle("Редактировать операцию" if is_edit else "Новая операция")

        card = apply_dialog_chrome(
            self,
            title=self.windowTitle(),
            hint="Укажите дату, категорию и сумму операции.",
        )

        form = QFormLayout()
        form.setSpacing(10)
        form.setHorizontalSpacing(16)

        self._date = QDateEdit()
        self._date.setCalendarPopup(True)
        self._date.setDisplayFormat("dd.MM.yyyy")
        self._date.setMinimumDate(QDate(2000, 1, 1))
        self._date.setMaximumDate(QDate(2100, 12, 31))
        self._date.setDate(QDate.currentDate())

        self._category = QComboBox()
        self._category.setMinimumHeight(36)
        for cat in self._categories:
            type_label = "доход" if cat.type == "income" else "расход"
            self._category.addItem(f"{cat.name} ({type_label})", cat.id)

        self._amount = QDoubleSpinBox()
        self._amount.setRange(0.01, 1_000_000_000)
        self._amount.setDecimals(2)
        self._amount.setValue(0.01)
        self._amount.setMinimumHeight(36)

        self._description = QLineEdit()
        self._description.setPlaceholderText("Необязательно")
        self._description.setMinimumHeight(36)

        form.addRow("Дата", self._date)
        form.addRow("Категория", self._category)
        form.addRow("Сумма", self._amount)
        form.addRow("Описание", self._description)
        card.addLayout(form)

        add_dialog_buttons(self, on_accept=self._on_accept)

        if transaction is not None:
            self._fill(transaction)

    def _fill(self, tx: Transaction) -> None:
        parts = tx.date.split("-")
        if len(parts) == 3:
            self._date.setDate(QDate(int(parts[0]), int(parts[1]), int(parts[2])))
        index = self._category.findData(tx.category_id)
        if index >= 0:
            self._category.setCurrentIndex(index)
        self._amount.setValue(tx.amount)
        self._description.setText(tx.description or "")

    def _on_accept(self) -> None:
        if self._category.currentData() is None:
            show_warning(self, "Выберите категорию.")
            return
        if self._amount.value() <= 0:
            show_warning(self, "Сумма должна быть больше нуля.")
            return
        self.accept()

    def result_data(self) -> tuple[int, float, str, str | None]:
        """Возвращает (category_id, amount, date, description)."""
        category_id = int(self._category.currentData())
        amount = float(self._amount.value())
        date = self._date.date().toString("yyyy-MM-dd")
        text = self._description.text().strip()
        return category_id, amount, date, text or None
