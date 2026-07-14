"""Диалог добавления и редактирования категории."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QWidget,
)

from coinly.models.category import Category
from coinly.ui.category_options import CATEGORY_COLORS, CATEGORY_ICONS
from coinly.ui.dialogs.base import (
    add_dialog_buttons,
    apply_dialog_chrome,
    style_color_swatch,
)
from coinly.ui.icons import category_icon
from coinly.ui.message import show_warning


class CategoryDialog(QDialog):
    """Форма: название, тип, цвет, иконка."""

    def __init__(
        self,
        parent: QWidget | None = None,
        category: Category | None = None,
    ) -> None:
        super().__init__(parent)
        self._category = category
        self._selected_color = (
            category.color if category and category.color else CATEGORY_COLORS[0]
        )

        is_edit = category is not None
        self.setWindowTitle("Редактировать категорию" if is_edit else "Новая категория")

        card = apply_dialog_chrome(
            self,
            title=self.windowTitle(),
            hint="Цвет и иконка помогают быстро узнавать категорию в списках.",
        )

        form = QFormLayout()
        form.setSpacing(10)
        form.setHorizontalSpacing(16)

        self._name = QLineEdit()
        self._name.setPlaceholderText("Например: Продукты")
        self._name.setMinimumHeight(36)

        self._type = QComboBox()
        self._type.setMinimumHeight(36)
        self._type.addItem("Доход", "income")
        self._type.addItem("Расход", "expense")

        self._icon = QComboBox()
        self._icon.setMinimumHeight(36)
        self._icon.setIconSize(QSize(18, 18))
        for key, label in CATEGORY_ICONS:
            self._icon.addItem(category_icon(key), f"  {label}", key)

        color_row = QHBoxLayout()
        color_row.setSpacing(6)
        self._color_btn = QPushButton()
        self._color_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._color_btn.setFixedHeight(32)
        self._color_btn.setMinimumWidth(96)
        self._color_btn.clicked.connect(self._pick_color)
        self._apply_color_button()

        for hex_color in CATEGORY_COLORS:
            swatch = QPushButton()
            swatch.setFixedSize(26, 26)
            swatch.setCursor(Qt.CursorShape.PointingHandCursor)
            style_color_swatch(swatch, hex_color)
            swatch.clicked.connect(
                lambda checked=False, c=hex_color: self._set_color(c)
            )
            color_row.addWidget(swatch)
        color_row.addWidget(self._color_btn, stretch=1)

        form.addRow("Название", self._name)
        form.addRow("Тип", self._type)
        form.addRow("Иконка", self._icon)
        form.addRow("Цвет", color_row)
        card.addLayout(form)

        add_dialog_buttons(self, on_accept=self._on_accept)

        if category is not None:
            self._fill(category)

    def _fill(self, category: Category) -> None:
        self._name.setText(category.name)
        type_index = self._type.findData(category.type)
        if type_index >= 0:
            self._type.setCurrentIndex(type_index)
        icon_key = category.icon or "other"
        icon_index = self._icon.findData(icon_key)
        if icon_index >= 0:
            self._icon.setCurrentIndex(icon_index)
        else:
            self._icon.addItem(icon_key, icon_key)
            self._icon.setCurrentIndex(self._icon.count() - 1)
        if category.color:
            self._selected_color = category.color
            self._apply_color_button()

    def _set_color(self, hex_color: str) -> None:
        self._selected_color = hex_color
        self._apply_color_button()

    def _pick_color(self) -> None:
        initial = QColor(self._selected_color)
        chosen = QColorDialog.getColor(initial, self, "Цвет категории")
        if chosen.isValid():
            self._selected_color = chosen.name()
            self._apply_color_button()

    def _apply_color_button(self) -> None:
        self._color_btn.setText(self._selected_color)
        self._color_btn.setObjectName("primaryButton")
        # Цвет фона поверх primary — только фон/текст, радиус из QSS
        self._color_btn.setStyleSheet(
            f"QPushButton#primaryButton {{"
            f" background-color: {self._selected_color};"
            f" border: none; color: #ffffff; font-weight: 600;"
            f"}}"
        )

    def _on_accept(self) -> None:
        if not self._name.text().strip():
            show_warning(self, "Введите название категории.")
            return
        self.accept()

    def result_data(self) -> tuple[str, str, str, str]:
        """Возвращает (name, type, color, icon)."""
        return (
            self._name.text().strip(),
            str(self._type.currentData()),
            self._selected_color,
            str(self._icon.currentData()),
        )
