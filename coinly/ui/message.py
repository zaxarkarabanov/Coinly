"""Единые message-диалоги Coinly (вместо кривых системных QMessageBox)."""

from __future__ import annotations

from enum import Enum

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


from coinly.ui.icons import message_badge_pixmap


class MessageKind(Enum):
    INFO = "info"
    WARNING = "warning"
    QUESTION = "question"
    SUCCESS = "success"


_COLORS = {
    MessageKind.INFO: "#7c3aed",
    MessageKind.WARNING: "#f59e0b",
    MessageKind.QUESTION: "#7c3aed",
    MessageKind.SUCCESS: "#2dd4bf",
}


class AppMessageDialog(QDialog):
    """Компактное окно сообщения в стиле приложения."""

    def __init__(
        self,
        parent: QWidget | None,
        *,
        title: str,
        text: str,
        kind: MessageKind,
        yes_no: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("messageDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(380)
        self.setMaximumWidth(520)

        app = QApplication.instance()
        if app is not None and app.styleSheet():
            self.setStyleSheet(app.styleSheet())

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(16)

        body = QHBoxLayout()
        body.setSpacing(14)
        body.setAlignment(Qt.AlignmentFlag.AlignTop)

        color = _COLORS[kind]
        icon = QLabel()
        icon.setFixedSize(36, 36)
        icon.setPixmap(message_badge_pixmap(kind.value, color, 36))
        body.addWidget(icon, alignment=Qt.AlignmentFlag.AlignTop)

        text_col = QVBoxLayout()
        text_col.setSpacing(6)
        text_col.setContentsMargins(0, 4, 0, 0)

        title_lbl = QLabel(title)
        title_lbl.setObjectName("messageTitle")
        text_col.addWidget(title_lbl)

        msg = QLabel(text)
        msg.setObjectName("messageText")
        msg.setWordWrap(True)
        msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        text_col.addWidget(msg)
        body.addLayout(text_col, stretch=1)
        root.addLayout(body)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        buttons.addStretch(1)

        if yes_no:
            cancel = QPushButton("Отмена")
            cancel.setCursor(Qt.CursorShape.PointingHandCursor)
            cancel.setMinimumWidth(96)
            cancel.clicked.connect(self.reject)
            buttons.addWidget(cancel)

            ok = QPushButton("Да")
            ok.setObjectName("primaryButton")
            ok.setCursor(Qt.CursorShape.PointingHandCursor)
            ok.setMinimumWidth(96)
            ok.setDefault(True)
            ok.clicked.connect(self.accept)
            buttons.addWidget(ok)
        else:
            ok = QPushButton("OK")
            ok.setObjectName("primaryButton")
            ok.setCursor(Qt.CursorShape.PointingHandCursor)
            ok.setMinimumWidth(96)
            ok.setDefault(True)
            ok.clicked.connect(self.accept)
            buttons.addWidget(ok)

        root.addLayout(buttons)


def show_info(parent: QWidget | None, text: str, title: str = "Coinly") -> None:
    AppMessageDialog(
        parent, title=title, text=text, kind=MessageKind.INFO
    ).exec()


def show_warning(parent: QWidget | None, text: str, title: str = "Coinly") -> None:
    AppMessageDialog(
        parent, title=title, text=text, kind=MessageKind.WARNING
    ).exec()


def show_success(parent: QWidget | None, text: str, title: str = "Coinly") -> None:
    AppMessageDialog(
        parent, title=title, text=text, kind=MessageKind.SUCCESS
    ).exec()


def ask_yes_no(parent: QWidget | None, text: str, title: str = "Coinly") -> bool:
    dialog = AppMessageDialog(
        parent, title=title, text=text, kind=MessageKind.QUESTION, yes_no=True
    )
    return dialog.exec() == QDialog.DialogCode.Accepted
