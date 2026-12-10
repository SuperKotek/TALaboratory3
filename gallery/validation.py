"""Проверка и нормализация данных произведения (не зависит от БД)."""
from datetime import datetime

from gallery.exceptions import InvalidArtworkDataError

MIN_YEAR = -3000
MAX_TITLE = 200
MAX_ARTIST = 150
MAX_SHORT = 100
MAX_DESCRIPTION = 2000


def validate_artwork_fields(title, artist, year, style="", hall="", description="") -> dict:
    """Вернуть очищенный словарь полей или выбросить InvalidArtworkDataError."""
    title = (title or "").strip()
    artist = (artist or "").strip()
    style = (style or "").strip()
    hall = (hall or "").strip()
    description = (description or "").strip()

    if not title:
        raise InvalidArtworkDataError("Название не может быть пустым")
    if len(title) > MAX_TITLE:
        raise InvalidArtworkDataError(f"Название длиннее {MAX_TITLE} символов")
    if not artist:
        raise InvalidArtworkDataError("Укажите художника")
    if len(artist) > MAX_ARTIST:
        raise InvalidArtworkDataError(f"Имя художника длиннее {MAX_ARTIST} символов")
    if len(style) > MAX_SHORT or len(hall) > MAX_SHORT:
        raise InvalidArtworkDataError(f"Стиль и зал — не длиннее {MAX_SHORT} символов")
    if len(description) > MAX_DESCRIPTION:
        raise InvalidArtworkDataError(f"Описание длиннее {MAX_DESCRIPTION} символов")

    try:
        year = int(str(year).strip())
    except (TypeError, ValueError):
        raise InvalidArtworkDataError("Год должен быть целым числом") from None
    max_year = datetime.now().year
    if not MIN_YEAR <= year <= max_year:
        raise InvalidArtworkDataError(f"Год должен быть в диапазоне {MIN_YEAR}…{max_year}")

    return {
        "title": title,
        "artist": artist,
        "year": year,
        "style": style,
        "hall": hall,
        "description": description,
    }
