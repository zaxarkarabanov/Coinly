"""Общие хелперы оформления модальных окон."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from coinly.ui.design_tokens import PRIMARY
from coinly.ui.theme_state import is_dark_theme


def apply_dialog_chrome(dialog: QDialog, *, title: str, hint: str | None = None) -> QVBoxLayout:
    """Единый каркас диалога: отступы, заголовок, карточка формы.

    Возвращает layout внутри dialogCard, куда кладётся форма.
    """
    app = QApplication.instance()
    if app is not None and app.styleSheet():
        dialog.setStyleSheet(app.styleSheet())

    dialog.setMinimumWidth(420)
    root = QVBoxLayout(dialog)
    root.setContentsMargins(20, 20, 20, 16)
    root.setSpacing(14)

    title_lbl = QLabel(title)
    title_lbl.setObjectName("dialogTitle")
    root.addWidget(title_lbl)

    if hint:
        hint_lbl = QLabel(hint)
        hint_lbl.setObjectName("dialogHint")
        hint_lbl.setWordWrap(True)
        root.addWidget(hint_lbl)

    card = QFrame()
    card.setObjectName("dialogCard")
    card_layout = QVBoxLayout(card)
    card_layout.setContentsMargins(16, 16, 16, 16)
    card_layout.setSpacing(12)
    root.addWidget(card)
    return card_layout


def add_dialog_buttons(
    dialog: QDialog,
    *,
    on_accept,
    on_reject=None,
) -> QDialogButtonBox:
    """Сохранить (primary) + Отмена внизу диалога."""
    root = dialog.layout()
    assert isinstance(root, QVBoxLayout)

    box = QDialogButtonBox()
    save = box.addButton("Сохранить", QDialogButtonBox.ButtonRole.AcceptRole)
    cancel = box.addButton("Отмена", QDialogButtonBox.ButtonRole.RejectRole)
    save.setObjectName("primaryButton")
    save.setDefault(True)
    save.setAutoDefault(True)
    box.accepted.connect(on_accept)
    box.rejected.connect(on_reject or dialog.reject)

    row = QHBoxLayout()
    row.addStretch(1)
    row.addWidget(box)
    root.addLayout(row)
    return box


def style_color_swatch(btn: QPushButton, hex_color: str) -> None:
    """Своatch цвета: фон + рамка (inline, т.к. свой stylesheet перекрывает QSS)."""
    btn.setObjectName("colorSwatch")
    border = "#3f3f46" if is_dark_theme() else "#d8dce8"
    btn.setStyleSheet(
        f"QPushButton#colorSwatch {{"
        f" background-color: {hex_color};"
        f" border: 2px solid {border};"
        f" border-radius: 6px;"
        f" padding: 0;"
        f"}}"
        f"QPushButton#colorSwatch:hover {{ border-color: {PRIMARY}; }}"
    )
