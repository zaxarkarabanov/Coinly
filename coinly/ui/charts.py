"""Виджеты QtCharts: area-график расходов и donut по категориям."""

from __future__ import annotations

from PySide6.QtCharts import (
    QAreaSeries,
    QChart,
    QChartView,
    QDateTimeAxis,
    QLineSeries,
    QPieSeries,
    QValueAxis,
)
from PySide6.QtCore import QDateTime, QMargins, QTime, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy

from coinly.services.analytics_service import CategoryAmount, DateAmount
from coinly.ui.design_tokens import CARD, PRIMARY

_FALLBACK_COLORS = [
    PRIMARY,
    "#2dd4bf",
    "#ff6b6b",
    "#ff9800",
    "#2196f3",
    "#e91e63",
    "#4caf50",
    "#9c27b0",
]


def build_expense_line_chart(
    points: list[DateAmount],
    *,
    dark: bool = False,
) -> QChartView:
    """Area-график расходов по датам (верх + нижняя нулевая серия)."""
    upper = QLineSeries()
    upper.setName("Расходы")
    lower = QLineSeries()

    pen = QPen(QColor(PRIMARY))
    pen.setWidth(3)
    upper.setPen(pen)
    upper.setPointsVisible(True)
    upper.setMarkerSize(8)

    max_value = 0.0
    first_dt: QDateTime | None = None
    last_dt: QDateTime | None = None
    valid_count = 0

    for point in points:
        dt = QDateTime.fromString(point.date, "yyyy-MM-dd")
        if not dt.isValid():
            continue
        # Полдень — стабильнее для локальной TZ, чем 00:00
        dt.setTime(QTime(12, 0))
        ms = float(dt.toMSecsSinceEpoch())
        upper.append(ms, float(point.amount))
        lower.append(ms, 0.0)
        max_value = max(max_value, float(point.amount))
        first_dt = dt if first_dt is None else first_dt
        last_dt = dt
        valid_count += 1

    if valid_count == 0 or first_dt is None or last_dt is None:
        return empty_chart_placeholder("Нет корректных дат для графика", dark=dark)

    area = QAreaSeries(upper, lower)
    area.setName("Расходы")
    area.setPen(QPen(Qt.PenStyle.NoPen))
    gradient = QLinearGradient(0, 0, 0, 1)
    gradient.setCoordinateMode(QLinearGradient.CoordinateMode.ObjectBoundingMode)
    top = QColor(PRIMARY)
    top.setAlphaF(0.40)
    bottom = QColor(PRIMARY)
    bottom.setAlphaF(0.04)
    gradient.setColorAt(0.0, top)
    gradient.setColorAt(1.0, bottom)
    area.setBrush(QBrush(gradient))

    # Отдельная линия поверх заливки (pen у QAreaSeries обводит весь полигон)
    stroke = QLineSeries()
    stroke.setPen(pen)
    stroke.setPointsVisible(True)
    stroke.setMarkerSize(8)
    for i in range(upper.count()):
        stroke.append(upper.at(i))

    chart = QChart()
    chart.addSeries(area)
    chart.addSeries(stroke)
    chart.setAnimationOptions(QChart.AnimationOption.NoAnimation)
    chart.legend().hide()
    chart.setMargins(QMargins(8, 8, 12, 8))
    _apply_chart_theme(chart, dark)

    axis_x = QDateTimeAxis()
    axis_x.setFormat("dd.MM")
    axis_x.setTickCount(min(max(valid_count, 2), 7))
    # Явный диапазон — иначе QAreaSeries + DateTimeAxis рисует «палку»
    if first_dt == last_dt:
        axis_x.setRange(first_dt.addDays(-1), last_dt.addDays(1))
    else:
        pad_days = 1 if valid_count < 4 else 0
        axis_x.setRange(first_dt.addDays(-pad_days), last_dt.addDays(pad_days))
    _style_axis(axis_x, dark)
    chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
    area.attachAxis(axis_x)
    stroke.attachAxis(axis_x)

    axis_y = QValueAxis()
    y_max = max_value * 1.2 if max_value > 0 else 1.0
    axis_y.setRange(0.0, y_max)
    axis_y.setLabelFormat("%.0f")
    axis_y.setTickCount(5)
    _style_axis(axis_y, dark)
    chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
    area.attachAxis(axis_y)
    stroke.attachAxis(axis_y)

    view = _wrap_chart_view(chart, dark)
    # Не даём PySide уничтожить серии (GC → палка / краш)
    view._owned_series = [upper, lower, area, stroke]
    return view


