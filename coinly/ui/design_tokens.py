"""Дизайн-токены Coinly.

Source of truth для цветов и размеров. QSS хранит литералы hex
(Qt не поддерживает CSS variables) — синхронизируйте dark.qss / light.qss
с этими значениями.
"""

from __future__ import annotations

# --- Accent (референс FinanceTracker) ---
PRIMARY = "#7c3aed"
PRIMARY_HOVER = "#6d28d9"
PRIMARY_SOFT = "#a78bfa"
PRIMARY_MUTED = "rgba(124, 58, 237, 0.15)"

# --- Surfaces (dark) ---
BG = "#0f1117"
SIDEBAR = "#0d0f16"
CARD = "#1a1d27"
CARD_ELEVATED = "#22263a"
BORDER = "#27272a"
BORDER_STRONG = "#3f3f46"

# --- Text ---
TEXT = "#e8eaf2"
TEXT_MUTED = "#8b90a5"
TEXT_NAV = "#a8adc2"

# --- Semantic ---
INCOME = "#2dd4bf"
INCOME_BRIGHT = "#34d399"
EXPENSE = "#f87171"

# --- Layout ---
RADIUS_CARD = 12
RADIUS_BTN = 10
SIDEBAR_WIDTH = 228
WINDOW_DEFAULT = (1280, 800)
WINDOW_MIN = (980, 620)
