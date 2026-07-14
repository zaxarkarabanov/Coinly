"""Панель с заголовком и областью для графика/контента."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)


class ChartPanel(QFrame):
    """Карточка-обёртка: заголовок, опциональные действия, контент."""

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("chartPanel")

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(8)
        self._title = QLabel(title)
        self._title.setObjectName("sectionTitle")
        header.addWidget(self._title)
        header.addStretch()

        self._header_actions = QHBoxLayout()
        self._header_actions.setSpacing(6)
        header.addLayout(self._header_actions)
        root.addLayout(header)

        self._body = QVBoxLayout()
        self._body.setContentsMargins(0, 0, 0, 0)
        self._body.setSpacing(8)
        root.addLayout(self._body, stretch=1)

    def add_header_widget(self, widget: QWidget) -> None:
        self._header_actions.addWidget(widget)

    def set_body_widget(self, widget: QWidget) -> None:
        """Заменяет содержимое панели одним виджетом."""
        while self._body.count():
            item = self._body.takeAt(0)
            old = item.widget()
            if old is not None:
                old.deleteLater()
        self._body.addWidget(widget, stretch=1)

    def body_layout(self) -> QVBoxLayout:
        return self._body
