"""Подключение к БД (SQLite или PostgreSQL — определяется URL)."""
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from gallery.exceptions import DatabaseConnectionError
from gallery.models import Base


class Database:
    """Обёртка над engine/сессиями; переводит ошибки SQLAlchemy в наши исключения."""

    def __init__(self, url: str) -> None:
        self.url = url
        options: dict = {}
        if url.startswith("sqlite"):
            self._ensure_sqlite_dir(url)
            options["connect_args"] = {"check_same_thread": False}
            if ":memory:" in url or url in ("sqlite://", "sqlite:///"):
                options["poolclass"] = StaticPool  # одна общая память для всех потоков
        else:
            options["pool_pre_ping"] = True
        self.engine = create_engine(url, **options)
        self._session_factory = sessionmaker(self.engine, expire_on_commit=False)

    @staticmethod
    def _ensure_sqlite_dir(url: str) -> None:
        """SQLite сам не создаёт папки: создаём каталог под файл БД."""
        database = make_url(url).database
        if database and database != ":memory:":
            Path(database).parent.mkdir(parents=True, exist_ok=True)

    def create_schema(self) -> None:
        """Создать таблицы, если их ещё нет."""
        try:
            Base.metadata.create_all(self.engine)
        except (SQLAlchemyError, UnicodeDecodeError) as exc:
            # UnicodeDecodeError: psycopg2 на русской Windows не может прочитать
            # локализованное (cp1251) сообщение сервера/ОС об ошибке подключения.
            target = self.engine.url.render_as_string(hide_password=True)
            hint = ""
            if not self.url.startswith("sqlite"):
                hint = (" Проверьте, что контейнер запущен (docker compose up -d db; docker compose ps) "
                        "и что порт в DATABASE_URL совпадает с портом контейнера — "
                        "возможно, он занят другим PostgreSQL.")
            reason = ""
            if isinstance(exc, SQLAlchemyError) and getattr(exc, "orig", None) is not None:
                reason = f" Причина: {exc.orig}."
            raise DatabaseConnectionError(
                f"Не удалось подключиться к базе данных ({target}).{reason}{hint}"
            ) from exc

    @contextmanager
    def session(self):
        """Сессия с автоматическим commit/rollback."""
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except (SQLAlchemyError, UnicodeDecodeError) as exc:
            session.rollback()
            raise DatabaseConnectionError(f"Ошибка базы данных: {exc.__class__.__name__}") from exc
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def dispose(self) -> None:
        self.engine.dispose()
