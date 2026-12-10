import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from gallery.ui.main_window import MainWindow  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp, service, monkeypatch):
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    win = MainWindow(service)
    win.warnings = warnings
    return win


def fill(win, title="Крик", artist="Мунк", year="1893"):
    win.title_edit.setText(title)
    win.artist_edit.setText(artist)
    win.year_edit.setText(year)


def test_add_via_form_updates_table_and_log(window, service):
    fill(window)
    window.add_button.click()
    assert service.count_artworks() == 1
    assert window.table.rowCount() == 1
    assert "add" in window.log_view.toPlainText()


def test_invalid_year_shows_warning(window, service):
    fill(window, year="не число")
    window.add_button.click()
    assert window.warnings == ["Год должен быть целым числом"]
    assert service.count_artworks() == 0


def test_select_row_fills_form_and_enables_buttons(window, service):
    service.add_artwork("Мона Лиза", "Леонардо", 1503)
    window.refresh_all()
    window.table.selectRow(0)
    assert window.title_edit.text() == "Мона Лиза"
    assert window.save_button.isEnabled() and window.delete_button.isEnabled()


def test_delete_selected(window, service):
    service.add_artwork("Мона Лиза", "Леонардо", 1503)
    window.refresh_all()
    window.table.selectRow(0)
    window.delete_button.click()
    assert service.count_artworks() == 0
    assert window.table.rowCount() == 0


def test_search_filters_table(window, service):
    service.add_artwork("Крик", "Мунк", 1893)
    service.add_artwork("Мона Лиза", "Леонардо", 1503)
    window.refresh_all()
    window.search_edit.setText("мунк")
    assert window.table.rowCount() == 1
