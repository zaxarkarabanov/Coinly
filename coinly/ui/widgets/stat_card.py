"""KPI-карточка дашборда (surface + акцент + опциональная иконка)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class StatCard(QFrame):
    """Карточка метрики: заголовок, значение, подпись-тренд."""

    def __init__(
        self,
        title: str,
        accent: str = "neutral",
        parent: QWidget | None = None,
        *,
        icon: QIcon | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setProperty("accent", accent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(8)
        self._title = QLabel(title)
        self._title.setObjectName("statCardTitle")
        top.addWidget(self._title)
        top.addStretch()
        self._icon_label = QLabel()
        self._icon_label.setFixedSize(28, 28)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if icon is not None and not icon.isNull():
            self._icon_label.setPixmap(icon.pixmap(18, 18))
        top.addWidget(self._icon_label)
        layout.addLayout(top)

        self._value = QLabel("—")
        self._value.setObjectName("statCardValue")

        self._subtitle = QLabel("")
        self._subtitle.setObjectName("statCardSubtitle")

        layout.addWidget(self._value)
        layout.addWidget(self._subtitle)
        layout.addStretch()

    def set_icon(self, icon: QIcon) -> None:
        if not icon.isNull():
            self._icon_label.setPixmap(icon.pixmap(18, 18))

    def set_values(
        self,
        value: str,
        subtitle: str = "",
        *,
        trend: str | None = None,
    ) -> None:
        """trend: 'up' | 'down' | 'flat' | None — для цвета подписи."""
        self._value.setText(value)
        self._subtitle.setText(subtitle)
        self._subtitle.setProperty("trend", trend or "")
        self._subtitle.style().unpolish(self._subtitle)
        self._subtitle.style().polish(self._subtitle)
