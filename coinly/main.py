"""Точка входа приложения «Coinly»."""

from __future__ import annotations

import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from coinly.db.database import get_connection
from coinly.paths import resource_path
from coinly.services.analytics_service import AnalyticsService
from coinly.services.category_service import CategoryService
from coinly.services.csv_service import CsvService
from coinly.services.goal_service import GoalService
from coinly.services.settings_service import SettingsService
from coinly.services.transaction_service import TransactionService
from coinly.ui.fonts import load_app_font
from coinly.ui.main_window import MainWindow
from coinly.ui.money import set_currency


def main() -> None:
    """Открывает соединение с БД, создаёт сервисы и главное окно."""
    conn = get_connection()

    category_service = CategoryService(conn)
    category_service.ensure_defaults()

    settings_service = SettingsService(conn)
    settings_service.ensure_defaults()
    set_currency(settings_service.get_currency())

    transaction_service = TransactionService(conn)
    goal_service = GoalService(conn)
    analytics_service = AnalyticsService(conn)
    csv_service = CsvService(conn)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Coinly")
    app.setOrganizationName("Coinly")
    app.setApplicationDisplayName("Coinly")

    icon_file = resource_path("app.ico")
    if icon_file.exists():
        app.setWindowIcon(QIcon(str(icon_file)))

    app.setFont(load_app_font(10))

    window = MainWindow(
        transaction_service,
        category_service,
        goal_service,
        analytics_service,
        settings_service,
        csv_service,
    )
    window.show()

    exit_code = app.exec()
    conn.close()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
