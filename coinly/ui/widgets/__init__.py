"""Общие UI-виджеты дашборда Coinly."""

from coinly.ui.widgets.chart_panel import ChartPanel
from coinly.ui.widgets.goal_mini_card import GoalMiniCard
from coinly.ui.widgets.page_header import PageHeader
from coinly.ui.widgets.recent_op_row import RecentOpRow
from coinly.ui.widgets.sidebar_profile import SidebarProfile
from coinly.ui.widgets.stat_card import StatCard
from coinly.ui.widgets.transaction_row_card import TransactionRowCard

__all__ = [
    "PageHeader",
    "StatCard",
    "ChartPanel",
    "GoalMiniCard",
    "RecentOpRow",
    "SidebarProfile",
    "TransactionRowCard",
]
