"""Собственные виджеты: предпросмотр картинки и столбчатый график активности."""
from datetime import date
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QWidget


class ImageLabel(QLabel):
    """Показывает картинку, масштабируя её под размер виджета."""

    def __init__(self, placeholder: str = "Нет изображения") -> None:
        super().__init__(placeholder)
        self._placeholder = placeholder
        self._pixmap: QPixmap | None = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(300, 170)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setFrameShape(QFrame.Shape.StyledPanel)

    def set_image(self, path: Path | str | None) -> None:
        self._pixmap = None
        if path:
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                self._pixmap = pixmap
        self._rescale()

    def has_image(self) -> bool:
        return self._pixmap is not None

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._rescale()

    def _rescale(self) -> None:
        if self._pixmap is None:
            self.setPixmap(QPixmap())
            self.setText(self._placeholder)
            return
        self.setPixmap(self._pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))


class ActivityChart(QWidget):
    """Простой столбчатый график «действий по дням»."""

    BAR_COLOUR = QColor("#7a5c99")

    def __init__(self) -> None:
        super().__init__()
        self._data: list[tuple[date, int]] = []
        self.setMinimumHeight(80)

    def set_data(self, data: list[tuple[date, int]]) -> None:
        self._data = list(data)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        text_colour = self.palette().text().color()
        area = self.rect().adjusted(6, 4, -6, -4)
        if not self._data:
            painter.setPen(text_colour)
            painter.drawText(area, Qt.AlignmentFlag.AlignCenter, "Нет данных")
            return

        count = len(self._data)
        peak = max(max(c for _, c in self._data), 1)
        label_h, value_h = 16, 14
        chart_h = max(area.height() - label_h - value_h, 10)
        slot = area.width() / count
        bar_w = slot * 0.55

        for i, (day, value) in enumerate(self._data):
            x = area.left() + i * slot + (slot - bar_w) / 2
            h = chart_h * value / peak
            y = area.top() + value_h + chart_h - h
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self.BAR_COLOUR)
            painter.drawRoundedRect(QRectF(x, y, bar_w, h), 3, 3)
            painter.setPen(text_colour)
            painter.drawText(QRectF(x - slot * 0.2, y - value_h, bar_w + slot * 0.4, value_h),
                             Qt.AlignmentFlag.AlignCenter, str(value))
            painter.drawText(QRectF(area.left() + i * slot, area.bottom() - label_h + 2, slot, label_h),
                             Qt.AlignmentFlag.AlignCenter, day.strftime("%d.%m"))
