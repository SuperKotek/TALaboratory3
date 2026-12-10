"""Запуск десктопной версии (PySide6).

    python run_ui.py              # БД — файл SQLite в папке data/ (ничего ставить не надо)
    python run_ui.py --postgres   # БД — PostgreSQL из Docker (общая с веб-версией)
"""
import argparse
import logging
import sys

from gallery.bootstrap import build_service
from gallery.config import IMAGES_DIR, POSTGRES_URL, SQLITE_URL, get_database_url
from gallery.exceptions import GalleryError


def main() -> int:
    parser = argparse.ArgumentParser(description="Виртуальная галерея искусства — GUI")
    parser.add_argument("--postgres", action="store_true",
                        help="использовать PostgreSQL из docker-compose (как в веб-версии)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("Не установлен PySide6. Выполните: pip install -r requirements.txt")
        return 1

    url = get_database_url(POSTGRES_URL if args.postgres else SQLITE_URL)
    try:
        service = build_service(url, IMAGES_DIR)
    except GalleryError as exc:
        print(f"Ошибка запуска: {exc}")
        return 1

    from gallery.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    window = MainWindow(service)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
