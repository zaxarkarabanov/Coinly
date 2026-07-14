"""Экран «Настройки»: профиль, тема, валюта, CSV, демо-данные."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from coinly.seed import seed_demo_data
from coinly.services.csv_service import CsvService
from coinly.services.settings_service import CURRENCIES, CURRENCY_SYMBOLS, SettingsService
from coinly.ui.message import ask_yes_no, show_info, show_success, show_warning
from coinly.ui.widgets.page_header import PageHeader
from coinly import __version__


def _section(title: str) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("chartPanel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(12)
    label = QLabel(title)
    label.setObjectName("sectionTitle")
    layout.addWidget(label)
    return frame, layout


class SettingsPage(QWidget):
    """Настройки приложения. Сигналы — чтобы MainWindow применил тему/валюту."""

    theme_changed = Signal(str)
    currency_changed = Signal(str)
    data_changed = Signal()
    profile_changed = Signal()

    def __init__(
        self,
        settings_service: SettingsService | None = None,
        csv_service: CsvService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings_service
        self._csv = csv_service
        self._conn = getattr(csv_service, "_conn", None) if csv_service else None
        if self._conn is None and settings_service is not None:
            self._conn = getattr(settings_service._repo, "_conn", None)

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(20)

        root.addWidget(PageHeader("Настройки"))
        root.addWidget(self._build_profile())
        root.addWidget(self._build_appearance())
        root.addWidget(self._build_data())
        root.addWidget(self._build_about())
        root.addStretch()

        if self._settings is not None:
            self._load_values()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._settings is not None:
            self._load_values()

    def _build_profile(self) -> QFrame:
        box, layout = _section("Профиль")
        form = QFormLayout()
        form.setSpacing(10)

        self._display_name = QLineEdit()
        self._display_name.setPlaceholderText("Как вас показывать в сайдбаре")
        self._display_name.editingFinished.connect(self._on_name_saved)

        self._avatar_path = QLineEdit()
        self._avatar_path.setReadOnly(True)
        self._avatar_path.setPlaceholderText("Не выбран")

        pick = QPushButton("Выбрать фото…")
        pick.setCursor(Qt.CursorShape.PointingHandCursor)
        pick.clicked.connect(self._on_pick_avatar)
        clear = QPushButton("Сбросить")
        clear.setCursor(Qt.CursorShape.PointingHandCursor)
        clear.clicked.connect(self._on_clear_avatar)

        avatar_row = QHBoxLayout()
        avatar_row.addWidget(self._avatar_path, stretch=1)
        avatar_row.addWidget(pick)
        avatar_row.addWidget(clear)

        form.addRow("Имя:", self._display_name)
        form.addRow("Аватар:", avatar_row)
        layout.addLayout(form)
        return box

    def _build_appearance(self) -> QFrame:
        box, layout = _section("Внешний вид")
        form = QFormLayout()
        form.setSpacing(10)

        self._theme = QComboBox()
        self._theme.addItem("Светлая", "light")
        self._theme.addItem("Тёмная", "dark")
        self._theme.currentIndexChanged.connect(self._on_theme_changed)

        self._currency = QComboBox()
        for code in CURRENCIES:
            self._currency.addItem(f"{code} ({CURRENCY_SYMBOLS[code]})", code)
        self._currency.currentIndexChanged.connect(self._on_currency_changed)

        form.addRow("Тема:", self._theme)
        form.addRow("Валюта:", self._currency)
        layout.addLayout(form)
        return box

    def _build_data(self) -> QFrame:
        box, layout = _section("Данные")

        hint = QLabel(
            "CSV-формат: date, amount, category, type, description\n"
            "type — income или expense."
        )
        hint.setObjectName("pageDescription")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        row = QHBoxLayout()
        export_btn = QPushButton("Экспорт операций в CSV…")
        export_btn.setObjectName("primaryButton")
        export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        export_btn.clicked.connect(self._on_export)

        import_btn = QPushButton("Импорт операций из CSV…")
        import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        import_btn.clicked.connect(self._on_import)

        seed_btn = QPushButton("Заполнить демо-данные")
        seed_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        seed_btn.clicked.connect(self._on_seed)

        row.addWidget(export_btn)
        row.addWidget(import_btn)
        row.addWidget(seed_btn)
        row.addStretch()
        layout.addLayout(row)
        return box

    def _build_about(self) -> QFrame:
        box, layout = _section("О приложении")
        about = QLabel(f"Coinly — финансы под контролем\nВерсия {__version__}")
        about.setObjectName("pageDescription")
        layout.addWidget(about)
        return box

    def _load_values(self) -> None:
        assert self._settings is not None
        self._theme.blockSignals(True)
        self._currency.blockSignals(True)
        theme_idx = self._theme.findData(self._settings.get_theme())
        self._theme.setCurrentIndex(theme_idx if theme_idx >= 0 else 0)
        currency_idx = self._currency.findData(self._settings.get_currency())
        self._currency.setCurrentIndex(currency_idx if currency_idx >= 0 else 0)
        self._display_name.setText(self._settings.get_display_name())
        self._avatar_path.setText(self._settings.get_avatar_path())
        self._theme.blockSignals(False)
        self._currency.blockSignals(False)

    def _on_name_saved(self) -> None:
        if self._settings is None:
            return
        self._settings.set_display_name(self._display_name.text())
        self.profile_changed.emit()

    def _on_pick_avatar(self) -> None:
        if self._settings is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать аватар",
            str(Path.home()),
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if not path:
            return
        self._settings.set_avatar_path(path)
        self._avatar_path.setText(path)
        self.profile_changed.emit()

    def _on_clear_avatar(self) -> None:
        if self._settings is None:
            return
        self._settings.set_avatar_path("")
        self._avatar_path.clear()
        self.profile_changed.emit()

    def _on_theme_changed(self) -> None:
        if self._settings is None:
            return
        theme = self._theme.currentData()
        try:
            self._settings.set_theme(theme)
        except ValueError as exc:
            show_warning(self, str(exc))
            return
        self.theme_changed.emit(theme)

    def _on_currency_changed(self) -> None:
        if self._settings is None:
            return
        currency = self._currency.currentData()
        try:
            self._settings.set_currency(currency)
        except ValueError as exc:
            show_warning(self, str(exc))
            return
        self.currency_changed.emit(currency)

    def _on_export(self) -> None:
        if self._csv is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Экспорт операций",
            str(Path.home() / "coinly_transactions.csv"),
            "CSV (*.csv)",
        )
        if not path:
            return
        try:
            count = self._csv.export_transactions(path)
        except OSError as exc:
            show_warning(self, f"Не удалось сохранить файл:\n{exc}")
            return
        show_success(self, f"Экспортировано операций: {count}\n{path}")

    def _on_import(self) -> None:
        if self._csv is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Импорт операций",
            str(Path.home()),
            "CSV (*.csv)",
        )
        if not path:
            return
        try:
            count = self._csv.import_transactions(path)
        except (OSError, ValueError) as exc:
            show_warning(self, str(exc))
            return
        show_success(self, f"Импортировано операций: {count}")
        self.data_changed.emit()

    def _on_seed(self) -> None:
        if self._conn is None:
            show_warning(self, "Нет подключения к БД.")
            return
        if not ask_yes_no(self, "Добавить демо-операции и цели (для презентации)?"):
            return
        try:
            report = seed_demo_data(self._conn)
        except Exception as exc:  # noqa: BLE001
            show_warning(self, str(exc))
            return
        show_success(self, report)
        self.data_changed.emit()
