from datetime import date

import pytest

from gallery.exceptions import ArtworkNotFoundError, ImageProcessingError, InvalidArtworkDataError
from gallery.storage import ImageSource


def add(service, title="Крик", artist="Эдвард Мунк", year=1893, **kw):
    return service.add_artwork(title, artist, year, **kw)


def test_add_and_get(service):
    art = add(service, style="Экспрессионизм", hall="Зал 3")
    loaded = service.get_artwork(art.id)
    assert (loaded.title, loaded.year, loaded.hall) == ("Крик", 1893, "Зал 3")
    assert service.count_artworks() == 1


def test_add_with_image_and_preview_path(service, png_bytes):
    art = add(service, image=ImageSource.from_upload(png_bytes, "a.png"))
    assert art.image_file
    assert service.image_path(art).is_file()


def test_add_invalid_does_not_write(service):
    with pytest.raises(InvalidArtworkDataError):
        add(service, title="")
    assert service.count_artworks() == 0


def test_bad_image_prevents_creation(service):
    with pytest.raises(ImageProcessingError):
        add(service, image=ImageSource.from_upload(b"junk", "a.png"))
    assert service.count_artworks() == 0


def test_update_changes_fields_and_replaces_image(service, png_bytes):
    art = add(service, image=ImageSource.from_upload(png_bytes, "a.png"))
    old_path = service.image_path(art)
    updated = service.update_artwork(art.id, "Новое", "Другой", "1900",
                                     image=ImageSource.from_upload(png_bytes, "b.png"))
    assert (updated.title, updated.year) == ("Новое", 1900)
    assert not old_path.exists()
    assert service.image_path(updated).is_file()


def test_update_unknown_id(service):
    with pytest.raises(ArtworkNotFoundError):
        service.update_artwork(999, "A", "B", 1900)


def test_delete_removes_row_and_image(service, png_bytes):
    art = add(service, image=ImageSource.from_upload(png_bytes, "a.png"))
    path = service.image_path(art)
    service.delete_artwork(art.id)
    assert service.count_artworks() == 0
    assert not path.exists()
    with pytest.raises(ArtworkNotFoundError):
        service.get_artwork(art.id)


def test_search_is_case_insensitive_for_cyrillic(service):
    add(service, title="Звёздная ночь", artist="Винсент Ван Гог")
    add(service, title="Крик", artist="Эдвард Мунк")
    assert [a.title for a in service.list_artworks("ван гог")] == ["Звёздная ночь"]
    assert [a.title for a in service.list_artworks("КРИК")] == ["Крик"]
    assert len(service.list_artworks("")) == 2


def test_activity_log_records_actions(service):
    art = add(service)
    service.get_artwork(art.id, log_view=True)
    service.update_artwork(art.id, "Крик 2", "Мунк", 1893)
    service.delete_artwork(art.id)
    actions = [log.action for log in service.recent_logs()]
    assert actions == ["delete", "update", "view", "add"]   # новые записи — первыми


def test_recent_logs_limit(service):
    for _ in range(5):
        service.log_event("view", "x")
    assert len(service.recent_logs(3)) == 3


def test_activity_by_day(service):
    add(service)
    service.log_event("error", "тест")
    stats = service.activity_by_day(7)
    assert len(stats) == 7
    assert stats[-1] == (date.today(), 2)
    assert sum(count for _, count in stats[:-1]) == 0


def test_export_csv(service):
    add(service, description="О картине")
    lines = service.export_csv().strip().splitlines()
    assert lines[0].startswith("ID;Название;Художник")
    assert "Крик" in lines[1]
