"""Экран «Операции»: полноэкранная лента карточек-строк."""

from __future__ import annotations

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from coinly.services.category_service import CategoryService
from coinly.services.transaction_service import TransactionService, TransactionView
from coinly.ui.dialogs.transaction_dialog import TransactionDialog
from coinly.ui.message import ask_yes_no, show_info, show_warning
from coinly.ui.money import format_money
from coinly.ui.widgets.page_header import PageHeader
from coinly.ui.widgets.stat_card import StatCard
from coinly.ui.widgets.transaction_row_card import TransactionRowCard

_FILTER_DATE_FROM = QDate(2000, 1, 1)
_FILTER_DATE_TO = QDate(2100, 12, 31)


class TransactionsPage(QWidget):
    """Список операций: фильтры сверху, лента карточек на весь экран."""

    def __init__(
        self,
        transaction_service: TransactionService | None = None,
        category_service: CategoryService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._tx_service = transaction_service
        self._cat_service = category_service
        self._rows: list[TransactionView] = []
        self._cards: list[TransactionRowCard] = []
        self._selected_id: int | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(14)

        self._header = PageHeader("Операции")
        add_btn = QPushButton("+ Добавить")
        add_btn.setObjectName("primaryButton")
        add_btn.clicked.connect(self._on_add)
        edit_btn = QPushButton("Изменить")
        edit_btn.clicked.connect(self._on_edit)
        delete_btn = QPushButton("Удалить")
        delete_btn.clicked.connect(self._on_delete)
        self._header.add_action(add_btn)
        self._header.add_action(edit_btn)
        self._header.add_action(delete_btn)
        root.addWidget(self._header)

        totals = QGridLayout()
        totals.setSpacing(12)
        self._card_income = StatCard("Доходы", "income")
        self._card_expense = StatCard("Расходы", "expense")
        self._card_balance = StatCard("Баланс", "neutral")
        totals.addWidget(self._card_income, 0, 0)
        totals.addWidget(self._card_expense, 0, 1)
        totals.addWidget(self._card_balance, 0, 2)
        root.addLayout(totals)

        filter_card = QFrame()
        filter_card.setObjectName("filterBar")
        filter_inner = QVBoxLayout(filter_card)
        filter_inner.setContentsMargins(14, 10, 14, 10)
        filter_inner.addLayout(self._build_filters())
        root.addWidget(filter_card)

        feed_panel = QFrame()
        feed_panel.setObjectName("listPanel")
        feed_outer = QVBoxLayout(feed_panel)
        feed_outer.setContentsMargins(12, 12, 12, 12)
        feed_outer.setSpacing(8)

        feed_header = QHBoxLayout()
        feed_title = QLabel("Лента операций")
        feed_title.setObjectName("sectionTitle")
        self._feed_count = QLabel("")
        self._feed_count.setObjectName("pageDescription")
        feed_header.addWidget(feed_title)
        feed_header.addStretch()
        feed_header.addWidget(self._feed_count)
        feed_outer.addLayout(feed_header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        feed_outer.addWidget(scroll, stretch=1)

        self._list_host = QWidget()
        self._list_layout = QVBoxLayout(self._list_host)
        self._list_layout.setContentsMargins(0, 0, 4, 0)
        self._list_layout.setSpacing(8)

        self._empty = QLabel("Нет операций по фильтру — добавьте первую.")
        self._empty.setObjectName("pageDescription")
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._list_layout.addWidget(self._empty)
        self._list_layout.addStretch()
        scroll.setWidget(self._list_host)

        root.addWidget(feed_panel, stretch=1)

        if self._tx_service is not None:
            self._reload_category_filter()
            self.refresh()

    def set_services(
        self,
        transaction_service: TransactionService,
        category_service: CategoryService,
    ) -> None:
        self._tx_service = transaction_service
        self._cat_service = category_service
        self._reload_category_filter()
        self.refresh()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._tx_service is not None:
            self._reload_category_filter()
            self.refresh()

    def _build_filters(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        self._date_from = QDateEdit()
        self._date_from.setCalendarPopup(True)
        self._date_from.setDisplayFormat("dd.MM.yyyy")
        self._date_from.setDate(_FILTER_DATE_FROM)

        self._date_to = QDateEdit()
        self._date_to.setCalendarPopup(True)
        self._date_to.setDisplayFormat("dd.MM.yyyy")
        self._date_to.setDate(_FILTER_DATE_TO)

        self._category_filter = QComboBox()
        self._category_filter.addItem("Все категории", None)

        self._type_filter = QComboBox()
        self._type_filter.addItem("Все типы", None)
        self._type_filter.addItem("Доход", "income")
        self._type_filter.addItem("Расход", "expense")

        apply_btn = QPushButton("Применить")
        apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        apply_btn.clicked.connect(self.refresh)

        reset_btn = QPushButton("Сбросить")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self._reset_filters)

        row.addWidget(QLabel("С:"))
        row.addWidget(self._date_from)
        row.addWidget(QLabel("По:"))
        row.addWidget(self._date_to)
        row.addWidget(self._category_filter)
        row.addWidget(self._type_filter)
        row.addWidget(apply_btn)
        row.addWidget(reset_btn)
        row.addStretch()
        return row

    def _reload_category_filter(self) -> None:
        if self._cat_service is None:
            return
        current = self._category_filter.currentData()
        self._category_filter.blockSignals(True)
        self._category_filter.clear()
        self._category_filter.addItem("Все категории", None)
        for cat in self._cat_service.get_all():
            if cat.id is not None:
                self._category_filter.addItem(cat.name, cat.id)
        index = self._category_filter.findData(current)
        self._category_filter.setCurrentIndex(index if index >= 0 else 0)
        self._category_filter.blockSignals(False)

    def _reset_filters(self) -> None:
        self._date_from.setDate(_FILTER_DATE_FROM)
        self._date_to.setDate(_FILTER_DATE_TO)
        self._category_filter.setCurrentIndex(0)
        self._type_filter.setCurrentIndex(0)
        self.refresh()

    def refresh(self) -> None:
        if self._tx_service is None:
            return

        date_from = self._date_from.date().toString("yyyy-MM-dd")
        date_to = self._date_to.date().toString("yyyy-MM-dd")
        if date_from > date_to:
            self._rows = []
            self._fill_feed()
            self._card_income.set_values("—", "проверьте фильтр дат")
            self._card_expense.set_values("—", "")
            self._card_balance.set_values("—", "")
            return

        filter_from = (
            None if self._date_from.date() == _FILTER_DATE_FROM else date_from
        )
        filter_to = None if self._date_to.date() == _FILTER_DATE_TO else date_to

        self._rows = self._tx_service.list_filtered(
            date_from=filter_from,
            date_to=filter_to,
            category_id=self._category_filter.currentData(),
            category_type=self._type_filter.currentData(),
        )
        self._fill_feed()
        income = self._tx_service.total_income(self._rows)
        expense = self._tx_service.total_expense(self._rows)
        balance = self._tx_service.balance(self._rows)
        self._card_income.set_values(
            format_money(income), f"{len(self._rows)} в ленте"
        )
        self._card_expense.set_values(format_money(expense), "")
        self._card_balance.set_values(
            format_money(balance),
            "доходы − расходы",
            trend="up" if balance >= 0 else "down",
        )

    def _fill_feed(self) -> None:
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()

        self._cards = []
        self._feed_count.setText(f"{len(self._rows)} шт.")
        self._empty = QLabel("Нет операций по фильтру — добавьте первую.", self._list_host)
        self._empty.setObjectName("pageDescription")
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty.setVisible(not self._rows)
        self._list_layout.addWidget(self._empty)

        for view in self._rows:
            card = TransactionRowCard(view, self._list_host)
            card.clicked.connect(self._on_card_clicked)
            card.double_clicked.connect(self._on_card_double)
            card.set_selected(view.id == self._selected_id)
            self._list_layout.addWidget(card)
            self._cards.append(card)

        self._list_layout.addStretch()

    def _on_card_clicked(self, tx_id: int) -> None:
        self._selected_id = tx_id
        for card in self._cards:
            card.set_selected(card.view.id == tx_id)

    def _on_card_double(self, tx_id: int) -> None:
        self._selected_id = tx_id
        self._on_edit()

    def _selected_view(self) -> TransactionView | None:
        if self._selected_id is None:
            return None
        for view in self._rows:
            if view.id == self._selected_id:
                return view
        return None

    def _on_add(self) -> None:
        if not self._ensure_services():
            return
        categories = self._cat_service.get_all()
        if not categories:
            show_info(self, "Сначала добавьте хотя бы одну категорию.")
            return
        dialog = TransactionDialog(categories, self)
        if dialog.exec():
            category_id, amount, date, description = dialog.result_data()
            try:
                created = self._tx_service.create(
                    category_id, amount, date, description
                )
                self._selected_id = created.id
            except ValueError as exc:
                show_warning(self, str(exc))
                return
            self.refresh()

    def _on_edit(self) -> None:
        if not self._ensure_services():
            return
        view = self._selected_view()
        if view is None:
            show_info(self, "Выберите операцию в ленте.")
            return
        tx = self._tx_service.get(view.id)
        if tx is None:
            show_warning(self, "Операция не найдена.")
            self.refresh()
            return
        dialog = TransactionDialog(self._cat_service.get_all(), self, transaction=tx)
        if dialog.exec():
            category_id, amount, date, description = dialog.result_data()
            try:
                self._tx_service.update(view.id, category_id, amount, date, description)
            except ValueError as exc:
                show_warning(self, str(exc))
                return
            self.refresh()

    def _on_delete(self) -> None:
        if not self._ensure_services():
            return
        view = self._selected_view()
        if view is None:
            show_info(self, "Выберите операцию в ленте.")
            return
        if not ask_yes_no(
            self,
            f"Удалить операцию от {view.date} на сумму {format_money(view.amount)}?",
        ):
            return
        try:
            self._tx_service.delete(view.id)
            self._selected_id = None
        except ValueError as exc:
            show_warning(self, str(exc))
            return
        self.refresh()

    def _ensure_services(self) -> bool:
        if self._tx_service is None or self._cat_service is None:
            show_warning(self, "Сервисы ещё не подключены.")
            return False
        return True
