"""Пути к ресурсам и БД: работают и из исходников, и из PyInstaller onefile."""

from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def project_root() -> Path:
    """Каталог рядом с программой: сюда кладётся coinly.db."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    # .../Tracker/coinly/paths.py → Tracker
    return Path(__file__).resolve().parent.parent


def package_root() -> Path:
    """Корень пакета coinly/ (в onefile — внутри _MEIPASS)."""
    if is_frozen():
        return Path(sys._MEIPASS) / "coinly"  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def resource_path(*parts: str) -> Path:
    """Файл из resources/ (qss, иконка)."""
    return package_root() / "resources" / Path(*parts)


def schema_path() -> Path:
    return package_root() / "db" / "schema.sql"


def default_db_path() -> Path:
    return project_root() / "coinly.db"
