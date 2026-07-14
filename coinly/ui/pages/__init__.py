"""Экраны-заглушки и будущие страницы приложения."""

from coinly.ui.pages.analytics_page import AnalyticsPage
from coinly.ui.pages.categories_page import CategoriesPage
from coinly.ui.pages.goals_page import GoalsPage
from coinly.ui.pages.home_page import HomePage
from coinly.ui.pages.settings_page import SettingsPage
from coinly.ui.pages.transactions_page import TransactionsPage

__all__ = [
    "HomePage",
    "TransactionsPage",
    "AnalyticsPage",
    "GoalsPage",
    "CategoriesPage",
    "SettingsPage",
]
