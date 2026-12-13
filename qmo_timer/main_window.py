"""Application windows coordinating Single-Window 3-page flow and Dual-Window Projector mode."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent, QKeyEvent
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox, QStackedWidget, QWidget

from .config import COMPETITION_FULL_TITLE, CompetitionCategory, DEFAULT_CATEGORY_CODE, get_category
from .organizer_screen import OrganizerScreen
from .poster_screen import PosterScreen
from .timer_engine import CompetitionSession, TimerState
from .timer_screen import TimerScreen
from .widgets import FadeOverlay


class ParticipantWindow(QMainWindow):
    """Separate distraction-free Projector / Participant Window (Poster & Timer only).

    Displays ZERO organizer controls. Controlled seamlessly from the Organizer Window
    on the operator's screen, while also allowing click-anywhere poster transitions.
    """

    poster_clicked = Signal()
    pause_resume_shortcut = Signal()
    reset_shortcut = Signal()
    closed = Signal()

    def __init__(self, session: CompetitionSession) -> None:
        super().__init__()
        self._session = session
        self.setWindowTitle(f"{COMPETITION_FULL_TITLE} — Participant Display")
        self.setMinimumSize(960, 540)
        self.resize(1280, 720)

        self._stack = QStackedWidget(self)
        self.setCentralWidget(self._stack)

        self.poster_screen = PosterScreen(session.category, self._stack)
        self.timer_screen = TimerScreen(session, self._stack)

        self._stack.addWidget(self.poster_screen)
        self._stack.addWidget(self.timer_screen)
        self._stack.setCurrentWidget(self.poster_screen)

        self._fade_overlay = FadeOverlay(self._stack)
        self.poster_screen.clicked.connect(self.poster_clicked.emit)
        self.timer_screen.clicked.connect(self.pause_resume_shortcut.emit)

    @property
    def current_page_name(self) -> str:
        if self._stack.currentWidget() is self.poster_screen:
            return f"Poster ({self._session.category.display_label})"
        if self._session.is_test_mode:
            return "Timer (10s Test Mode)"
        return f"Timer ({self._session.category.display_label})"

    def _transition_to(self, target: QWidget) -> None:
        if self._stack.currentWidget() is target:
            return
        snapshot = self._stack.grab()
        self._stack.setCurrentWidget(target)
        self._fade_overlay.start_fade(snapshot, duration_ms=340)

    def show_poster(self) -> None:
        self.poster_screen.set_category(self._session.category)
        self._transition_to(self.poster_screen)

    def show_timer(self) -> None:
        self.timer_screen.refresh_display()
        self._transition_to(self.timer_screen)

    def move_to_screen(self, screen_index: int, *, fullscreen: bool = True) -> None:
        screens = QApplication.screens()
        if not screens:
            return
        idx = max(0, min(screen_index, len(screens) - 1))
        geo = screens[idx].geometry()
        self.setGeometry(geo)
        if fullscreen and len(screens) > 1:
            self.showFullScreen()
        elif fullscreen and screen_index > 0:
            self.showFullScreen()
        else:
            # On a single-monitor setup, open as a crisp non-blocking window so
            # the organizer window remains accessible side-by-side (F11 for fullscreen).
            self.resize(min(1280, geo.width() - 80), min(720, geo.height() - 100))
            self.move(geo.x() + 40, geo.y() + 40)
            self.show()

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "_fade_overlay") and self._fade_overlay.isVisible():
            self._fade_overlay.setGeometry(self._stack.rect())

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        if key == Qt.Key_F11:
            self.toggle_fullscreen()
            event.accept()
            return
        if key == Qt.Key_Left:
            self.show_poster()
            event.accept()
            return
        if key == Qt.Key_Right:
            if self._stack.currentWidget() is self.poster_screen:
                self.poster_clicked.emit()
            else:
                self.show_timer()
            event.accept()
            return
        if key == Qt.Key_Escape and self.isFullScreen():
            self.showNormal()
            event.accept()
            return
        if key == Qt.Key_Space:
            if self._stack.currentWidget() is self.poster_screen:
                self.poster_clicked.emit()
            else:
                self.pause_resume_shortcut.emit()
            event.accept()
            return
        if key == Qt.Key_R and self._stack.currentWidget() is self.timer_screen:
            self.reset_shortcut.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self.closed.emit()
        super().closeEvent(event)


class MainWindow(QMainWindow):
    """Primary Organizer Window hosting the 3-page workflow & optional Dual-Window projector."""

    def __init__(
        self,
        *,
        initial_category: str = DEFAULT_CATEGORY_CODE,
        start_fullscreen: bool = False,
        start_dual_display: bool = False,
    ) -> None:
        super().__init__()
        self.session = CompetitionSession(initial_category)
        self.participant_window: ParticipantWindow | None = None

        self.setWindowTitle(f"{COMPETITION_FULL_TITLE} — Organizer & Countdown Timer")
        self.setMinimumSize(1024, 660)
        self.resize(1360, 840)

        self._stack = QStackedWidget(self)
        self.setCentralWidget(self._stack)

        # Three clearly defined pages
        self.organizer_screen = OrganizerScreen(self.session, self._stack)
        self.poster_screen = PosterScreen(self.session.category, self._stack)
        self.timer_screen = TimerScreen(self.session, self._stack)

        self._stack.addWidget(self.organizer_screen)
        self._stack.addWidget(self.poster_screen)
        self._stack.addWidget(self.timer_screen)
        self._stack.setCurrentWidget(self.organizer_screen)

        self._fade_overlay = FadeOverlay(self._stack)

        self._connect_signals()
        self._sync_all_views()

        if start_fullscreen and not start_dual_display:
            self.showFullScreen()
        else:
            self.show()

        if start_dual_display:
            screens = QApplication.screens()
            target_idx = 1 if len(screens) > 1 else 0
            self.open_projector_window(target_idx)

    def _connect_signals(self) -> None:
        self.organizer_screen.category_selected.connect(self.handle_category_selection)
        self.organizer_screen.continue_to_poster.connect(self.go_to_poster)
        self.organizer_screen.show_timer_requested.connect(self.go_to_timer_from_organizer)
        self.organizer_screen.start_requested.connect(self.start_timer)
        self.organizer_screen.pause_requested.connect(self.pause_timer)
        self.organizer_screen.resume_requested.connect(self.resume_timer)
        self.organizer_screen.reset_requested.connect(self.reset_timer_with_confirmation)
        self.organizer_screen.test_timer_requested.connect(self.start_test_timer)
        self.organizer_screen.exit_test_mode_requested.connect(self.exit_test_mode)
        self.organizer_screen.dual_display_toggled.connect(self.toggle_projector_window)
        self.organizer_screen.fullscreen_toggle_requested.connect(self.toggle_fullscreen)

        # Clicking anywhere on the Poster transitions to Timer; clicking Timer toggles Play/Pause
        self.poster_screen.clicked.connect(self.on_poster_clicked)
        self.timer_screen.clicked.connect(self.toggle_pause_resume)

    # ---- Navigation & Smooth Transitions ----

    def _transition_local(self, target: QWidget) -> None:
        if self._stack.currentWidget() is target:
            return
        snapshot = self._stack.grab()
        self._stack.setCurrentWidget(target)
        self._fade_overlay.start_fade(snapshot, duration_ms=340)

    def go_to_organizer(self) -> None:
        if self.session.is_test_mode:
            self.session.exit_test_mode()
            self.organizer_screen.set_feedback(
                f"Exited Test Mode — {self.session.category.display_label} "
                f"({self.session.category.duration_minutes} min) remains selected."
            )
        self._transition_local(self.organizer_screen)
        self._sync_all_views()

    def go_to_poster(self) -> None:
        if self.session.is_test_mode:
            self.session.exit_test_mode()
        self.poster_screen.set_category(self.session.category)

        if self.participant_window is not None:
            self.participant_window.show_poster()
            self.organizer_screen.set_feedback(
                f"Projector now showing Poster for {self.session.category.display_label} "
                f"({self.session.category.duration_minutes} minutes)."
            )
        else:
            self._transition_local(self.poster_screen)
        self._sync_all_views()

    def on_poster_clicked(self) -> None:
        """Poster -> Timer transition: displays timer without starting automatically.

        Preserves current timer state (full allocated duration at 100% initially)
        and waits for the organizer to explicitly press Play (Start).
        """
        if self.session.is_test_mode:
            self.session.exit_test_mode()

        engine = self.session.competition_engine
        if self.participant_window is not None:
            self.participant_window.show_timer()
            self.organizer_screen.set_feedback(
                f"Timer ready — {self.session.category.display_label} ({engine.formatted_time()}). "
                "Press Play (Start) to begin countdown."
            )
        else:
            self.timer_screen.refresh_display()
            self._transition_local(self.timer_screen)
        self._sync_all_views()

    def go_to_timer_from_organizer(self) -> None:
        if self.participant_window is not None:
            self.participant_window.show_timer()
            self.organizer_screen.set_feedback("Projector switched to Countdown Timer screen.")
        else:
            self.timer_screen.refresh_display()
            self._transition_local(self.timer_screen)
        self._sync_all_views()

    # ---- Category & Isolated Test Mode Actions ----

    def handle_category_selection(self, category: CompetitionCategory | str) -> None:
        resolved = category if isinstance(category, CompetitionCategory) else get_category(category)
        if resolved.code == self.session.category.code and not self.session.is_test_mode:
            self.organizer_screen.set_feedback(
                f"{resolved.display_label} is selected ({resolved.duration_minutes} minutes)."
            )
            return

        # Confirm before wiping an actively running or paused official competition timer
        if self.session.is_competition_active():
            answer = QMessageBox.question(
                self,
                "Confirm Category Switch",
                f"An official examination timer for {self.session.category.display_label} is active.\n\n"
                f"Switch to {resolved.display_label} ({resolved.duration_minutes} minutes) and reset the timer?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                self.organizer_screen.refresh_state()
                self.organizer_screen.set_feedback(
                    f"Category switch cancelled — {self.session.category.display_label} unchanged.",
                    is_warning=True,
                )
                return

        self.session.select_category(resolved)
        self.poster_screen.set_category(resolved)
        if self.participant_window is not None:
            self.participant_window.poster_screen.set_category(resolved)
        self.organizer_screen.set_feedback(
            f"Selected {resolved.display_label} — automatically assigned {resolved.duration_minutes} minutes "
            f"({self.session.competition_engine.formatted_time()})."
        )
        self._sync_all_views()

    def start_test_timer(self) -> None:
        """Open isolated 10-second Test Timer in manual-start ready state (00:10, 100%)."""
        self.session.enter_test_mode(auto_start=False)
        if self.participant_window is not None:
            self.participant_window.show_timer()
        else:
            self.timer_screen.refresh_display()
            self._transition_local(self.timer_screen)
        self.organizer_screen.set_feedback(
            f"Test Timer ready (00:10, 100%) — press Play (Start) to begin. "
            f"Saved category {self.session.category.display_label} "
            f"({self.session.category.duration_minutes} min) is protected.",
            is_warning=True,
        )
        self._sync_all_views()

    def exit_test_mode(self) -> None:
        if not self.session.is_test_mode:
            return
        self.session.exit_test_mode()
        if self.participant_window is not None:
            self.participant_window.show_poster()
        else:
            self._transition_local(self.organizer_screen)
        self.organizer_screen.set_feedback(
            f"Test Mode closed — {self.session.category.display_label} "
            f"({self.session.category.duration_minutes} min) restored untouched."
        )
        self._sync_all_views()

    # ---- Organizer Timer Controls ----

    def start_timer(self) -> None:
        engine = self.session.active_engine
        if engine.start():
            if self.participant_window is not None:
                self.participant_window.show_timer()
            label = "Test Timer (10s)" if self.session.is_test_mode else self.session.category.display_label
            self.organizer_screen.set_feedback(
                f"Started countdown for {label} ({engine.formatted_time()})."
            )
            self._sync_all_views()

    def pause_timer(self) -> None:
        engine = self.session.active_engine
        if engine.pause():
            self.organizer_screen.set_feedback(
                f"Countdown paused at {engine.formatted_time()}.",
                is_warning=True,
            )
            self._sync_all_views()

    def resume_timer(self) -> None:
        engine = self.session.active_engine
        if engine.resume():
            self.organizer_screen.set_feedback(
                f"Countdown resumed from {engine.formatted_time()}."
            )
            self._sync_all_views()

    def toggle_pause_resume(self) -> None:
        state = self.session.active_engine.state
        if state == TimerState.RUNNING:
            self.pause_timer()
        elif state == TimerState.PAUSED:
            self.resume_timer()
        elif state in (TimerState.IDLE, TimerState.FINISHED):
            self.start_timer()

    def reset_timer_with_confirmation(self, *, dialog_parent: QWidget | None = None) -> None:
        """Reset active timer in-place without navigating away or changing category.

        Restores the full duration for the currently selected category, resets the
        progress bar to 100%, stops any active countdown, and keeps the current
        timer screen visible so the organizer can start it again immediately.
        """
        engine = self.session.active_engine
        if engine.state == TimerState.IDLE:
            self._sync_all_views()
            return

        if self.session.is_competition_active():
            cat = self.session.category
            full_str = (
                f"{cat.duration_minutes // 60:02d}:{cat.duration_minutes % 60:02d}:00"
                if cat.duration_minutes >= 60
                else f"{cat.duration_minutes:02d}:00"
            )
            parent_win = dialog_parent if dialog_parent is not None else self
            answer = QMessageBox.question(
                parent_win,
                "Confirm Timer Reset",
                f"Are you sure you want to reset the active examination timer for "
                f"{cat.display_label} back to {full_str}?\n\n"
                f"Elapsed examination time will be cleared.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                self.organizer_screen.set_feedback(
                    "Reset cancelled — countdown continues.", is_warning=True
                )
                return

        engine.reset()
        label = "Test Timer" if self.session.is_test_mode else self.session.category.display_label
        self.organizer_screen.set_feedback(
            f"Reset {label} back to {engine.formatted_time()} (100% — ready to start)."
        )
        # Stay strictly on the current screen (never navigate back to Organizer Page)
        self._sync_all_views()

    # ---- Dual-Window Projector Management ----

    def toggle_projector_window(self, screen_index: int) -> None:
        if self.participant_window is not None:
            self.close_projector_window()
        else:
            self.open_projector_window(screen_index)

    def open_projector_window(self, screen_index: int = 1) -> None:
        if self.participant_window is None:
            self.participant_window = ParticipantWindow(self.session)
            self.participant_window.poster_clicked.connect(self.on_poster_clicked)
            self.participant_window.pause_resume_shortcut.connect(self.toggle_pause_resume)
            self.participant_window.reset_shortcut.connect(
                lambda: self.reset_timer_with_confirmation(dialog_parent=self.participant_window)
            )
            self.participant_window.closed.connect(self._on_projector_closed)

        self.participant_window.move_to_screen(screen_index, fullscreen=True)
        # Keep MainWindow on Organizer Console when dual-display is active
        self._stack.setCurrentWidget(self.organizer_screen)
        self.organizer_screen.set_feedback(
            f"Dual-Display active — Projector Window opened on Display {screen_index + 1}. "
            "Control everything from this Organizer screen."
        )
        self._sync_all_views()

    def close_projector_window(self) -> None:
        if self.participant_window is not None:
            win = self.participant_window
            self.participant_window = None
            win.close()
        self.organizer_screen.set_feedback("Projector Window closed — returned to Single-Screen mode.")
        self._sync_all_views()

    def _on_projector_closed(self) -> None:
        self.participant_window = None
        self._sync_all_views()

    # ---- Sync & Global Keyboard Shortcuts ----

    def _sync_all_views(self) -> None:
        self.organizer_screen.refresh_state()
        self.timer_screen.refresh_display()
        if self.participant_window is not None:
            self.participant_window.timer_screen.refresh_display()
            page_name = self.participant_window.current_page_name
            self.organizer_screen.set_dual_display_state(True, page_name)
        else:
            current = self._stack.currentWidget()
            if current is self.organizer_screen:
                page_name = "Organizer Setup"
            elif current is self.poster_screen:
                page_name = f"Poster ({self.session.category.display_label})"
            else:
                page_name = "Timer (Test Mode)" if self.session.is_test_mode else f"Timer ({self.session.category.display_label})"
            self.organizer_screen.set_dual_display_state(False, page_name)

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "_fade_overlay") and self._fade_overlay.isVisible():
            self._fade_overlay.setGeometry(self._stack.rect())

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        current = self._stack.currentWidget()

        if key == Qt.Key_F11:
            self.toggle_fullscreen()
            event.accept()
            return

        focused = QApplication.focusWidget()
        is_typing = focused is self.organizer_screen._custom_input

        if not is_typing and key == Qt.Key_Left:
            self.go_to_poster()
            event.accept()
            return

        if not is_typing and key == Qt.Key_Right:
            if current is self.poster_screen:
                self.on_poster_clicked()
            else:
                self.go_to_timer_from_organizer()
            event.accept()
            return

        if key == Qt.Key_Escape:
            if self.isFullScreen():
                self.showNormal()
                event.accept()
                return
            if current is not self.organizer_screen:
                self.go_to_organizer()
                event.accept()
                return

        if current is self.poster_screen:
            if key in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
                self.on_poster_clicked()
                event.accept()
                return
            if key == Qt.Key_Backspace:
                self.go_to_organizer()
                event.accept()
                return
        elif current is self.timer_screen:
            if key == Qt.Key_Space:
                self.toggle_pause_resume()
                event.accept()
                return
            if key == Qt.Key_R:
                self.reset_timer_with_confirmation()
                event.accept()
                return
            if key == Qt.Key_Backspace:
                self.go_to_organizer()
                event.accept()
                return
        elif current is self.organizer_screen:
            # Avoid hijacking Space/R while typing in custom category input
            focused = QApplication.focusWidget()
            if focused is not self.organizer_screen._custom_input:
                if key == Qt.Key_Space:
                    self.toggle_pause_resume()
                    event.accept()
                    return
                if key == Qt.Key_R:
                    self.reset_timer_with_confirmation()
                    event.accept()
                    return

        super().keyPressEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if self.participant_window is not None:
            self.participant_window.close()
        super().closeEvent(event)
