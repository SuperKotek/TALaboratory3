"""Начальные данные. Картинки — сгенерированные абстрактные заглушки (не репродукции)."""
import io
import random
from typing import TYPE_CHECKING

from PIL import Image, ImageDraw

from gallery.storage import ImageSource

if TYPE_CHECKING:
    from gallery.service import GalleryService

SAMPLES = [
    ("Звёздная ночь", "Винсент Ван Гог", 1889, "Постимпрессионизм", "Зал 1",
     "Вид из окна лечебницы Сен-Реми перед рассветом."),
    ("Мона Лиза", "Леонардо да Винчи", 1503, "Высокое Возрождение", "Зал 2",
     "Портрет Лизы Герардини, известный своей загадочной улыбкой."),
    ("Постоянство памяти", "Сальвадор Дали", 1931, "Сюрреализм", "Зал 3",
     "Мягкие часы на пустынном пейзаже."),
    ("Девятый вал", "Иван Айвазовский", 1850, "Романтизм", "Зал 4",
     "Люди на обломках мачты после бури."),
    ("Крик", "Эдвард Мунк", 1893, "Экспрессионизм", "Зал 3",
     "Одна из самых узнаваемых картин об экзистенциальной тревоге."),
    ("Чёрный квадрат", "Казимир Малевич", 1915, "Супрематизм", "Зал 5",
     "Программное произведение русского авангарда."),
]


def make_placeholder_png(seed_text: str, size=(640, 420)) -> bytes:
    """Нарисовать абстрактную картинку-заглушку, детерминированно по тексту."""
    rnd = random.Random(seed_text)
    width, height = size
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    c1 = tuple(rnd.randint(30, 220) for _ in range(3))
    c2 = tuple(rnd.randint(30, 220) for _ in range(3))
    for y in range(height):
        t = y / height
        draw.line([(0, y), (width, y)], fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    for _ in range(14):
        x0, y0 = rnd.randint(0, width - 60), rnd.randint(0, height - 60)
        x1, y1 = x0 + rnd.randint(30, 200), y0 + rnd.randint(30, 160)
        colour = tuple(rnd.randint(20, 240) for _ in range(3))
        if rnd.random() < 0.5:
            draw.ellipse([x0, y0, x1, y1], fill=colour)
        else:
            draw.rectangle([x0, y0, x1, y1], fill=colour)
    draw.rectangle([0, 0, width - 1, height - 1], outline=(214, 188, 120), width=14)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def seed_if_empty(service: "GalleryService") -> None:
    """Добавить демонстрационные произведения, если база пуста."""
    if service.count_artworks() > 0:
        return
    for title, artist, year, style, hall, description in SAMPLES:
        image = ImageSource.from_upload(make_placeholder_png(title), "placeholder.png")
        service.add_artwork(title, artist, year, style, hall, description, image)
