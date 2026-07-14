"""Экран «Аналитика»: графики, разбивка по месяцам, сравнение периодов."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from coinly.services.analytics_service import AnalyticsService, month_bounds, month_label
from coinly.ui.charts import (
    build_category_donut_chart,
    build_expense_line_chart,
    empty_chart_placeholder,
)
from coinly.ui.design_tokens import INCOME_BRIGHT, PRIMARY
from coinly.ui.money import format_money
from coinly.ui.table_style import style_data_table
from coinly.ui.theme_state import is_dark_theme
from coinly.ui.widgets.chart_panel import ChartPanel
from coinly.ui.widgets.page_header import PageHeader
from coinly.ui.widgets.stat_card import StatCard


def _fmt_delta(value: float, percent: float | None) -> str:
    sign = "+" if value > 0 else ""
    pct = f" ({sign}{percent:.1f}%)" if percent is not None else ""
    return f"{sign}{format_money(value)}{pct}"


class AnalyticsPage(QWidget):
    """Аналитика расходов: линия, donut, месяцы и сравнение."""

    def __init__(
        self,
        analytics_service: AnalyticsService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._analytics = analytics_service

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
        root.setSpacing(16)

        header = PageHeader("Аналитика")
        self._month_combo = QComboBox()
        self._month_combo.setMinimumWidth(160)
        self._month_combo.currentIndexChanged.connect(self.refresh)
        header.add_action(self._month_combo)
        root.addWidget(header)

        kpi = QGridLayout()
        kpi.setSpacing(14)
        self._kpi_income = StatCard("Доходы месяца", "income")
        self._kpi_expense = StatCard("Расходы месяца", "expense")
        self._kpi_balance = StatCard("Баланс месяца", "neutral")
        kpi.addWidget(self._kpi_income, 0, 0)
        kpi.addWidget(self._kpi_expense, 0, 1)
        kpi.addWidget(self._kpi_balance, 0, 2)
        root.addLayout(kpi)

        charts = QHBoxLayout()
        charts.setSpacing(14)
        self._line_panel = ChartPanel("Динамика расходов")
        self._donut_panel = ChartPanel("Расходы по категориям")
        self._donut_legend = QVBoxLayout()
        donut_body = QWidget()
        donut_layout = QHBoxLayout(donut_body)
        donut_layout.setContentsMargins(0, 0, 0, 0)
        self._donut_chart_host = QVBoxLayout()
        donut_layout.addLayout(self._donut_chart_host, stretch=2)
        donut_layout.addLayout(self._donut_legend, stretch=1)
        self._donut_panel.set_body_widget(donut_body)
        charts.addWidget(self._line_panel, stretch=3)
        charts.addWidget(self._donut_panel, stretch=2)
        root.addLayout(charts)

        compare_title = QLabel("Сравнение с предыдущим месяцем")
        compare_title.setObjectName("sectionTitle")
        root.addWidget(compare_title)
        self._chips = QHBoxLayout()
        self._chips.setSpacing(12)
        root.addLayout(self._chips)

        months_panel = QFrame()
        months_panel.setObjectName("listPanel")
        months_layout = QVBoxLayout(months_panel)
        months_layout.setContentsMargins(16, 14, 16, 8)
        months_layout.setSpacing(10)
        months_title = QLabel("Разбивка по месяцам")
        months_title.setObjectName("sectionTitle")
        months_layout.addWidget(months_title)

        self._months_table = QTableWidget(0, 4)
        self._months_table.setHorizontalHeaderLabels(
            ["Месяц", "Доходы", "Расходы", "Баланс"]
        )
        style_data_table(self._months_table, stretch_last=False)
        months_layout.addWidget(self._months_table, stretch=1)
        root.addWidget(months_panel, stretch=1)

        if self._analytics is not None:
            self._reload_months()
            self.refresh()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._analytics is not None:
            self._reload_months()
            self.refresh()

    def _reload_months(self) -> None:
        assert self._analytics is not None
        current = self._month_combo.currentData()
        self._month_combo.blockSignals(True)
        self._month_combo.clear()
        months = self._analytics.available_months()
        if not months:
            months = [AnalyticsService.current_year_month()]
        for ym in months:
            self._month_combo.addItem(month_label(ym), ym)
        index = self._month_combo.findData(current) if current else 0
        self._month_combo.setCurrentIndex(index if index >= 0 else 0)
        self._month_combo.blockSignals(False)

    def refresh(self) -> None:
        if self._analytics is None:
            return
        year_month = self._month_combo.currentData()
        if not year_month:
            year_month = AnalyticsService.current_year_month()

        date_from, date_to = month_bounds(year_month)
        dark = is_dark_theme()
        line_points = self._analytics.expenses_by_date(date_from, date_to)
        donut_slices = self._analytics.expenses_by_category(date_from, date_to)
        summary = self._analytics.month_summary(year_month)

        self._kpi_income.set_values(format_money(summary.income), month_label(year_month))
        self._kpi_expense.set_values(format_money(summary.expense), month_label(year_month))
        self._kpi_balance.set_values(
            format_money(summary.balance),
            "доходы − расходы",
            trend="up" if summary.balance >= 0 else "down",
        )

        self._line_panel.set_body_widget(
            build_expense_line_chart(line_points, dark=dark)
            if line_points
            else empty_chart_placeholder("Нет расходов за выбранный месяц", dark=dark)
        )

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
                build_category_donut_chart(donut_slices, dark=dark, show_labels=False)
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

        previous_ym = self._analytics.previous_month(year_month)
        comparison = self._analytics.compare_months(year_month, previous_ym)
        while self._chips.count():
            item = self._chips.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()
        chips = [
            f"Расходы: {_fmt_delta(comparison.expense_delta, comparison.expense_delta_percent)}",
            f"Доходы: {_fmt_delta(comparison.income_delta, comparison.income_delta_percent)}",
            f"{comparison.current.label}: {format_money(comparison.current.expense)} расходов",
        ]
        for text in chips:
            chip = QLabel(text, self)
            chip.setObjectName("deltaChip")
            chip.setWordWrap(True)
            self._chips.addWidget(chip)
        self._chips.addStretch()

        months = self._analytics.months_breakdown()
        self._months_table.setRowCount(len(months))
        for row, summary_row in enumerate(months):
            values = [
                summary_row.label,
                format_money(summary_row.income),
                format_money(summary_row.expense),
                format_money(summary_row.balance),
            ]
            for col, text in enumerate(values):
                item = QTableWidgetItem(text)
                if col > 0:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                if col == 1:
                    item.setForeground(QColor(INCOME_BRIGHT))
                elif col == 2:
                    item.setForeground(QColor("#f87171"))
                elif col == 3:
                    color = INCOME_BRIGHT if summary_row.balance >= 0 else "#f87171"
                    item.setForeground(QColor(color))
                self._months_table.setItem(row, col, item)
            self._months_table.setRowHeight(row, 44)
        self._months_table.resizeColumnsToContents()
