"""Шапка страницы: заголовок + действия справа."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget


class PageHeader(QWidget):
    """Строка: pageTitle слева, кнопки/виджеты справа."""

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("pageHeader")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self._title = QLabel(title)
        self._title.setObjectName("pageTitle")
        layout.addWidget(self._title)
        layout.addStretch()

        self._actions = QHBoxLayout()
        self._actions.setSpacing(8)
        layout.addLayout(self._actions)

    def add_action(self, widget: QWidget) -> None:
        """Добавляет виджет в правую группу действий."""
        widget.setCursor(Qt.CursorShape.PointingHandCursor)
        self._actions.addWidget(widget)

    def set_title(self, title: str) -> None:
        self._title.setText(title)
