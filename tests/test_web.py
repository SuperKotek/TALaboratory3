import pytest

pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from gallery.web.app import create_app  # noqa: E402

FORM = {"title": "Крик", "artist": "Эдвард Мунк", "year": "1893", "style": "Экспрессионизм", "hall": "Зал 3"}


@pytest.fixture
def client(service):
    return TestClient(create_app(service=service))


def test_index_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Виртуальная галерея искусства" in response.text


def test_add_artwork_with_image(client, service, png_bytes):
    response = client.post("/artworks", data=FORM, files={"image": ("a.png", png_bytes, "image/png")})
    assert response.status_code == 200          # редирект уже выполнен клиентом
    assert "Добавлено: Крик" in response.text
    art = service.list_artworks()[0]
    assert client.get(f"/media/{art.image_file}").status_code == 200
    assert f"/media/{art.image_file}" in response.text    # картинка показана на странице


def test_add_without_image(client, service):
    client.post("/artworks", data=FORM)
    assert service.count_artworks() == 1


def test_invalid_year_shows_error(client, service):
    response = client.post("/artworks", data={**FORM, "year": "abc"})
    assert "Год должен быть целым числом" in response.text
    assert service.count_artworks() == 0
    assert service.recent_logs(1)[0].action == "error"


def test_update_and_delete(client, service):
    client.post("/artworks", data=FORM)
    art_id = service.list_artworks()[0].id
    response = client.post(f"/artworks/{art_id}/update", data={**FORM, "title": "Новое"})
    assert "Сохранено: Новое" in response.text
    response = client.post(f"/artworks/{art_id}/delete")
    assert "Произведение удалено" in response.text
    assert service.count_artworks() == 0


def test_unknown_artwork_selected(client):
    response = client.get("/?selected=12345")
    assert response.status_code == 200
    assert "не найдено" in response.text


def test_delete_unknown_shows_error(client):
    assert "не найдено" in client.post("/artworks/777/delete").text


def test_export_and_api(client, service):
    client.post("/artworks", data=FORM)
    csv_response = client.get("/export.csv")
    assert csv_response.status_code == 200 and "Крик" in csv_response.text
    assert client.get("/api/artworks?q=мунк").json()[0]["title"] == "Крик"
    stats = client.get("/api/stats").json()
    assert stats["artworks"] == 1 and len(stats["activity"]) == 7


def test_about_page(client):
    assert client.get("/about").status_code == 200
