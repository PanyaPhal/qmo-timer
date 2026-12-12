"""Reusable custom Qt widgets for crisp branding, smooth 60fps progress, and fades."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from PIL import Image
from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFontDatabase, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QSizePolicy, QWidget

from .config import (
    TIMER_BLUE_PRIMARY,
    TIMER_DARK_TRACK_BG,
    TIMER_GOLD,
    TIMER_TEST_CYAN,
    TIMER_TRACK_BG,
)


def resolve_font_family(candidates: Iterable[str], fallback: str = "Sans Serif") -> str:
    """Return the first installed font family from ``candidates``."""
    installed = set(QFontDatabase.families())
    for family in candidates:
        if family in installed:
            return family
    return fallback


def load_original_logo_pixmap(logo_path: Path) -> QPixmap:
    """Load an original competition logo preserving its exact design, colors, and proportions.

    - For transparent PNGs (e.g., DMU Cambodia): crops only outer transparent padding,
      leaving every artwork pixel completely untouched.
    - For near-white canvas assets (e.g., QMO PNG #FBFCFC or JCL JPEG #FEFCFD): crops
      only outer blank canvas padding and smoothly normalizes the uniform near-white
      canvas to transparent so no faint box appears on pure #FFFFFF backgrounds, while
      preserving every stroke, proportion, and brand color untouched.
    """
    if not logo_path.exists():
        return QPixmap()

    img = Image.open(logo_path).convert("RGBA")
    w, h = img.size
    pixels = img.load()
    assert pixels is not None

    corner_r, corner_g, corner_b, corner_a = pixels[0, 0]
    has_near_white_bg = corner_a > 240 and min(corner_r, corner_g, corner_b) >= 245
    bg_floor = min(corner_r, corner_g, corner_b)
    # Slightly wider tolerance for JPEG near-white background ringing (e.g. 244..255)
    bg_tol = 9 if logo_path.suffix.lower() in (".jpg", ".jpeg") else 3

    min_x, min_y = w, h
    max_x, max_y = 0, 0

    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            is_canvas = (a < 15) or (
                has_near_white_bg
                and r >= bg_floor - bg_tol
                and g >= bg_floor - bg_tol
                and b >= bg_floor - bg_tol
            )
            if not is_canvas:
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y

    if max_x <= min_x or max_y <= min_y:
        return QPixmap(str(logo_path))

    pad = 8
    left = max(0, min_x - pad)
    top = max(0, min_y - pad)
    right = min(w, max_x + 1 + pad)
    bottom = min(h, max_y + 1 + pad)

    cropped = img.crop((left, top, right, bottom))

    if has_near_white_bg:
        cpix = cropped.load()
        assert cpix is not None
        cw, ch = cropped.size
        low = 236
        threshold = max(low + 2, bg_floor - bg_tol)
        span = max(1, threshold - low)
        for y in range(ch):
            for x in range(cw):
                r, g, b, a = cpix[x, y]
                if r >= threshold and g >= threshold and b >= threshold:
                    cpix[x, y] = (255, 255, 255, 0)
                elif r >= low and g >= low and b >= low:
                    nr = min(255, low + round((r - low) * (255 - low) / span))
                    ng = min(255, low + round((g - low) * (255 - low) / span))
                    nb = min(255, low + round((b - low) * (255 - low) / span))
                    cpix[x, y] = (nr, ng, nb, a)

    raw = cropped.tobytes("raw", "RGBA")
    qimg = QImage(raw, cropped.width, cropped.height, cropped.width * 4, QImage.Format_RGBA8888)
    return QPixmap.fromImage(qimg.copy())


class LogoWidget(QWidget):
    """High-DPI crisp aspect-preserving widget for displaying an unmodified logo."""

    def __init__(self, pixmap: QPixmap, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap = pixmap
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    @property
    def aspect_ratio(self) -> float:
        if self._pixmap.isNull() or self._pixmap.height() == 0:
            return 2.0
        return self._pixmap.width() / float(self._pixmap.height())

    def sizeHint(self) -> QSize:
        if self._pixmap.isNull():
            return QSize(240, 120)
        return QSize(int(120 * self.aspect_ratio), 120)

    def paintEvent(self, event) -> None:  # noqa: N802
        if self._pixmap.isNull():
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        dpr = self.devicePixelRatioF()
        target_w = max(1, self.width())
        target_h = max(1, self.height())

        scaled = self._pixmap.scaled(
            int(target_w * dpr),
            int(target_h * dpr),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        scaled.setDevicePixelRatio(dpr)

        draw_w = scaled.width() / dpr
        draw_h = scaled.height() / dpr
        x = (target_w - draw_w) / 2.0
        y = (target_h - draw_h) / 2.0
        painter.drawPixmap(int(round(x)), int(round(y)), scaled)


class HairlineDivider(QWidget):
    """Crisp horizontal or vertical hairline divider."""

    def __init__(
        self,
        color: QColor | str,
        thickness: int = 1,
        orientation: Qt.Orientation = Qt.Horizontal,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._color = QColor(color) if isinstance(color, str) else color
        self._thickness = max(1, thickness)
        if orientation == Qt.Horizontal:
            self.setFixedHeight(self._thickness)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        else:
            self.setFixedWidth(self._thickness)
            self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), self._color)


class SmoothProgressBar(QWidget):
    """Sub-pixel smooth horizontal progress bar synchronized with the countdown engine."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        fill_color: str = TIMER_BLUE_PRIMARY,
        track_color: str = TIMER_TRACK_BG,
        test_fill_color: str | None = None,
    ) -> None:
        super().__init__(parent)
        self._progress: float = 1.0
        self._remaining_seconds: float = 90 * 60
        self._is_test_mode: bool = False
        self._bar_height: float = 12.0
        self._fill_color = QColor(fill_color)
        self._track_color = QColor(track_color)
        self._test_fill_color = QColor(test_fill_color) if test_fill_color else QColor(fill_color)
        self.setMinimumHeight(16)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_bar_height(self, height: float) -> None:
        self._bar_height = max(6.0, float(height))
        self.setFixedHeight(int(round(self._bar_height + 8)))
        self.update()

    def set_progress(
        self,
        progress: float,
        remaining_seconds: float,
        *,
        is_test_mode: bool = False,
    ) -> None:
        clamped = max(0.0, min(1.0, float(progress)))
        if (
            abs(clamped - self._progress) > 1e-6
            or abs(remaining_seconds - self._remaining_seconds) > 0.05
            or is_test_mode != self._is_test_mode
        ):
            self._progress = clamped
            self._remaining_seconds = remaining_seconds
            self._is_test_mode = is_test_mode
            self.update()

    def _active_fill_color(self) -> QColor:
        if self._is_test_mode:
            return self._test_fill_color
        return self._fill_color

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        w = float(self.width())
        h = float(self.height())
        bar_h = min(self._bar_height, h)
        y = (h - bar_h) / 2.0
        radius = bar_h / 2.0

        track_rect = QRectF(0.0, y, w, bar_h)
        track_path = QPainterPath()
        track_path.addRoundedRect(track_rect, radius, radius)
        painter.fillPath(track_path, self._track_color)

        fill_w = w * self._progress
        if fill_w > 0.5:
            painter.save()
            painter.setClipPath(track_path)
            fill_rect = QRectF(0.0, y, fill_w, bar_h)
            fill_path = QPainterPath()
            fill_path.addRoundedRect(fill_rect, min(radius, fill_w / 2.0), radius)
            painter.fillPath(fill_path, self._active_fill_color())
            painter.restore()


class FadeOverlay(QWidget):
    """Glitch-free snapshot cross-fade overlay for smooth page transitions."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._pixmap = QPixmap()
        self._opacity = 0.0
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.hide()

    def get_opacity(self) -> float:
        return self._opacity

    def set_opacity(self, value: float) -> None:
        self._opacity = max(0.0, min(1.0, float(value)))
        self.update()

    opacity = Property(float, get_opacity, set_opacity)

    def start_fade(self, snapshot: QPixmap, duration_ms: int = 340) -> None:
        self._pixmap = snapshot
        if self.parentWidget() is not None:
            self.setGeometry(self.parentWidget().rect())
        self._opacity = 1.0
        self.raise_()
        self.show()

        self._anim = QPropertyAnimation(self, b"opacity", self)
        self._anim.setDuration(duration_ms)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)
        self._anim.finished.connect(self.hide)
        self._anim.start()

    def paintEvent(self, event) -> None:  # noqa: N802
        if self._pixmap.isNull() or self._opacity <= 0.001:
            return
        painter = QPainter(self)
        painter.setOpacity(self._opacity)
        painter.drawPixmap(0, 0, self._pixmap)
