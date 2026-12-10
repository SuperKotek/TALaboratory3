import io

import pytest
from PIL import Image

from gallery.bootstrap import build_service


@pytest.fixture
def service(tmp_path):
    """Сервис на SQLite в памяти и временной папке для картинок."""
    svc = build_service("sqlite:///:memory:", tmp_path / "images", seed=False)
    yield svc
    svc.db.dispose()


@pytest.fixture
def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (24, 16), "red").save(buffer, format="PNG")
    return buffer.getvalue()
