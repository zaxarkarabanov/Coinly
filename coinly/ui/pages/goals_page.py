"""Экран «Цели»: CRUD, пополнение копилки и прогресс-бары."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from coinly.models.goal import Goal
from coinly.services.goal_service import GoalService, goal_progress_percent
from coinly.ui.dialogs.contribute_dialog import ContributeDialog
from coinly.ui.dialogs.goal_dialog import GoalDialog
from coinly.ui.message import ask_yes_no, show_info, show_success, show_warning
from coinly.ui.money import format_money
from coinly.ui.widgets.page_header import PageHeader
from coinly.ui.widgets.stat_card import StatCard


class _GoalCard(QFrame):
    """Карточка одной цели с прогресс-баром и кнопкой копилки."""

    clicked = Signal(int)
    contribute_clicked = Signal(int)

    def __init__(self, goal: Goal, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.goal = goal
        self.setObjectName("goalCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_selected(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        percent = goal_progress_percent(goal)

        header = QHBoxLayout()
        name = QLabel(goal.name)
        name.setObjectName("sectionTitle")
        pct = QLabel(f"{percent:.0f}%")
        pct.setObjectName("accentLabel")
        header.addWidget(name)
        header.addStretch()
        header.addWidget(pct)
        layout.addLayout(header)

        amounts = QLabel(
            f"{format_money(goal.current_amount)} из {format_money(goal.target_amount)}"
        )
        amounts.setObjectName("pageDescription")
        layout.addWidget(amounts)

        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(int(percent))
        bar.setTextVisible(False)
        bar.setFixedHeight(8)
        layout.addWidget(bar)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        if goal.deadline:
            deadline = QLabel(f"Срок: {goal.deadline}")
            deadline.setObjectName("pageDescription")
            footer.addWidget(deadline)
        footer.addStretch()

        piggy_btn = QPushButton("+ В копилку")
        piggy_btn.setObjectName("primaryButton")
        piggy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        piggy_btn.setEnabled(goal.current_amount < goal.target_amount)
        if goal.id is not None:
            piggy_btn.clicked.connect(
                lambda _=False, gid=goal.id: self.contribute_clicked.emit(gid)
            )
        footer.addWidget(piggy_btn)
        layout.addLayout(footer)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.goal.id is not None:
            self.clicked.emit(self.goal.id)
        super().mousePressEvent(event)

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()


class GoalsPage(QWidget):
    """Список целей накоплений с прогрессом и пополнением копилки."""

    def __init__(
        self,
        goal_service: GoalService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._goal_service = goal_service
        self._cards: list[_GoalCard] = []
        self._selected_id: int | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(16)

        header = PageHeader("Цели")
        add_btn = QPushButton("+ Добавить")
        add_btn.setObjectName("primaryButton")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._on_add)

        piggy_btn = QPushButton("+ В копилку")
        piggy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        piggy_btn.clicked.connect(self._on_contribute)

        edit_btn = QPushButton("Изменить")
        edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_btn.clicked.connect(self._on_edit)

        delete_btn = QPushButton("Удалить")
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_btn.clicked.connect(self._on_delete)

        header.add_action(add_btn)
        header.add_action(piggy_btn)
        header.add_action(edit_btn)
        header.add_action(delete_btn)
        root.addWidget(header)

        cards = QGridLayout()
        cards.setSpacing(14)
        self._card_saved = StatCard("Накоплено", "income")
        self._card_active = StatCard("Активные", "goals")
        cards.addWidget(self._card_saved, 0, 0)
        cards.addWidget(self._card_active, 0, 1)
        root.addLayout(cards)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        root.addWidget(scroll, stretch=1)

        self._list_host = QWidget()
        self._list_layout = QVBoxLayout(self._list_host)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(12)

        self._empty = QLabel("Пока нет целей — нажмите «+ Добавить».")
        self._empty.setObjectName("pageDescription")
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._list_layout.addWidget(self._empty)
        self._list_layout.addStretch()
        scroll.setWidget(self._list_host)

        if self._goal_service is not None:
            self.refresh()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._goal_service is not None:
            self.refresh()

    def refresh(self) -> None:
        if self._goal_service is None:
            return

        summary = self._goal_service.summary()
        self._card_saved.set_values(
            format_money(summary.current_total),
            f"из {format_money(summary.target_total)} · {summary.progress_percent:.0f}%",
        )
        self._card_active.set_values(
            str(summary.active_count),
            f"из {summary.count} целей",
        )

        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

        goals = self._goal_service.get_all()
        self._cards = []

        self._empty = QLabel("Пока нет целей — нажмите «+ Добавить».", self._list_host)
        self._empty.setObjectName("pageDescription")
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty.setVisible(not goals)
        self._list_layout.addWidget(self._empty)

        for goal in goals:
            card = _GoalCard(goal, self._list_host)
            card.clicked.connect(self._on_card_clicked)
            card.contribute_clicked.connect(self._on_contribute_goal)
            self._list_layout.addWidget(card)
            self._cards.append(card)
            card.set_selected(goal.id == self._selected_id)

        self._list_layout.addStretch()

    def _on_card_clicked(self, goal_id: int) -> None:
        self._selected_id = goal_id
        for card in self._cards:
            card.set_selected(card.goal.id == goal_id)

    def _selected_goal(self) -> Goal | None:
        if self._selected_id is None or self._goal_service is None:
            return None
        return self._goal_service.get(self._selected_id)

    def _on_add(self) -> None:
        if not self._ensure_service():
            return
        dialog = GoalDialog(self)
        if dialog.exec():
            name, target, current, deadline = dialog.result_data()
            try:
                created = self._goal_service.create(name, target, current, deadline)
                self._selected_id = created.id
            except ValueError as exc:
                show_warning(self, str(exc))
                return
            self.refresh()

    def _on_contribute(self) -> None:
        goal = self._selected_goal()
        if goal is None or goal.id is None:
            show_info(
                self, "Сначала выберите цель (клик по карточке)."
            )
            return
        self._on_contribute_goal(goal.id)

    def _on_contribute_goal(self, goal_id: int) -> None:
        if not self._ensure_service():
            return
        goal = self._goal_service.get(goal_id)
        if goal is None or goal.id is None:
            show_warning(self, "Цель не найдена.")
            self.refresh()
            return
        self._selected_id = goal_id
        for card in self._cards:
            card.set_selected(card.goal.id == goal_id)

        dialog = ContributeDialog(goal, self)
        if not dialog.exec():
            return
        try:
            updated = self._goal_service.add_to_piggy(goal.id, dialog.amount())
        except ValueError as exc:
            show_warning(self, str(exc))
            return
        show_success(
            self,
            f"В копилку «{updated.name}» добавлено {format_money(dialog.amount())}.\n"
            f"Сейчас: {format_money(updated.current_amount)} из "
            f"{format_money(updated.target_amount)}.",
        )
        self.refresh()

    def _on_edit(self) -> None:
        if not self._ensure_service():
            return
        goal = self._selected_goal()
        if goal is None or goal.id is None:
            show_info(self, "Выберите цель (клик по карточке).")
            return
        dialog = GoalDialog(self, goal=goal)
        if dialog.exec():
            name, target, current, deadline = dialog.result_data()
            try:
                self._goal_service.update(goal.id, name, target, current, deadline)
            except ValueError as exc:
                show_warning(self, str(exc))
                return
            self.refresh()

    def _on_delete(self) -> None:
        if not self._ensure_service():
            return
        goal = self._selected_goal()
        if goal is None or goal.id is None:
            show_info(self, "Выберите цель (клик по карточке).")
            return
        if not ask_yes_no(self, f"Удалить цель «{goal.name}»?"):
            return
        try:
            self._goal_service.delete(goal.id)
            self._selected_id = None
        except ValueError as exc:
            show_warning(self, str(exc))
            return
        self.refresh()

    def _ensure_service(self) -> bool:
        if self._goal_service is None:
            show_warning(self, "Сервис целей не подключён.")
            return False
        return True
