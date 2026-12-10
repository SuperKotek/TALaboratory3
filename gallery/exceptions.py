"""Собственные исключения приложения «Виртуальная галерея искусства»."""


class GalleryError(Exception):
    """Базовое исключение приложения. Все остальные наследуются от него."""


class InvalidArtworkDataError(GalleryError):
    """Некорректные данные произведения (пустое название, неверный год и т. д.)."""


class ArtworkNotFoundError(GalleryError):
    """Произведение с указанным идентификатором отсутствует в базе."""

    def __init__(self, artwork_id: int) -> None:
        super().__init__(f"Произведение с id={artwork_id} не найдено")
        self.artwork_id = artwork_id


class ImageProcessingError(GalleryError):
    """Файл изображения не найден, слишком большой или повреждён."""


class DatabaseConnectionError(GalleryError):
    """Ошибка при работе с базой данных (недоступна, не создана схема и т. п.)."""


class ExportError(GalleryError):
    """Не удалось записать файл экспорта."""
