"""Подключение шрифтов приложения."""

from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase

from coinly.paths import resource_path

# Семейства по приоритету (Inter/Manrope если есть файлы, иначе системные)
_PREFERRED = ("Inter", "Manrope", "Segoe UI", "Arial")


def load_app_font(point_size: int = 10) -> QFont:
    """Регистрирует TTF из resources/fonts и возвращает QFont."""
    fonts_dir = resource_path("fonts")
    if fonts_dir.is_dir():
        for path in sorted(fonts_dir.glob("*.ttf")) + sorted(fonts_dir.glob("*.otf")):
            QFontDatabase.addApplicationFont(str(path))

    families = set(QFontDatabase.families())
    for name in _PREFERRED:
        if name in families:
            return QFont(name, point_size)
    return QFont("Segoe UI", point_size)
