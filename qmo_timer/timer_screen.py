"""Page 3 — Minimalist Pure-White & Blue Participant Countdown Timer."""

from __future__ import annotations

import math

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter
from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget

from .config import (
    FONT_MONO_CANDIDATES,
    FONT_SANS_CANDIDATES,
    TIMER_BG,
    TIMER_BLUE_PRIMARY,
    TIMER_BLUE_SECONDARY,
    TIMER_PAUSED_AMBER,
    TIMER_PAUSED_TEXT,
    TIMER_RED_ALERT,
    TIMER_SILENCE_REMINDER,
    TIMER_TIMES_UP_TEXT,
    TIMER_TRACK_BG,
)
from .timer_engine import CompetitionSession, TimerState
from .widgets import SmoothProgressBar, resolve_font_family


class TimerScreen(QWidget):
    """Minimalist distraction-free participant-facing countdown timer.

    Displays on a pure white background:
    1. Large, bold countdown timer (blue normally; turns red at <= 10 seconds;
       shows "Times Up!" in red when reaching 0).
    2. Smooth horizontal blue progress bar synchronized with the countdown.
    3. Exact silence reminder text beneath the progress bar:
       "Please remain silent during the test"
    4. Subtle "Paused" indicator displayed below only while paused.
    """

    clicked = Signal()

    def __init__(
        self,
        session: CompetitionSession,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._session = session
        self._sans_family = resolve_font_family(FONT_SANS_CANDIDATES)
        self._mono_family = resolve_font_family(FONT_MONO_CANDIDATES)
        self._last_mode_key: tuple[bool, int] = (False, 0)

        self.setObjectName("TimerScreen")
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAutoFillBackground(True)
        self.setStyleSheet(f"QWidget#TimerScreen {{ background-color: {TIMER_BG}; }}")

        self._build_ui()

        # 60 FPS UI refresh timer; true remaining time comes from time.monotonic()
        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(16)
        self._tick_timer.timeout.connect(self.refresh_display)
        self._tick_timer.start()

        self.refresh_display()

    def _build_ui(self) -> None:
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(96, 64, 96, 64)
        self._root.setSpacing(0)

        self._root.addStretch(3)

        # 1. Large, bold countdown timer (or "Times Up!" at 0)
        self._countdown_label = QLabel("01:15:00")
        self._countdown_label.setAlignment(Qt.AlignCenter)
        self._countdown_label.setStyleSheet(
            f"color: {TIMER_BLUE_PRIMARY}; background: transparent;"
        )
        self._countdown_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self._root.addWidget(self._countdown_label)

        self._root.addSpacing(38)

        # 2. Horizontal blue progress bar decreasing smoothly
        self._progress_bar = SmoothProgressBar(
            self,
            fill_color=TIMER_BLUE_PRIMARY,
            track_color=TIMER_TRACK_BG,
            test_fill_color=TIMER_BLUE_PRIMARY,
        )
        self._root.addWidget(self._progress_bar)

        self._root.addSpacing(34)

        # 3. Exact silence reminder beneath the progress bar
        self._silence_label = QLabel(TIMER_SILENCE_REMINDER)
        self._silence_label.setAlignment(Qt.AlignCenter)
        self._silence_label.setStyleSheet(
            f"color: {TIMER_BLUE_SECONDARY}; background: transparent;"
        )
        self._root.addWidget(self._silence_label)

        self._root.addSpacing(18)

        # 4. "Paused" indicator — shown below only when paused (fixed height prevents layout shift)
        self._paused_label = QLabel("")
        self._paused_label.setAlignment(Qt.AlignCenter)
        self._paused_label.setStyleSheet(
            f"color: {TIMER_PAUSED_AMBER}; background: transparent;"
        )
        self._root.addWidget(self._paused_label)

        self._root.addStretch(3)

        self._apply_responsive_scale(1440, 900)

    def refresh_display(self) -> None:
        """Synchronize countdown text, colors, progress bar, and Paused state."""
        engine = self._session.active_engine
        state = engine.state
        remaining = engine.remaining_seconds

        if state == TimerState.FINISHED:
            display_text = TIMER_TIMES_UP_TEXT
            is_message = True
            text_color = TIMER_RED_ALERT
        else:
            display_text = engine.formatted_time()
            is_message = False
            displayed_whole = (
                int(round(engine.total_seconds))
                if state == TimerState.IDLE
                else math.ceil(remaining)
            )
            # Turn red once countdown hits 10 seconds remaining (after starting)
            if state != TimerState.IDLE and displayed_whole <= 10:
                text_color = TIMER_RED_ALERT
            else:
                text_color = TIMER_BLUE_PRIMARY

        mode_key = (is_message, len(display_text))
        if mode_key != self._last_mode_key:
            self._last_mode_key = mode_key
            self._apply_digit_font(is_message=is_message, char_count=len(display_text))

        self._countdown_label.setText(display_text)
        self._countdown_label.setStyleSheet(f"color: {text_color}; background: transparent;")

        self._paused_label.setText(TIMER_PAUSED_TEXT if state == TimerState.PAUSED else "")

        self._progress_bar.set_progress(
            engine.progress,
            remaining,
            is_test_mode=self._session.is_test_mode,
        )

    def _apply_digit_font(self, *, is_message: bool, char_count: int) -> None:
        w = max(640, self.width())
        h = max(480, self.height())
        margin_x = int(round(max(48, w * 0.08)))
        usable_w = max(420, w - 2 * margin_x)

        if is_message:
            font = QFont(self._sans_family)
            pt = min(usable_w * 0.125, h * 0.23)
            font.setPointSizeF(max(44.0, pt))
            font.setWeight(QFont.ExtraBold)
            font.setLetterSpacing(QFont.AbsoluteSpacing, max(2.0, pt * 0.03))
            self._countdown_label.setFont(font)
        else:
            width_factor = 0.145 if char_count >= 8 else 0.21
            pt = min(usable_w * width_factor, h * 0.29)
            font = QFont(self._mono_family)
            font.setPointSizeF(max(48.0, pt))
            font.setWeight(QFont.Bold)
            if hasattr(font, "setFeature") and hasattr(QFont, "Tag"):
                font.setFeature(QFont.Tag("zero"), 1)
            self._countdown_label.setFont(font)

    def _apply_responsive_scale(self, w: int, h: int) -> None:
        scale = min(w / 1440.0, h / 900.0)
        scale = max(0.58, min(2.3, scale))

        margin_x = int(round(max(48, w * 0.09)))
        margin_y = int(round(max(36, h * 0.06)))
        self._root.setContentsMargins(margin_x, margin_y, margin_x, margin_y)

        is_finished = self._session.active_engine.state == TimerState.FINISHED
        char_count = len(self._countdown_label.text()) or 8
        self._last_mode_key = (is_finished, char_count)
        self._apply_digit_font(is_message=is_finished, char_count=char_count)

        self._progress_bar.set_bar_height(max(10.0, 14.0 * scale))

        reminder_font = QFont(self._sans_family)
        reminder_font.setPointSizeF(max(13.0, 21.0 * scale))
        reminder_font.setWeight(QFont.DemiBold)
        reminder_font.setLetterSpacing(QFont.AbsoluteSpacing, 0.8 * scale)
        self._silence_label.setFont(reminder_font)

        paused_font = QFont(self._sans_family)
        paused_font.setPointSizeF(max(12.0, 19.0 * scale))
        paused_font.setWeight(QFont.Bold)
        paused_font.setLetterSpacing(QFont.AbsoluteSpacing, 1.8 * scale)
        self._paused_label.setFont(paused_font)
        self._paused_label.setFixedHeight(int(round(max(26, 36 * scale))))

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(TIMER_BG))

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._apply_responsive_scale(self.width(), self.height())

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)
