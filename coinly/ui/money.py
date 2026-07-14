"""Форматирование сумм с учётом выбранной валюты."""

from __future__ import annotations

from coinly.services.settings_service import CURRENCY_SYMBOLS

_currency_code = "RUB"


def set_currency(code: str) -> None:
    """Обновляет текущую валюту для отображения в UI."""
    global _currency_code
    _currency_code = code if code in CURRENCY_SYMBOLS else "RUB"


def get_currency() -> str:
    return _currency_code


def format_money(value: float) -> str:
    """Например: 12 340.50 ₽"""
    symbol = CURRENCY_SYMBOLS.get(_currency_code, "₽")
    amount = f"{value:,.2f}".replace(",", " ")
    return f"{amount} {symbol}"
