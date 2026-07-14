"""Экран «Категории»: сетка карточек и CRUD с цветом/иконкой."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from coinly.models.category import Category
from coinly.services.category_service import CategoryService
from coinly.ui.design_tokens import PRIMARY
from coinly.ui.dialogs.category_dialog import CategoryDialog
from coinly.ui.message import ask_yes_no, show_info, show_warning
from coinly.ui.icons import category_badge_pixmap
from coinly.ui.widgets.page_header import PageHeader

_TYPE_LABELS = {"income": "Доход", "expense": "Расход"}


class _CategoryCard(QFrame):
    clicked = Signal(int)

    def __init__(self, category: Category, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.category = category
        self.setObjectName("categoryCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_selected(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top = QHBoxLayout()
        badge = QLabel()
        badge.setFixedSize(40, 40)
        color = category.color or PRIMARY
        badge.setPixmap(
            category_badge_pixmap(category.icon, color=color, size=40)
        )
        top.addWidget(badge)
        top.addStretch()
        pill = QLabel(_TYPE_LABELS.get(category.type, category.type))
        pill.setObjectName("typePill")
        pill.setProperty("kind", category.type)
        pill.style().unpolish(pill)
        pill.style().polish(pill)
        top.addWidget(pill)
        layout.addLayout(top)

        name = QLabel(category.name)
        name.setObjectName("sectionTitle")
        layout.addWidget(name)

        color_hint = QLabel(color)
        color_hint.setObjectName("pageDescription")
        layout.addWidget(color_hint)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.category.id is not None:
            self.clicked.emit(self.category.id)
        super().mousePressEvent(event)

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()


class CategoriesPage(QWidget):
    """Сетка категорий доходов и расходов."""

    def __init__(
        self,
        category_service: CategoryService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._cat_service = category_service
        self._cards: list[_CategoryCard] = []
        self._selected_id: int | None = None
        self._rows: list[Category] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(16)

        header = PageHeader("Категории")
        add_btn = QPushButton("+ Добавить")
        add_btn.setObjectName("primaryButton")
        add_btn.clicked.connect(self._on_add)
        edit_btn = QPushButton("Изменить")
        edit_btn.clicked.connect(self._on_edit)
        delete_btn = QPushButton("Удалить")
        delete_btn.clicked.connect(self._on_delete)
        header.add_action(add_btn)
        header.add_action(edit_btn)
        header.add_action(delete_btn)
        root.addWidget(header)

        hint = QLabel("Категории используются в операциях: доход или расход, цвет и иконка.")
        hint.setObjectName("pageDescription")
        hint.setWordWrap(True)
        root.addWidget(hint)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        root.addWidget(scroll, stretch=1)

        self._host = QWidget()
        self._grid = QGridLayout(self._host)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(12)
        scroll.setWidget(self._host)

        if self._cat_service is not None:
            self.refresh()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._cat_service is not None:
            self.refresh()

    def refresh(self) -> None:
        if self._cat_service is None:
            return
        while self._grid.count():
            item = self._grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()

        self._rows = self._cat_service.get_all()
        self._cards = []
        cols = 3
        for index, cat in enumerate(self._rows):
            card = _CategoryCard(cat, self._host)
            card.clicked.connect(self._on_card_clicked)
            card.set_selected(cat.id == self._selected_id)
            self._grid.addWidget(card, index // cols, index % cols)
            self._cards.append(card)
        self._grid.setRowStretch((len(self._rows) + cols - 1) // cols, 1)

    def _on_card_clicked(self, category_id: int) -> None:
        self._selected_id = category_id
        for card in self._cards:
            card.set_selected(card.category.id == category_id)

    def _selected(self) -> Category | None:
        if self._selected_id is None:
            return None
        for cat in self._rows:
            if cat.id == self._selected_id:
                return cat
        return None

    def _on_add(self) -> None:
        if not self._ensure_service():
            return
        dialog = CategoryDialog(self)
        if dialog.exec():
            name, cat_type, color, icon = dialog.result_data()
            try:
                created = self._cat_service.create(name, cat_type, color, icon)
                self._selected_id = created.id
            except ValueError as exc:
                show_warning(self, str(exc))
                return
            self.refresh()

    def _on_edit(self) -> None:
        if not self._ensure_service():
            return
        category = self._selected()
        if category is None or category.id is None:
            show_info(self, "Выберите категорию (клик по карточке).")
            return
        dialog = CategoryDialog(self, category=category)
        if dialog.exec():
            name, cat_type, color, icon = dialog.result_data()
            try:
                self._cat_service.update(category.id, name, cat_type, color, icon)
            except ValueError as exc:
                show_warning(self, str(exc))
                return
            self.refresh()

    def _on_delete(self) -> None:
        if not self._ensure_service():
            return
        category = self._selected()
        if category is None or category.id is None:
            show_info(self, "Выберите категорию (клик по карточке).")
            return
        if not ask_yes_no(self, f"Удалить категорию «{category.name}»?"):
            return
        try:
            self._cat_service.delete(category.id)
            self._selected_id = None
        except ValueError as exc:
            show_warning(self, str(exc))
            return
        self.refresh()

    def _ensure_service(self) -> bool:
        if self._cat_service is None:
            show_warning(self, "Сервис категорий не подключён.")
            return False
        return True
