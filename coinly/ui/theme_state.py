"""Текущая тема UI (для графиков и карточек)."""

from __future__ import annotations

_theme = "light"


def set_theme(theme: str) -> None:
    global _theme
    _theme = theme if theme in ("light", "dark") else "light"


def get_theme() -> str:
    return _theme


def is_dark_theme() -> bool:
    return _theme == "dark"
