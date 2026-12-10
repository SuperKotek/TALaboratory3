"""Бизнес-логика галереи: CRUD произведений, журнал активности, статистика, экспорт."""
import csv
import io
import logging
from collections import Counter
from datetime import date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy import func, select

from gallery.database import Database
from gallery.exceptions import ArtworkNotFoundError
from gallery.models import ActivityLog, Artwork
from gallery.storage import ImageSource, ImageStorage
from gallery.validation import validate_artwork_fields

logger = logging.getLogger("gallery")


class GalleryService:
    """Единая точка работы с данными; используется и GUI, и веб-версией."""

    def __init__(self, db: Database, images: ImageStorage) -> None:
        self.db = db
        self.images = images

    # ---------- произведения ----------
    def add_artwork(self, title, artist, year, style="", hall="", description="",
                    image: ImageSource | None = None) -> Artwork:
        fields = validate_artwork_fields(title, artist, year, style, hall, description)
        image_file = self.images.save(image) if image else None
        try:
            with self.db.session() as session:
                artwork = Artwork(**fields, image_file=image_file)
                session.add(artwork)
                session.flush()
                self._log(session, "add", f"Добавлено: «{artwork.title}» — {artwork.artist}")
            return artwork
        except Exception:
            self.images.delete(image_file)
            raise

    def update_artwork(self, artwork_id: int, title, artist, year, style="", hall="",
                       description="", image: ImageSource | None = None) -> Artwork:
        fields = validate_artwork_fields(title, artist, year, style, hall, description)
        new_file = self.images.save(image) if image else None
        old_file = None
        try:
            with self.db.session() as session:
                artwork = self._get(session, artwork_id)
                for key, value in fields.items():
                    setattr(artwork, key, value)
                if new_file:
                    old_file, artwork.image_file = artwork.image_file, new_file
                self._log(session, "update", f"Изменено: «{artwork.title}»")
        except Exception:
            self.images.delete(new_file)
            raise
        self.images.delete(old_file)
        return artwork

    def delete_artwork(self, artwork_id: int) -> None:
        with self.db.session() as session:
            artwork = self._get(session, artwork_id)
            image_file, title = artwork.image_file, artwork.title
            session.delete(artwork)
            self._log(session, "delete", f"Удалено: «{title}»")
        self.images.delete(image_file)

    def get_artwork(self, artwork_id: int, log_view: bool = False) -> Artwork:
        with self.db.session() as session:
            artwork = self._get(session, artwork_id)
            if log_view:
                self._log(session, "view", f"Просмотр: «{artwork.title}»")
            return artwork

    def list_artworks(self, query: str = "") -> list[Artwork]:
        with self.db.session() as session:
            items = list(session.scalars(select(Artwork).order_by(Artwork.id)))
        needle = (query or "").strip().casefold()
        if not needle:
            return items
        return [
            a for a in items
            if needle in " ".join((a.title, a.artist, a.style, a.hall)).casefold()
        ]

    def count_artworks(self) -> int:
        with self.db.session() as session:
            return session.scalar(select(func.count()).select_from(Artwork)) or 0

    def image_path(self, artwork: Artwork) -> Path | None:
        return self.images.path_of(artwork.image_file)

    # ---------- журнал и статистика ----------
    def log_event(self, action: str, details: str = "") -> None:
        with self.db.session() as session:
            self._log(session, action, details)

    def recent_logs(self, limit: int = 50) -> list[ActivityLog]:
        with self.db.session() as session:
            stmt = select(ActivityLog).order_by(ActivityLog.id.desc()).limit(limit)
            return list(session.scalars(stmt))

    def activity_by_day(self, days: int = 7) -> list[tuple[date, int]]:
        """Количество действий за каждый из последних `days` дней (включая сегодня)."""
        first_day = date.today() - timedelta(days=days - 1)
        start = datetime.combine(first_day, time.min)
        with self.db.session() as session:
            stamps = list(session.scalars(
                select(ActivityLog.created_at).where(ActivityLog.created_at >= start)
            ))
        counter = Counter(stamp.date() for stamp in stamps)
        return [
            (first_day + timedelta(days=i), counter.get(first_day + timedelta(days=i), 0))
            for i in range(days)
        ]

    # ---------- экспорт ----------
    def export_csv(self) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=";")
        writer.writerow(["ID", "Название", "Художник", "Год", "Стиль", "Зал", "Описание"])
        for a in self.list_artworks():
            writer.writerow([a.id, a.title, a.artist, a.year, a.style, a.hall, a.description])
        return buffer.getvalue()

    # ---------- служебное ----------
    @staticmethod
    def _get(session, artwork_id: int) -> Artwork:
        artwork = session.get(Artwork, artwork_id)
        if artwork is None:
            raise ArtworkNotFoundError(artwork_id)
        return artwork

    @staticmethod
    def _log(session, action: str, details: str) -> None:
        session.add(ActivityLog(action=action, details=details[:500]))
        logger.info("%s: %s", action, details)