def build_category_donut_chart(
    slices_data: list[CategoryAmount],
    *,
    dark: bool = False,
    show_labels: bool = False,
) -> QChartView:
    """Donut-диаграмма расходов по категориям."""
    if not slices_data:
        return empty_chart_placeholder("Нет данных по категориям", dark=dark)

    series = QPieSeries()
    series.setHoleSize(0.58)
    series.setPieSize(0.88)
    label_color = QColor("#c8cce0" if dark else "#4b5563")
    ring = QColor("#0f1117" if dark else "#ffffff")

    for index, item in enumerate(slices_data):
        value = max(float(item.amount), 0.01)
        slice_ = series.append(item.name, value)
        color = item.color or _FALLBACK_COLORS[index % len(_FALLBACK_COLORS)]
        slice_.setBrush(QColor(color))
        slice_.setPen(QPen(ring, 3))
        slice_.setLabelVisible(show_labels)
        if show_labels:
            slice_.setLabel(f"{item.name} {item.percent:.0f}%")
            slice_.setLabelColor(label_color)
            slice_.setLabelArmLengthFactor(0.12)

    chart = QChart()
    chart.addSeries(series)
    chart.setAnimationOptions(QChart.AnimationOption.NoAnimation)
    chart.legend().hide()
    chart.setMargins(QMargins(4, 4, 4, 4))
    _apply_chart_theme(chart, dark)

    view = _wrap_chart_view(chart, dark)
    view._owned_series = [series]
    return view


def empty_chart_placeholder(message: str, *, dark: bool = False) -> QChartView:
    """Пустой график с заголовком, если данных нет."""
    chart = QChart()
    chart.setTitle(message)
    chart.legend().hide()
    chart.setAnimationOptions(QChart.AnimationOption.NoAnimation)
    _apply_chart_theme(chart, dark)
    return _wrap_chart_view(chart, dark)


def _panel_bg(dark: bool) -> QColor:
    return QColor(CARD if dark else "#ffffff")


def _apply_chart_theme(chart: QChart, dark: bool) -> None:
    bg = _panel_bg(dark)
    title_color = QColor("#e8eaf2" if dark else "#1a1d2e")
    chart.setBackgroundVisible(True)
    chart.setBackgroundBrush(QBrush(bg))
    chart.setBackgroundRoundness(0)
    chart.setPlotAreaBackgroundVisible(False)
    chart.setTitleBrush(QBrush(title_color))
    if chart.legend():
        chart.legend().setLabelColor(title_color)


def _style_axis(axis, dark: bool) -> None:
    color = QColor("#a8adc2" if dark else "#6b7280")
    grid = QColor("#27272a" if dark else "#e5e7ef")
    axis.setLabelsColor(color)
    axis.setTitleBrush(QBrush(color))
    axis.setLinePen(QPen(grid))
    axis.setGridLinePen(QPen(grid))
    if hasattr(axis, "setMinorGridLineVisible"):
        axis.setMinorGridLineVisible(False)


def _wrap_chart_view(chart: QChart, dark: bool) -> QChartView:
    view = QChartView(chart)
    view.setRenderHint(QPainter.RenderHint.Antialiasing)
    view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    view.setMinimumHeight(220)
    view.setMinimumWidth(180)
    bg = _panel_bg(dark)
    view.setBackgroundBrush(QBrush(bg))
    view.setStyleSheet("background: transparent; border: none;")
    return view
