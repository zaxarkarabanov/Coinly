"""Главное окно: сайдбар навигации + область контента (QStackedWidget)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from coinly.paths import resource_path
from coinly.services.analytics_service import AnalyticsService
from coinly.services.category_service import CategoryService
from coinly.services.csv_service import CsvService
from coinly.services.goal_service import GoalService
from coinly.services.settings_service import SettingsService
from coinly.services.transaction_service import TransactionService
from coinly.ui.design_tokens import SIDEBAR_WIDTH, WINDOW_DEFAULT, WINDOW_MIN
from coinly.ui.icons import brand_logo_pixmap, nav_icon
from coinly.ui.money import set_currency
from coinly.ui.pages import (
    AnalyticsPage,
    CategoriesPage,
    GoalsPage,
    HomePage,
    SettingsPage,
    TransactionsPage,
)
from coinly.ui.theme import apply_theme_to_app
from coinly.ui.theme_state import set_theme
from coinly.ui.widgets.sidebar_profile import SidebarProfile

_NAV = [
    ("Главная", "home"),
    ("Операции", "ops"),
    ("Аналитика", "analytics"),
    ("Цели", "goals"),
    ("Категории", "categories"),
    ("Настройки", "settings"),
]


class MainWindow(QMainWindow):
    """Оболочка приложения: слева меню, справа текущий экран."""

    def __init__(
        self,
        transaction_service: TransactionService,
        category_service: CategoryService,
        goal_service: GoalService,
        analytics_service: AnalyticsService,
        settings_service: SettingsService,
        csv_service: CsvService,
    ) -> None:
        super().__init__()
        self._tx_service = transaction_service
        self._cat_service = category_service
        self._goal_service = goal_service
        self._analytics = analytics_service
        self._settings = settings_service
        self._csv = csv_service

        self.setWindowTitle("Coinly — финансы под контролем")
        self.resize(*WINDOW_DEFAULT)
        self.setMinimumSize(*WINDOW_MIN)

        icon_file = resource_path("app.ico")
        if icon_file.exists():
            self.setWindowIcon(QIcon(str(icon_file)))

        central = QWidget()
        central.setObjectName("centralRoot")
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_sidebar())
        root.addWidget(self._build_content(), stretch=1)

        set_currency(self._settings.get_currency())
        set_theme(self._settings.get_theme())
        self.apply_theme(self._settings.get_theme())
        self.refresh_profile()

        self._nav_group.button(0).setChecked(True)
        self._stack.setCurrentIndex(0)
        self._refresh_nav_icons()

    def navigate_to(self, index: int) -> None:
        """Переключает экран и подсвечивает пункт сайдбара."""
        if 0 <= index < self._stack.count():
            self._stack.setCurrentIndex(index)
            btn = self._nav_group.button(index)
            if btn is not None:
                btn.setChecked(True)
            self._refresh_nav_icons()

    def _refresh_nav_icons(self) -> None:
        """Активный пункт — светлая иконка, остальные — приглушённые."""
        for index, (_title, icon_key) in enumerate(_NAV):
            btn = self._nav_group.button(index)
            if btn is None:
                continue
            color = "#ffffff" if btn.isChecked() else "#a8adc2"
            btn.setIcon(nav_icon(icon_key, color=color))

    def apply_theme(self, theme: str) -> None:
        """Применяет light/dark: палитра + QSS ко всему приложению."""
        set_theme(theme)
        app = QApplication.instance()
        if app is not None:
            qss = apply_theme_to_app(app, theme)
        else:
            from coinly.ui.theme import load_theme_qss

            qss = load_theme_qss(theme)
        self.setStyleSheet(qss)
        self._refresh_data_pages()

    def toggle_theme(self) -> None:
        """Светлая ↔ тёмная; сохраняет в settings."""
        current = self._settings.get_theme()
        new_theme = "light" if current == "dark" else "dark"
        self._settings.set_theme(new_theme)
        self.apply_theme(new_theme)

    def refresh_profile(self) -> None:
        self._profile.set_profile(
            self._settings.get_display_name(),
            self._settings.get_avatar_path() or None,
        )

    def _refresh_data_pages(self) -> None:
        self._home_page.refresh()
        self._transactions_page.refresh()
        self._analytics_page.refresh()
        self._goals_page.refresh()
        self._categories_page.refresh()
        self.refresh_profile()

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(SIDEBAR_WIDTH)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 24, 16, 24)
        layout.setSpacing(8)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(brand_logo_pixmap(28))
        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        brand = QLabel("Coinly")
        brand.setObjectName("brandTitle")
        tagline = QLabel("финансы под контролем")
        tagline.setObjectName("brandTagline")
        brand_col.addWidget(brand)
        brand_col.addWidget(tagline)
        brand_row.addWidget(logo)
        brand_row.addLayout(brand_col)
        layout.addLayout(brand_row)
        layout.addSpacing(20)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)

        for index, (title, icon_key) in enumerate(_NAV):
            btn = QPushButton(f"  {title}")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setIcon(nav_icon(icon_key))
            self._nav_group.addButton(btn, index)
            layout.addWidget(btn)

        layout.addStretch()

        self._profile = SidebarProfile()
        self._profile.clicked.connect(lambda: self.navigate_to(5))
        layout.addWidget(self._profile)

        self._nav_group.idClicked.connect(self.navigate_to)
        return sidebar

    def _build_content(self) -> QWidget:
        content = QWidget()
        content.setObjectName("contentArea")

        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)

        self._home_page = HomePage(
            self._tx_service,
            self._goal_service,
            self._analytics,
            self._cat_service,
            self._settings,
        )
        self._home_page.navigate_requested.connect(self.navigate_to)
        self._home_page.theme_toggle_requested.connect(self.toggle_theme)
        self._home_page.data_changed.connect(self._refresh_data_pages)

        self._transactions_page = TransactionsPage(
            self._tx_service, self._cat_service
        )
        self._analytics_page = AnalyticsPage(self._analytics)
        self._goals_page = GoalsPage(self._goal_service)
        self._categories_page = CategoriesPage(self._cat_service)
        self._settings_page = SettingsPage(self._settings, self._csv)
        self._settings_page.theme_changed.connect(self.apply_theme)
        self._settings_page.currency_changed.connect(self._on_currency_changed)
        self._settings_page.data_changed.connect(self._refresh_data_pages)
        self._settings_page.profile_changed.connect(self.refresh_profile)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._home_page)
        self._stack.addWidget(self._transactions_page)
        self._stack.addWidget(self._analytics_page)
        self._stack.addWidget(self._goals_page)
        self._stack.addWidget(self._categories_page)
        self._stack.addWidget(self._settings_page)

        layout.addWidget(self._stack)
        return content

    def _on_currency_changed(self, currency: str) -> None:
        set_currency(currency)
        self._refresh_data_pages()
