"""Сервис настроек: тема, валюта, профиль (key/value в settings)."""

from __future__ import annotations

import sqlite3

from coinly.repositories.settings_repository import SettingsRepository

KEY_THEME = "theme"
KEY_CURRENCY = "currency"
KEY_DISPLAY_NAME = "display_name"
KEY_AVATAR_PATH = "avatar_path"

THEMES = ("light", "dark")
CURRENCIES = ("RUB", "BYN", "USD", "EUR", "KZT")
CURRENCY_SYMBOLS = {
    "RUB": "₽",
    # Официальный знак 2026 (Б с чертой); U+20C5 ещё не в шрифтах — аппроксимация
    "BYN": "Б\u0336",
    "USD": "$",
    "EUR": "€",
    "KZT": "₸",
}

_DEFAULTS = {
    KEY_THEME: "dark",
    KEY_CURRENCY: "RUB",
    KEY_DISPLAY_NAME: "Алексей",
    KEY_AVATAR_PATH: "",
}


class SettingsService:
    """Чтение/запись настроек приложения."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._repo = SettingsRepository(conn)

    def ensure_defaults(self) -> None:
        """Создаёт ключи настроек, если их ещё нет."""
        for key, value in _DEFAULTS.items():
            if self._repo.get(key) is None:
                self._repo.create(key, value)

    def get_theme(self) -> str:
        value = self._repo.get(KEY_THEME) or _DEFAULTS[KEY_THEME]
        return value if value in THEMES else _DEFAULTS[KEY_THEME]

    def set_theme(self, theme: str) -> None:
        if theme not in THEMES:
            raise ValueError("Тема должна быть light или dark")
        self._set(KEY_THEME, theme)

    def get_currency(self) -> str:
        value = self._repo.get(KEY_CURRENCY) or _DEFAULTS[KEY_CURRENCY]
        return value if value in CURRENCIES else _DEFAULTS[KEY_CURRENCY]

    def set_currency(self, currency: str) -> None:
        if currency not in CURRENCIES:
            raise ValueError(f"Неподдерживаемая валюта: {currency}")
        self._set(KEY_CURRENCY, currency)

    def currency_symbol(self) -> str:
        return CURRENCY_SYMBOLS.get(self.get_currency(), "₽")

    def get_display_name(self) -> str:
        value = self._repo.get(KEY_DISPLAY_NAME)
        if value is None or not value.strip():
            return _DEFAULTS[KEY_DISPLAY_NAME]
        return value.strip()

    def set_display_name(self, name: str) -> None:
        cleaned = name.strip() or _DEFAULTS[KEY_DISPLAY_NAME]
        self._set(KEY_DISPLAY_NAME, cleaned)

    def get_avatar_path(self) -> str:
        return self._repo.get(KEY_AVATAR_PATH) or ""

    def set_avatar_path(self, path: str) -> None:
        self._set(KEY_AVATAR_PATH, path.strip())

    def _set(self, key: str, value: str) -> None:
        if self._repo.get(key) is None:
            self._repo.create(key, value)
        else:
            self._repo.update(key, value)
