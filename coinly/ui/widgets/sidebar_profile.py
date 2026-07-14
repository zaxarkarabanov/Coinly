"""Профиль пользователя внизу сайдбара (без авторизации)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from coinly.ui.icons import initials_pixmap


def _round_pixmap(source: QPixmap, size: int) -> QPixmap:
    scaled = source.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    result = QPixmap(size, size)
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addEllipse(0, 0, size, size)
    painter.setClipPath(path)
    x = (scaled.width() - size) // 2
    y = (scaled.height() - size) // 2
    painter.drawPixmap(-x, -y, scaled)
    painter.end()
    return result


class SidebarProfile(QFrame):
    """Аватар + имя; клик открывает Настройки."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebarProfile")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setSpacing(10)

        self._avatar = QLabel()
        self._avatar.setFixedSize(36, 36)
        layout.addWidget(self._avatar)

        self._name = QLabel("Пользователь")
        self._name.setObjectName("sidebarProfileName")
        layout.addWidget(self._name, stretch=1)

        chevron = QLabel("›")
        chevron.setObjectName("sidebarProfileChevron")
        layout.addWidget(chevron)

        self.set_profile("Пользователь", None)

    def set_profile(self, display_name: str, avatar_path: str | None) -> None:
        name = display_name.strip() or "Пользователь"
        self._name.setText(name)
        path = Path(avatar_path) if avatar_path else None
        if path is not None and path.is_file():
            pm = QPixmap(str(path))
            if not pm.isNull():
                self._avatar.setPixmap(_round_pixmap(pm, 36))
                return
        self._avatar.setPixmap(initials_pixmap(name, 36))

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self.clicked.emit()
        super().mousePressEvent(event)
