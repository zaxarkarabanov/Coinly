"""Уникальные SVG-иконки Coinly из resources/icons."""

from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from coinly.paths import resource_path
from coinly.ui.design_tokens import PRIMARY

# Ключ навигации → файл
NAV_FILES: dict[str, str] = {
    "home": "nav/home.svg",
    "ops": "nav/ops.svg",
    "analytics": "nav/analytics.svg",
    "goals": "nav/goals.svg",
    "categories": "nav/categories.svg",
    "settings": "nav/settings.svg",
}

CATEGORY_FILES: dict[str, str] = {
    "wallet": "category/wallet.svg",
    "cash": "category/wallet.svg",
    "cart": "category/cart.svg",
    "bus": "category/bus.svg",
    "fun": "category/fun.svg",
    "home": "category/home.svg",
    "food": "category/food.svg",
    "health": "category/health.svg",
    "gift": "category/gift.svg",
    "work": "category/work.svg",
    "travel": "category/travel.svg",
    "education": "category/education.svg",
    "other": "category/other.svg",
}

STAT_FILES: dict[str, str] = {
    "balance": "stat/balance.svg",
    "income": "stat/income.svg",
    "expense": "stat/expense.svg",
    "goals": "stat/goals.svg",
}

MESSAGE_FILES: dict[str, str] = {
    "info": "message/info.svg",
    "warning": "message/warning.svg",
    "question": "message/question.svg",
    "success": "message/success.svg",
}


@lru_cache(maxsize=256)
def _load_svg_text(rel: str) -> str:
    path = resource_path("icons", *rel.replace("\\", "/").split("/"))
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def _render_svg(rel: str, color: str, size: int) -> QPixmap:
    """Рендер SVG с подстановкой фирменного цвета."""
    raw = _load_svg_text(rel)
    if not raw:
        return QPixmap()

    colored = raw.replace("#ICONCOLOR", color)
    renderer = QSvgRenderer(QByteArray(colored.encode("utf-8")))
    if not renderer.isValid():
        return QPixmap()

    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QPixmap.fromImage(image)


def _icon_from_svg(rel: str, color: str, size: int = 22) -> QIcon:
    pm = _render_svg(rel, color, size)
    if pm.isNull():
        return QIcon()
    icon = QIcon()
    icon.addPixmap(pm)
    # чуть крупнее для HiDPI
    pm2 = _render_svg(rel, color, size * 2)
    if not pm2.isNull():
        icon.addPixmap(pm2)
    return icon


def nav_icon(key: str, *, color: str = "#a8adc2") -> QIcon:
    """Иконка пункта сайдбара."""
    rel = NAV_FILES.get(key, NAV_FILES["home"])
    return _icon_from_svg(rel, color, 20)


def brand_logo_pixmap(size: int = 28) -> QPixmap:
    """Логотип Coinly: фиолетовый квадрат со столбиками."""
    pm = _render_svg("logo.svg", PRIMARY, size)
    if not pm.isNull():
        return pm
    # fallback — простой квадрат
    fallback = QPixmap(size, size)
    fallback.fill(Qt.GlobalColor.transparent)
    painter = QPainter(fallback)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(PRIMARY))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(0, 0, size, size, max(6, size // 5), max(6, size // 5))
    painter.end()
    return fallback


def category_icon(key: str | None, color: str = PRIMARY) -> QIcon:
    """Иконка категории заданного цвета."""
    rel = CATEGORY_FILES.get(key or "other", CATEGORY_FILES["other"])
    return _icon_from_svg(rel, color, 18)


def category_badge_pixmap(
    key: str | None,
    color: str = PRIMARY,
    size: int = 36,
) -> QPixmap:
    """Круглый badge с уникальной иконкой категории."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    bg = QColor(color)
    bg.setAlpha(42)
    painter.setBrush(bg)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(0, 0, size, size)
    painter.end()

    icon_size = max(14, int(size * 0.48))
    overlay = _render_svg(
        CATEGORY_FILES.get(key or "other", CATEGORY_FILES["other"]),
        color,
        icon_size,
    )
    if not overlay.isNull():
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        x = (size - overlay.width()) // 2
        y = (size - overlay.height()) // 2
        painter.drawPixmap(x, y, overlay)
        painter.end()
    return pm


def stat_icon(kind: str, color: str = PRIMARY) -> QIcon:
    rel = STAT_FILES.get(kind, STAT_FILES["balance"])
    return _icon_from_svg(rel, color, 18)


def message_badge_pixmap(kind: str, color: str, size: int = 36) -> QPixmap:
    """Круглый badge для message-диалогов."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    bg = QColor(color)
    bg.setAlpha(42)
    painter.setBrush(bg)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(0, 0, size, size)
    painter.end()

    icon_size = max(14, int(size * 0.55))
    overlay = _render_svg(
        MESSAGE_FILES.get(kind, MESSAGE_FILES["info"]),
        color,
        icon_size,
    )
    if not overlay.isNull():
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        x = (size - overlay.width()) // 2
        y = (size - overlay.height()) // 2
        painter.drawPixmap(x, y, overlay)
        painter.end()
    return pm


def initials_pixmap(name: str, size: int = 36, color: str = PRIMARY) -> QPixmap:
    """Круглый аватар с инициалами."""
    from PySide6.QtGui import QFont

    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(color))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(0, 0, size, size)

    parts = [p for p in name.strip().split() if p]
    if not parts:
        text = "?"
    elif len(parts) == 1:
        text = parts[0][:2].upper()
    else:
        text = (parts[0][0] + parts[1][0]).upper()

    painter.setPen(QColor("#ffffff"))
    font = QFont()
    font.setPixelSize(max(10, size // 3))
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, text)
    painter.end()
    return pm


def clear_icon_cache() -> None:
    """Сброс кэша SVG (после смены темы не требуется — цвет передаётся явно)."""
    _load_svg_text.cache_clear()
