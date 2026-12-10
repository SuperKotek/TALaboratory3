import pytest

from gallery.exceptions import GalleryError, InvalidArtworkDataError
from gallery.validation import validate_artwork_fields


def test_valid_fields_are_trimmed():
    result = validate_artwork_fields("  Крик ", " Мунк ", "1893", " Экспрессионизм ", "", "")
    assert result["title"] == "Крик"
    assert result["artist"] == "Мунк"
    assert result["year"] == 1893
    assert result["style"] == "Экспрессионизм"


@pytest.mark.parametrize("title,artist,year", [
    ("", "Мунк", 1893),
    ("   ", "Мунк", 1893),
    ("Крик", "", 1893),
    ("Крик", "Мунк", "abc"),
    ("Крик", "Мунк", ""),
    ("Крик", "Мунк", 99999),
    ("Крик", "Мунк", -99999),
    ("К" * 201, "Мунк", 1893),
])
def test_invalid_fields_raise_custom_error(title, artist, year):
    with pytest.raises(InvalidArtworkDataError):
        validate_artwork_fields(title, artist, year)


def test_custom_error_hierarchy():
    assert issubclass(InvalidArtworkDataError, GalleryError)
