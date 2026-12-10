"""Настройки приложения. Любое значение можно переопределить переменной окружения."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("GALLERY_DATA_DIR", BASE_DIR / "data"))
IMAGES_DIR = DATA_DIR / "images"

# Десктопная версия по умолчанию использует файл SQLite (ничего ставить не нужно).
SQLITE_URL = "sqlite:///" + (DATA_DIR / "gallery.db").as_posix()

# Веб-версия по умолчанию использует PostgreSQL из docker-compose.yml.
POSTGRES_URL = "postgresql+psycopg2://gallery:gallery@localhost:5433/gallery"


def get_database_url(default: str) -> str:
    """Вернуть DATABASE_URL из окружения или значение по умолчанию."""
    return os.getenv("DATABASE_URL", default)
