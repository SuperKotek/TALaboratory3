from gallery.bootstrap import build_service


def test_sqlite_file_in_missing_directory_is_created(tmp_path):
    """Регрессия: папка data/ не существовала, и SQLite не мог открыть файл БД."""
    db_file = tmp_path / "nested" / "dir" / "gallery.db"
    service = build_service("sqlite:///" + db_file.as_posix(), tmp_path / "images", seed=False)
    service.add_artwork("Крик", "Мунк", 1893)
    assert db_file.is_file()
    service.db.dispose()
