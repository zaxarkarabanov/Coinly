"""Экран «Главная»: дашборд по мокапу."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from coinly.services.analytics_service import (
    AnalyticsService,
    month_bounds,
    month_label,
)
from coinly.services.category_service import CategoryService
from coinly.services.goal_service import GoalService
from coinly.services.settings_service import SettingsService
from coinly.services.transaction_service import TransactionService
from coinly.ui.charts import (
    build_category_donut_chart,
    build_expense_line_chart,
    empty_chart_placeholder,
)
from coinly.ui.design_tokens import PRIMARY
from coinly.ui.dialogs.transaction_dialog import TransactionDialog
from coinly.ui.icons import stat_icon
from coinly.ui.money import format_money
from coinly.ui.theme_state import is_dark_theme
from coinly.ui.widgets import (
    ChartPanel,
    GoalMiniCard,
    PageHeader,
    RecentOpRow,
    StatCard,
)


def _fmt_delta(value: float, percent: float | None, *, invert_good: bool = False) -> tuple[str, str]:
    """Возвращает (текст, trend: up|down|flat)."""
    if percent is None and value == 0:
        return "без изменений к прошлому месяцу", "flat"
    sign = "+" if value > 0 else ""
    if percent is not None:
        text = f"{sign}{percent:.1f}%"
    else:
        text = f"{sign}{format_money(value)} за месяц"
    if value > 0:
        trend = "down" if invert_good else "up"
    elif value < 0:
        trend = "up" if invert_good else "down"
    else:
        trend = "flat"
    return text, trend


class HomePage(QWidget):
    """Дашборд: шапка, KPI, графики, операции, цели."""

    navigate_requested = Signal(int)
    theme_toggle_requested = Signal()
    data_changed = Signal()

    def __init__(
        self,
        transaction_service: TransactionService | None = None,
        goal_service: GoalService | None = None,
        analytics_service: AnalyticsService | None = None,
        category_service: CategoryService | None = None,
        settings_service: SettingsService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._tx_service = transaction_service
        self._goal_service = goal_service
        self._analytics = analytics_service
        self._cat_service = category_service
        self._settings = settings_service
        self._selected_month: str | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        root = QVBoxLayout(content)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(18)

        self._header = PageHeader("Главная")
        self._add_btn = QPushButton("+ Добавить операцию")
        self._add_btn.setObjectName("primaryButton")
        self._add_btn.clicked.connect(self._on_add_transaction)
        self._theme_btn = QPushButton("☾")
        self._theme_btn.setObjectName("iconButton")
        self._theme_btn.setToolTip("Сменить тему")
        self._theme_btn.clicked.connect(self.theme_toggle_requested.emit)
        self._header.add_action(self._add_btn)
        self._header.add_action(self._theme_btn)
        root.addWidget(self._header)

        cards = QGridLayout()
        cards.setSpacing(14)
        self._card_balance = StatCard(
            "Баланс", "neutral", icon=stat_icon("balance", PRIMARY)
        )
        self._card_income = StatCard(
            "Доходы", "income", icon=stat_icon("income", "#2dd4bf")
        )
        self._card_expense = StatCard(
            "Расходы", "expense", icon=stat_icon("expense", "#f87171")
        )
        self._card_goals = StatCard(
            "Цели", "goals", icon=stat_icon("goals", PRIMARY)
        )
        cards.addWidget(self._card_balance, 0, 0)
        cards.addWidget(self._card_income, 0, 1)
        cards.addWidget(self._card_expense, 0, 2)
        cards.addWidget(self._card_goals, 0, 3)
        root.addLayout(cards)

        charts_row = QHBoxLayout()
        charts_row.setSpacing(14)

        self._line_panel = ChartPanel("Динамика расходов")
        self._month_combo = QComboBox()
        self._month_combo.setMinimumWidth(120)
        self._month_combo.currentIndexChanged.connect(self._on_month_changed)
        self._line_panel.add_header_widget(self._month_combo)
        charts_row.addWidget(self._line_panel, stretch=3)

        self._donut_panel = ChartPanel("Расходы по категориям")
        self._donut_legend = QVBoxLayout()
        donut_body = QWidget()
        donut_layout = QHBoxLayout(donut_body)
        donut_layout.setContentsMargins(0, 0, 0, 0)
        self._donut_chart_host = QVBoxLayout()
        donut_layout.addLayout(self._donut_chart_host, stretch=2)
        donut_layout.addLayout(self._donut_legend, stretch=1)
        self._donut_panel.set_body_widget(donut_body)
        charts_row.addWidget(self._donut_panel, stretch=2)
        root.addLayout(charts_row)

        bottom = QHBoxLayout()
        bottom.setSpacing(14)

        recent_panel = QFrame()
        recent_panel.setObjectName("listPanel")
        recent_layout = QVBoxLayout(recent_panel)
        recent_layout.setContentsMargins(16, 14, 16, 14)
        recent_layout.setSpacing(8)
        recent_header = QHBoxLayout()
        recent_title = QLabel("Последние операции")
        recent_title.setObjectName("sectionTitle")
        recent_header.addWidget(recent_title)
        recent_header.addStretch()
        all_ops = QPushButton("Все операции →")
        all_ops.setObjectName("linkButton")
        all_ops.clicked.connect(lambda: self.navigate_requested.emit(1))
        recent_header.addWidget(all_ops)
        recent_layout.addLayout(recent_header)
        self._recent_host = QVBoxLayout()
        self._recent_host.setSpacing(0)
        recent_layout.addLayout(self._recent_host)
        self._recent_empty = QLabel("Пока нет операций.")
        self._recent_empty.setObjectName("pageDescription")
        recent_layout.addWidget(self._recent_empty)
        bottom.addWidget(recent_panel, stretch=3)

        goals_panel = QFrame()
        goals_panel.setObjectName("listPanel")
        goals_layout = QVBoxLayout(goals_panel)
        goals_layout.setContentsMargins(16, 14, 16, 14)
        goals_layout.setSpacing(10)
        goals_header = QHBoxLayout()
        goals_title = QLabel("Цели")
        goals_title.setObjectName("sectionTitle")
        goals_header.addWidget(goals_title)
        goals_header.addStretch()
        all_goals = QPushButton("Все цели →")
        all_goals.setObjectName("linkButton")
        all_goals.clicked.connect(lambda: self.navigate_requested.emit(3))
        goals_header.addWidget(all_goals)
        goals_layout.addLayout(goals_header)
        self._goals_host = QVBoxLayout()
        self._goals_host.setSpacing(10)
        goals_layout.addLayout(self._goals_host)
        self._goals_empty = QLabel("Целей пока нет.")
        self._goals_empty.setObjectName("pageDescription")
        goals_layout.addWidget(self._goals_empty)
        goals_layout.addStretch()
        bottom.addWidget(goals_panel, stretch=2)

        root.addLayout(bottom)
        root.addStretch()

        self._sync_theme_button()
        if self._tx_service is not None:
            self.refresh()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._sync_theme_button()
        self.refresh()

    def _sync_theme_button(self) -> None:
        self._theme_btn.setText("☀" if is_dark_theme() else "☾")

    def refresh(self) -> None:
        if self._tx_service is None:
            return
        self._sync_theme_button()
        self._reload_months()
        self._refresh_cards()
        self._refresh_charts()
        self._fill_recent()
        self._fill_goals()

    def _reload_months(self) -> None:
        if self._analytics is None:
            return
        current = self._month_combo.currentData() or self._selected_month
        self._month_combo.blockSignals(True)
        self._month_combo.clear()
        months = self._analytics.available_months()
        if not months:
            months = [AnalyticsService.current_year_month()]
        for ym in months:
            self._month_combo.addItem(month_label(ym), ym)
        index = self._month_combo.findData(current) if current else 0
        self._month_combo.setCurrentIndex(index if index >= 0 else 0)
        self._selected_month = self._month_combo.currentData()
        self._month_combo.blockSignals(False)

    def _on_month_changed(self) -> None:
        self._selected_month = self._month_combo.currentData()
        self._refresh_charts()

    def _refresh_cards(self) -> None:
        assert self._tx_service is not None
        income = self._tx_service.total_income()
        expense = self._tx_service.total_expense()
        balance = self._tx_service.balance()

        bal_sub, bal_trend = "доходы − расходы", "flat"
        inc_sub, inc_trend = "все доходы", "flat"
        exp_sub, exp_trend = "все расходы", "flat"

        if self._analytics is not None:
            months = self._analytics.available_months()
            if months:
                current = months[0]
                previous = self._analytics.previous_month(current)
                cmp_ = self._analytics.compare_months(current, previous)
                bal_delta = cmp_.current.balance - cmp_.previous.balance
                bal_sub, bal_trend = _fmt_delta(bal_delta, None)
                if bal_delta != 0:
                    bal_sub = f"{'+' if bal_delta > 0 else ''}{format_money(bal_delta)} за месяц"
                inc_sub, inc_trend = _fmt_delta(
                    cmp_.income_delta, cmp_.income_delta_percent
                )
                exp_sub, exp_trend = _fmt_delta(
                    cmp_.expense_delta,
                    cmp_.expense_delta_percent,
                    invert_good=True,
                )

        self._card_balance.set_values(format_money(balance), bal_sub, trend=bal_trend)
        self._card_income.set_values(format_money(income), inc_sub, trend=inc_trend)
        self._card_expense.set_values(format_money(expense), exp_sub, trend=exp_trend)

        if self._goal_service is not None:
            summary = self._goal_service.summary()
            if summary.count == 0:
                self._card_goals.set_values("0", "целей пока нет")
            else:
                self._card_goals.set_values(
                    f"{summary.active_count} активные",
                    f"из {summary.count} целей",
                )
        else:
            self._card_goals.set_values("—", "")

    def _refresh_charts(self) -> None:
        dark = is_dark_theme()
        if self._analytics is None:
            self._line_panel.set_body_widget(
                empty_chart_placeholder("Нет данных", dark=dark)
            )
            return

        year_month = self._selected_month or AnalyticsService.current_year_month()
        date_from, date_to = month_bounds(year_month)
        line_points = self._analytics.expenses_by_date(date_from, date_to)
        donut_slices = self._analytics.expenses_by_category(date_from, date_to)

        self._line_panel.set_body_widget(
            build_expense_line_chart(line_points, dark=dark)
            if line_points
            else empty_chart_placeholder("Нет расходов за месяц", dark=dark)
        )

        # donut + legend
        while self._donut_chart_host.count():
            item = self._donut_chart_host.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        while self._donut_legend.count():
            item = self._donut_legend.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        if donut_slices:
            self._donut_chart_host.addWidget(
                build_category_donut_chart(donut_slices, dark=dark)
            )
            for item in donut_slices:
                color = item.color or PRIMARY
                row = QLabel(
                    f"<span style='color:{color}'>●</span> "
                    f"{item.name}: {format_money(item.amount)} ({item.percent:.0f}%)"
                )
                row.setObjectName("pageDescription")
                row.setTextFormat(Qt.TextFormat.RichText)
                self._donut_legend.addWidget(row)
            self._donut_legend.addStretch()
        else:
            self._donut_chart_host.addWidget(
                empty_chart_placeholder("Нет данных по категориям", dark=dark)
            )

    def _fill_recent(self) -> None:
        while self._recent_host.count():
            item = self._recent_host.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        rows = self._tx_service.recent(5) if self._tx_service else []
        self._recent_empty.setVisible(not rows)
        for view in rows:
            self._recent_host.addWidget(RecentOpRow(view, self))

    def _fill_goals(self) -> None:
        while self._goals_host.count():
            item = self._goals_host.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()
        goals = self._goal_service.get_all()[:3] if self._goal_service else []
        self._goals_empty.setVisible(not goals)
        for goal in goals:
            self._goals_host.addWidget(GoalMiniCard(goal, self))

    def _on_add_transaction(self) -> None:
        if self._tx_service is None or self._cat_service is None:
            return
        categories = self._cat_service.get_all()
        if not categories:
            return
        dialog = TransactionDialog(categories, self)
        if dialog.exec():
            category_id, amount, date, description = dialog.result_data()
            try:
                self._tx_service.create(category_id, amount, date, description)
            except ValueError as exc:
                from coinly.ui.message import show_warning

                show_warning(self, str(exc))
                return
            self.refresh()
            self.data_changed.emit()
