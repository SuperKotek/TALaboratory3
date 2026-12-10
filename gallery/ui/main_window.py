"""Главное окно десктопной версии (PySide6)."""
from contextlib import contextmanager
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFileDialog, QFormLayout, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from gallery.exceptions import ExportError, GalleryError
from gallery.service import GalleryService
from gallery.storage import ImageSource
from gallery.ui.widgets import ActivityChart, ImageLabel

STYLES = ["Ренессанс", "Барокко", "Романтизм", "Импрессионизм", "Постимпрессионизм",
          "Экспрессионизм", "Сюрреализм", "Авангард", "Современное искусство"]

HELP_TEXT = (
    "• Выберите строку в таблице — справа появятся картина и её данные.\n"
    "• «Добавить» создаёт новую запись из полей формы (картинка выбирается кнопкой «Обзор…»).\n"
    "• «Сохранить» обновляет выбранную запись, «Удалить» — удаляет её.\n"
    "• «Новая запись» очищает форму.\n"
    "• Поиск над таблицей фильтрует по названию, художнику, стилю и залу.\n"
    "• Внизу: график числа действий за 7 дней и журнал активности.\n"
    "• Меню «Файл» → «Экспорт в CSV…» сохраняет таблицу в файл.\n"
    "• Горячие клавиши: Ctrl+N — новая запись, Ctrl+E — экспорт, F5 — обновить, Ctrl+Q — выход."
)


