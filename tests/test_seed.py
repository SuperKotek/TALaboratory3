from gallery.seed import SAMPLES, make_placeholder_png, seed_if_empty


def test_placeholder_is_deterministic_png():
    first = make_placeholder_png("Крик")
    assert first[:8] == b"\x89PNG\r\n\x1a\n"
    assert first == make_placeholder_png("Крик")
    assert first != make_placeholder_png("Мона Лиза")


def test_seed_adds_once_with_images(service):
    seed_if_empty(service)
    seed_if_empty(service)   # повторный вызов ничего не дублирует
    items = service.list_artworks()
    assert len(items) == len(SAMPLES)
    assert all(service.image_path(a) for a in items)
