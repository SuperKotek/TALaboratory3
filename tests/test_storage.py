import pytest

from gallery import storage
from gallery.exceptions import ImageProcessingError
from gallery.storage import ImageSource, ImageStorage


def test_save_upload_and_path(tmp_path, png_bytes):
    st = ImageStorage(tmp_path)
    name = st.save(ImageSource.from_upload(png_bytes, "pic.PNG"))
    assert name.endswith(".png")
    assert st.path_of(name).is_file()


def test_save_from_path(tmp_path, png_bytes):
    src = tmp_path / "src.png"
    src.write_bytes(png_bytes)
    st = ImageStorage(tmp_path / "store")
    assert st.path_of(st.save(ImageSource.from_path(src))) is not None


def test_missing_file(tmp_path):
    with pytest.raises(ImageProcessingError):
        ImageStorage(tmp_path).save(ImageSource.from_path(tmp_path / "nope.png"))


def test_bad_extension(tmp_path, png_bytes):
    with pytest.raises(ImageProcessingError):
        ImageStorage(tmp_path).save(ImageSource.from_upload(png_bytes, "x.exe"))


def test_corrupted_content(tmp_path):
    with pytest.raises(ImageProcessingError):
        ImageStorage(tmp_path).save(ImageSource.from_upload(b"not an image", "x.png"))


def test_too_large(tmp_path, png_bytes, monkeypatch):
    monkeypatch.setattr(storage, "MAX_IMAGE_BYTES", 10)
    with pytest.raises(ImageProcessingError):
        ImageStorage(tmp_path).save(ImageSource.from_upload(png_bytes, "x.png"))


def test_delete_is_safe(tmp_path, png_bytes):
    st = ImageStorage(tmp_path)
    name = st.save(ImageSource.from_upload(png_bytes, "x.png"))
    st.delete(name)
    st.delete(name)      # повторное удаление — не ошибка
    st.delete(None)
    assert st.path_of(name) is None


def test_path_traversal_is_blocked(tmp_path):
    outside = tmp_path / "secret.png"
    outside.write_bytes(b"x")
    st = ImageStorage(tmp_path / "store")
    assert st.path_of("../secret.png") is None
