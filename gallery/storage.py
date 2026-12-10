"""Хранилище изображений: файлы лежат на диске, в БД — только имя файла."""
import io
import uuid
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from gallery.exceptions import ImageProcessingError

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 МБ


@dataclass(frozen=True)
class ImageSource:
    """Источник картинки: либо путь к файлу (GUI), либо загруженные байты (web)."""

    path: Path | None = None
    data: bytes | None = None
    filename: str = ""

    @classmethod
    def from_path(cls, path) -> "ImageSource":
        return cls(path=Path(path))

    @classmethod
    def from_upload(cls, data: bytes, filename: str) -> "ImageSource":
        return cls(data=data, filename=filename)


class ImageStorage:
    """Сохраняет, проверяет и удаляет файлы изображений."""

    def __init__(self, directory) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def save(self, source: ImageSource) -> str:
        """Проверить изображение и сохранить под случайным именем. Вернуть имя файла."""
        if source.path is not None:
            path = Path(source.path)
            if not path.is_file():
                raise ImageProcessingError(f"Файл изображения не найден: {path}")
            try:
                data = path.read_bytes()
            except OSError as exc:
                raise ImageProcessingError(f"Не удалось прочитать файл: {exc}") from exc
            name = path.name
        else:
            data = source.data or b""
            name = source.filename

        extension = Path(name).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
            raise ImageProcessingError(f"Неподдерживаемый формат файла. Допустимо: {allowed}")
        if len(data) > MAX_IMAGE_BYTES:
            raise ImageProcessingError("Файл слишком большой (максимум 10 МБ)")
        try:
            with Image.open(io.BytesIO(data)) as img:
                img.verify()
        except Exception as exc:  # Pillow бросает разные типы ошибок
            raise ImageProcessingError("Файл не является корректным изображением") from exc

        filename = f"{uuid.uuid4().hex}{extension}"
        (self.directory / filename).write_bytes(data)
        return filename

    def path_of(self, filename: str | None) -> Path | None:
        """Полный путь к файлу или None, если файла нет."""
        if not filename:
            return None
        path = self.directory / Path(filename).name  # защита от «../»
        return path if path.is_file() else None

    def delete(self, filename: str | None) -> None:
        """Удалить файл; отсутствие файла — не ошибка."""
        if not filename:
            return
        try:
            (self.directory / Path(filename).name).unlink(missing_ok=True)
        except OSError:
            pass
