"""Загрузка QSS-тем и палитры приложения."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from coinly.paths import resource_path
from coinly.ui.design_tokens import BG, BORDER, CARD, PRIMARY, TEXT, TEXT_MUTED


def load_theme_qss(theme: str) -> str:
    """Читает light.qss или dark.qss."""
    name = "dark.qss" if theme == "dark" else "light.qss"
    return resource_path(name).read_text(encoding="utf-8")


def build_theme_palette(theme: str) -> QPalette:
    """Палитра Fusion под тему — добивает то, что QSS не покрывает (графики, попапы)."""
    dark = theme == "dark"
    p = QPalette()

    if dark:
        window = QColor(BG)
        base = QColor(CARD)
        alt = QColor("#121214")
        text = QColor(TEXT)
        muted = QColor(TEXT_MUTED)
        button = QColor(CARD)
        highlight = QColor(PRIMARY)
        tooltip = QColor(BORDER)
    else:
        window = QColor("#f4f5f9")
        base = QColor("#ffffff")
        alt = QColor("#f0f1f6")
        text = QColor("#1a1d2e")
        muted = QColor("#6b7280")
        button = QColor("#ffffff")
        highlight = QColor(PRIMARY)
        tooltip = QColor("#ffffff")

    p.setColor(QPalette.ColorRole.Window, window)
    p.setColor(QPalette.ColorRole.WindowText, text)
    p.setColor(QPalette.ColorRole.Base, base)
    p.setColor(QPalette.ColorRole.AlternateBase, alt)
    p.setColor(QPalette.ColorRole.Text, text)
    p.setColor(QPalette.ColorRole.Button, button)
    p.setColor(QPalette.ColorRole.ButtonText, text)
    p.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    p.setColor(QPalette.ColorRole.Highlight, highlight)
    p.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    p.setColor(QPalette.ColorRole.Link, highlight)
    p.setColor(QPalette.ColorRole.ToolTipBase, tooltip)
    p.setColor(QPalette.ColorRole.ToolTipText, text)
    p.setColor(QPalette.ColorRole.PlaceholderText, muted)
    p.setColor(QPalette.ColorRole.Light, alt)
    p.setColor(QPalette.ColorRole.Midlight, alt)
    p.setColor(QPalette.ColorRole.Mid, muted)
    p.setColor(QPalette.ColorRole.Dark, muted)
    p.setColor(QPalette.ColorRole.Shadow, QColor("#000000"))
    return p


def apply_theme_to_app(app: QApplication, theme: str) -> str:
    """Ставит палитру + QSS на QApplication. Возвращает текст QSS."""
    qss = load_theme_qss(theme)
    app.setPalette(build_theme_palette(theme))
    app.setStyleSheet(qss)
    return qss
