"""Сборка сервиса: БД + хранилище картинок + (опционально) демо-данные."""
from gallery.database import Database
from gallery.seed import seed_if_empty
from gallery.service import GalleryService
from gallery.storage import ImageStorage


def build_service(database_url: str, images_dir, seed: bool = True) -> GalleryService:
    db = Database(database_url)
    db.create_schema()
    service = GalleryService(db, ImageStorage(images_dir))
    if seed:
        seed_if_empty(service)
    return service