class MainWindow(QMainWindow):
    COLUMNS = ("ID", "Название", "Художник", "Год", "Стиль", "Зал")

    def __init__(self, service: GalleryService) -> None:
        super().__init__()
        self.service = service
        self._selected_id: int | None = None
        self._chosen_image: Path | None = None

        self.setWindowTitle("Виртуальная галерея искусства")
        self.resize(1180, 800)
        self._build_menu()
        self._build_ui()
        self.refresh_all()

    # ------------------------------------------------------------ построение UI
    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&Файл")
        self._add_action(file_menu, "Новая запись", self._clear_form, "Ctrl+N")
        self._add_action(file_menu, "Экспорт в CSV…", self._export_csv, "Ctrl+E")
        file_menu.addSeparator()
        self._add_action(file_menu, "Выход", self.close, "Ctrl+Q")

        view_menu = self.menuBar().addMenu("&Вид")
        self._add_action(view_menu, "Обновить", self.refresh_all, "F5")

        help_menu = self.menuBar().addMenu("&Справка")
        self._add_action(help_menu, "Краткая справка", self._show_help, "F1")
        self._add_action(help_menu, "О программе", self._show_about)

    def _add_action(self, menu, text, slot, shortcut=None) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(shortcut)
        action.triggered.connect(lambda _checked=False: slot())
        menu.addAction(action)
        return action

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        splitter = QSplitter(Qt.Orientation.Vertical)
        root.addWidget(splitter)
        splitter.addWidget(self._build_top())
        splitter.addWidget(self._build_bottom())
        splitter.setStretchFactor(0, 3)   # верх — ~3/4
        splitter.setStretchFactor(1, 1)   # низ (график + лог) — ~1/4
        splitter.setSizes([570, 190])

        self.statusBar().showMessage("Готово")

    def _build_top(self) -> QWidget:
        top = QWidget()
        layout = QHBoxLayout(top)
        layout.setContentsMargins(0, 0, 0, 0)

        # --- левая часть: поиск + таблица
        left = QVBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск по названию, художнику, стилю, залу…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.refresh_table)
        left.addWidget(self.search_edit)

        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(list(self.COLUMNS))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        for col, width in enumerate((45, 200, 160, 60, 150)):
            self.table.setColumnWidth(col, width)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        left.addWidget(self.table)

        self.count_label = QLabel("Произведений: 0")
        left.addWidget(self.count_label)
        layout.addLayout(left, 3)

        # --- правая часть: картинка + форма
        right = QVBoxLayout()
        self.preview = ImageLabel()
        right.addWidget(self.preview, 1)

        form_box = QGroupBox("Данные произведения")
        form = QFormLayout(form_box)
        self.title_edit = QLineEdit()
        self.artist_edit = QLineEdit()
        self.year_edit = QLineEdit()
        self.year_edit.setPlaceholderText("например, 1889")
        self.style_combo = QComboBox()
        self.style_combo.setEditable(True)
        self.style_combo.addItems(STYLES)
        self.style_combo.setCurrentText("")
        self.hall_edit = QLineEdit()
        self.description_edit = QPlainTextEdit()
        self.description_edit.setFixedHeight(54)
        form.addRow("Название:", self.title_edit)
        form.addRow("Художник:", self.artist_edit)
        form.addRow("Год:", self.year_edit)
        form.addRow("Стиль:", self.style_combo)
        form.addRow("Зал:", self.hall_edit)
        form.addRow("Описание:", self.description_edit)

        image_row = QHBoxLayout()
        self.image_label = QLabel("файл не выбран")
        browse = QPushButton("Обзор…")
        browse.clicked.connect(self._choose_image)
        image_row.addWidget(self.image_label, 1)
        image_row.addWidget(browse)
        form.addRow("Картинка:", image_row)
        right.addWidget(form_box)

        buttons = QGridLayout()
        self.add_button = QPushButton("Добавить")
        self.save_button = QPushButton("Сохранить")
        self.delete_button = QPushButton("Удалить")
        self.clear_button = QPushButton("Новая запись")
        self.add_button.clicked.connect(self._on_add)
        self.save_button.clicked.connect(self._on_save)
        self.delete_button.clicked.connect(self._on_delete)
        self.clear_button.clicked.connect(self._clear_form)
        buttons.addWidget(self.add_button, 0, 0)
        buttons.addWidget(self.save_button, 0, 1)
        buttons.addWidget(self.delete_button, 1, 0)
        buttons.addWidget(self.clear_button, 1, 1)
        right.addLayout(buttons)
        self.save_button.setEnabled(False)
        self.delete_button.setEnabled(False)

        side = QWidget()
        side.setLayout(right)
        side.setFixedWidth(390)
        right.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(side)
        return top

    def _build_bottom(self) -> QWidget:
        bottom = QWidget()
        layout = QHBoxLayout(bottom)
        layout.setContentsMargins(0, 0, 0, 0)

        chart_box = QGroupBox("Активность за 7 дней")
        chart_layout = QVBoxLayout(chart_box)
        chart_layout.setContentsMargins(4, 4, 4, 4)
        self.chart = ActivityChart()
        chart_layout.addWidget(self.chart)

        log_box = QGroupBox("Журнал активности")
        log_layout = QVBoxLayout(log_box)
        log_layout.setContentsMargins(4, 4, 4, 4)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        log_layout.addWidget(self.log_view)

        layout.addWidget(chart_box, 3)
        layout.addWidget(log_box, 4)
        return bottom

    # ------------------------------------------------------------ обработка ошибок
    @contextmanager
    def _errors(self):
        """Перехватывает собственные исключения и показывает их пользователю."""
        try:
            yield
        except GalleryError as exc:
            self._report_error(exc)

    def _report_error(self, exc: GalleryError) -> None:
        QMessageBox.warning(self, "Ошибка", str(exc))
        self.statusBar().showMessage(f"Ошибка: {exc}", 8000)
        try:
            self.service.log_event("error", str(exc))
            self.refresh_activity()
        except GalleryError:
            pass

    # ------------------------------------------------------------ обновление данных
    def refresh_all(self) -> None:
        self.refresh_table()
        with self._errors():
            self.refresh_activity()

    def refresh_table(self, *_args) -> None:
        with self._errors():
            items = self.service.list_artworks(self.search_edit.text())
            self.table.blockSignals(True)
            try:
                self.table.setRowCount(len(items))
                for row, art in enumerate(items):
                    values = (art.id, art.title, art.artist, art.year, art.style, art.hall)
                    for col, value in enumerate(values):
                        self.table.setItem(row, col, QTableWidgetItem(str(value)))
                    if art.id == self._selected_id:
                        self.table.selectRow(row)
            finally:
                self.table.blockSignals(False)
            self.count_label.setText(f"Произведений: {len(items)}")

    def refresh_activity(self) -> None:
        self.chart.set_data(self.service.activity_by_day(7))
        lines = [
            f"[{log.created_at:%d.%m %H:%M:%S}] {log.action:<7} {log.details}"
            for log in self.service.recent_logs(60)
        ]
        self.log_view.setPlainText("\n".join(lines))

    # ------------------------------------------------------------ форма
    def _form_values(self) -> dict:
        return {
            "title": self.title_edit.text(),
            "artist": self.artist_edit.text(),
            "year": self.year_edit.text(),
            "style": self.style_combo.currentText(),
            "hall": self.hall_edit.text(),
            "description": self.description_edit.toPlainText(),
        }

    def _image_source(self) -> ImageSource | None:
        return ImageSource.from_path(self._chosen_image) if self._chosen_image else None

    def _fill_form(self, art) -> None:
        self._selected_id = art.id
        self.title_edit.setText(art.title)
        self.artist_edit.setText(art.artist)
        self.year_edit.setText(str(art.year))
        self.style_combo.setCurrentText(art.style)
        self.hall_edit.setText(art.hall)
        self.description_edit.setPlainText(art.description)
        self._chosen_image = None
        self.image_label.setText(art.image_file or "файл не выбран")
        self.preview.set_image(self.service.image_path(art))
        self.save_button.setEnabled(True)
        self.delete_button.setEnabled(True)

    def _clear_form(self) -> None:
        self._selected_id = None
        self._chosen_image = None
        for edit in (self.title_edit, self.artist_edit, self.year_edit, self.hall_edit):
            edit.clear()
        self.style_combo.setCurrentText("")
        self.description_edit.clear()
        self.image_label.setText("файл не выбран")
        self.preview.set_image(None)
        self.save_button.setEnabled(False)
        self.delete_button.setEnabled(False)
        self.table.clearSelection()

    def _choose_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Выбор изображения", "", "Изображения (*.png *.jpg *.jpeg *.bmp *.gif *.webp)")
        if path:
            self._chosen_image = Path(path)
            self.image_label.setText(self._chosen_image.name)
            self.preview.set_image(path)

    # ------------------------------------------------------------ слоты
    def _on_selection_changed(self) -> None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        artwork_id = int(self.table.item(rows[0].row(), 0).text())
        with self._errors():
            art = self.service.get_artwork(artwork_id, log_view=True)
            self._fill_form(art)
            self.refresh_activity()

    def _on_add(self) -> None:
        with self._errors():
            art = self.service.add_artwork(**self._form_values(), image=self._image_source())
            self._selected_id = art.id
            self.refresh_all()
            self._fill_form(art)
            self.statusBar().showMessage(f"Добавлено: {art.title}", 5000)

    def _on_save(self) -> None:
        if self._selected_id is None:
            return
        with self._errors():
            art = self.service.update_artwork(
                self._selected_id, **self._form_values(), image=self._image_source())
            self.refresh_all()
            self._fill_form(art)
            self.statusBar().showMessage(f"Сохранено: {art.title}", 5000)

    def _on_delete(self) -> None:
        if self._selected_id is None:
            return
        answer = QMessageBox.question(self, "Удаление", "Удалить выбранное произведение?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        with self._errors():
            self.service.delete_artwork(self._selected_id)
            self._clear_form()
            self.refresh_all()
            self.statusBar().showMessage("Произведение удалено", 5000)

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт в CSV", "gallery.csv", "CSV (*.csv)")
        if not path:
            return
        with self._errors():
            try:
                Path(path).write_text(self.service.export_csv(), encoding="utf-8-sig")
            except OSError as exc:
                raise ExportError(f"Не удалось сохранить файл: {exc}") from exc
            self.service.log_event("export", f"Экспорт в {Path(path).name}")
            self.refresh_activity()
            self.statusBar().showMessage(f"Экспортировано в {path}", 5000)

    def _show_help(self) -> None:
        QMessageBox.information(self, "Краткая справка", HELP_TEXT)

    def _show_about(self) -> None:
        QMessageBox.about(
            self, "О программе",
            "<b>Виртуальная галерея искусства</b><br>Лабораторная работа: ООП, GUI, БД, тесты.<br>"
            "PySide6 + SQLAlchemy. Изображения в демо-данных — сгенерированные заглушки.")
