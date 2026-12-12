"""Page 1 — Organizer Setup & Live Competition Control Console."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .config import (
    CATEGORIES,
    COMPETITION_FULL_TITLE,
    CompetitionCategory,
    FONT_MONO_CANDIDATES,
    FONT_SANS_CANDIDATES,
    ORG_ACCENT_BLUE,
    ORG_ACCENT_BLUE_HOVER,
    ORG_BG,
    ORG_BORDER,
    ORG_CARD_BG,
    ORG_DANGER_TEXT,
    ORG_SUCCESS_BG,
    ORG_SUCCESS_TEXT,
    ORG_TEST_ACCENT,
    ORG_TEST_TINT,
    ORG_TEXT_PRIMARY,
    ORG_TEXT_SECONDARY,
    QMO_LOGO_PATH,
    TEST_DURATION_SECONDS,
    TIMER_DARK_TRACK_BG,
    TIMER_GOLD,
    TIMER_TEST_CYAN,
    TIMER_TIMES_UP_TEXT,
    TIMES_UP_MESSAGE,
)
from .timer_engine import CompetitionSession, TimerState
from .widgets import (
    HairlineDivider,
    LogoWidget,
    SmoothProgressBar,
    load_original_logo_pixmap,
    resolve_font_family,
)


class OrganizerScreen(QWidget):
    """Clean, minimalistic organizer page for category selection, test mode, and live controls."""

    category_selected = Signal(object)       # CompetitionCategory
    continue_to_poster = Signal()
    show_timer_requested = Signal()
    start_requested = Signal()
    pause_requested = Signal()
    resume_requested = Signal()
    reset_requested = Signal()
    test_timer_requested = Signal()
    exit_test_mode_requested = Signal()
    dual_display_toggled = Signal(int)       # target screen index
    fullscreen_toggle_requested = Signal()

    def __init__(
        self,
        session: CompetitionSession,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._session = session
        self._sans_family = resolve_font_family(FONT_SANS_CANDIDATES)
        self._mono_family = resolve_font_family(FONT_MONO_CANDIDATES)
        self._category_buttons: dict[str, QPushButton] = {}
        self._dual_active = False
        self._participant_page_name = "Organizer Setup"

        self.setObjectName("OrganizerScreen")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAutoFillBackground(True)
        self.setStyleSheet(self._build_stylesheet())

        self._build_ui()

        # Live mirror refresh at 15 FPS (plenty smooth for organizer console)
        self._mirror_timer = QTimer(self)
        self._mirror_timer.setInterval(60)
        self._mirror_timer.timeout.connect(self.refresh_state)
        self._mirror_timer.start()

        self.refresh_state()

    def _build_stylesheet(self) -> str:
        return f"""
            QWidget#OrganizerScreen {{
                background-color: {ORG_BG};
                font-family: "{self._sans_family}";
            }}
            QFrame#Card {{
                background-color: {ORG_CARD_BG};
                border: 1px solid {ORG_BORDER};
                border-radius: 14px;
            }}
            QFrame#TestCard {{
                background-color: {ORG_TEST_TINT};
                border: 1px solid #7DD3FC;
                border-radius: 12px;
            }}
            QFrame#FeedbackBanner {{
                background-color: {ORG_SUCCESS_BG};
                border: 1px solid #A7F3D0;
                border-radius: 10px;
            }}
            QPushButton#CategoryBtn {{
                background-color: #FFFFFF;
                color: {ORG_TEXT_PRIMARY};
                border: 1.5px solid {ORG_BORDER};
                border-radius: 10px;
                padding: 12px 14px;
                font-size: 13px;
                font-weight: 600;
                text-align: left;
            }}
            QPushButton#CategoryBtn:hover {{
                border-color: {ORG_ACCENT_BLUE};
                background-color: #F2F6FC;
            }}
            QPushButton#CategoryBtn:checked {{
                background-color: {ORG_ACCENT_BLUE};
                color: #FFFFFF;
                border-color: {ORG_ACCENT_BLUE};
            }}
            QPushButton#PrimaryBtn {{
                background-color: {ORG_ACCENT_BLUE};
                color: #FFFFFF;
                border: none;
                border-radius: 10px;
                padding: 14px 24px;
                font-size: 15px;
                font-weight: 700;
            }}
            QPushButton#PrimaryBtn:hover {{
                background-color: {ORG_ACCENT_BLUE_HOVER};
            }}
            QPushButton#PrimaryBtn:disabled {{
                background-color: #94A3B8;
                color: #E2E8F0;
            }}
            QPushButton#TestBtn {{
                background-color: {ORG_TEST_ACCENT};
                color: #FFFFFF;
                border: none;
                border-radius: 9px;
                padding: 10px 18px;
                font-size: 13px;
                font-weight: 700;
            }}
            QPushButton#TestBtn:hover {{
                background-color: #0369A1;
            }}
            QPushButton#SecondaryBtn {{
                background-color: #FFFFFF;
                color: {ORG_TEXT_PRIMARY};
                border: 1.5px solid {ORG_BORDER};
                border-radius: 9px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton#SecondaryBtn:hover:!disabled {{
                border-color: {ORG_ACCENT_BLUE};
                background-color: #F2F6FC;
            }}
            QPushButton#SecondaryBtn:disabled {{
                color: #94A3B8;
                background-color: #F8FAFC;
                border-color: #E2E8F0;
            }}
            QPushButton#DangerBtn {{
                background-color: #FFFFFF;
                color: {ORG_DANGER_TEXT};
                border: 1.5px solid #FECACA;
                border-radius: 9px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton#DangerBtn:hover:!disabled {{
                background-color: #FEF2F2;
                border-color: #EF4444;
            }}
            QPushButton#DangerBtn:disabled {{
                color: #CBD5E1;
                border-color: #E2E8F0;
                background-color: #F8FAFC;
            }}
            QLineEdit, QComboBox {{
                background-color: #FFFFFF;
                color: {ORG_TEXT_PRIMARY};
                border: 1.5px solid {ORG_BORDER};
                border-radius: 8px;
                padding: 7px 10px;
                font-size: 13px;
            }}
            QLineEdit:focus, QComboBox:focus {{
                border-color: {ORG_ACCENT_BLUE};
            }}
        """

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(36, 26, 36, 26)
        root.setSpacing(18)

        # ---- Top Header Bar ----
        header = QHBoxLayout()
        header.setSpacing(16)

        logo = LogoWidget(load_original_logo_pixmap(QMO_LOGO_PATH))
        logo.setFixedSize(112, 62)
        header.addWidget(logo, alignment=Qt.AlignVCenter)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel(COMPETITION_FULL_TITLE)
        title.setStyleSheet(f"color: {ORG_ACCENT_BLUE}; font-size: 19px; font-weight: 800; background: transparent;")
        subtitle = QLabel("Organizer Setup & Live Countdown Control")
        subtitle.setStyleSheet(f"color: {ORG_TEXT_SECONDARY}; font-size: 13px; font-weight: 500; background: transparent;")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col)

        header.addStretch(1)

        # Dual-Screen Projector Display selector
        proj_label = QLabel("Projector Display:")
        proj_label.setStyleSheet(f"color: {ORG_TEXT_SECONDARY}; font-size: 12px; font-weight: 600; background: transparent;")
        header.addWidget(proj_label)

        self._screen_combo = QComboBox()
        self._screen_combo.setMinimumWidth(190)
        self._populate_screens()
        header.addWidget(self._screen_combo)

        self._dual_btn = QPushButton("Open Projector Window")
        self._dual_btn.setObjectName("SecondaryBtn")
        self._dual_btn.setCursor(Qt.PointingHandCursor)
        self._dual_btn.setToolTip(
            "Open a separate distraction-free Participant Window for a projector or second monitor"
        )
        self._dual_btn.clicked.connect(
            lambda: self.dual_display_toggled.emit(self._screen_combo.currentIndex())
        )
        header.addWidget(self._dual_btn)

        root.addLayout(header)
        root.addWidget(HairlineDivider(QColor(ORG_BORDER), thickness=1))

        # ---- Action Feedback Banner ----
        self._feedback_frame = QFrame()
        self._feedback_frame.setObjectName("FeedbackBanner")
        fb_layout = QHBoxLayout(self._feedback_frame)
        fb_layout.setContentsMargins(16, 9, 16, 9)
        self._feedback_label = QLabel(
            "Ready — select a competition category and click Continue to Poster."
        )
        self._feedback_label.setStyleSheet(
            f"color: {ORG_SUCCESS_TEXT}; font-size: 13px; font-weight: 600; background: transparent;"
        )
        fb_layout.addWidget(self._feedback_label)
        root.addWidget(self._feedback_frame)

        # ---- Main Two-Column Organizer Workspace ----
        columns = QHBoxLayout()
        columns.setSpacing(22)

        # LEFT COLUMN: Category Selection + Continue to Poster + Test Timer
        left_card = QFrame()
        left_card.setObjectName("Card")
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(24, 22, 24, 22)
        left_layout.setSpacing(16)

        sec1_title = QLabel("1. Select Competition Category")
        sec1_title.setStyleSheet(
            f"color: {ORG_TEXT_PRIMARY}; font-size: 16px; font-weight: 700; background: transparent;"
        )
        left_layout.addWidget(sec1_title)

        sec1_desc = QLabel(
            "Time limits are assigned automatically: Category A receives 75 minutes; "
            "Category B and all other categories receive 90 minutes."
        )
        sec1_desc.setWordWrap(True)
        sec1_desc.setStyleSheet(
            f"color: {ORG_TEXT_SECONDARY}; font-size: 12.5px; background: transparent;"
        )
        left_layout.addWidget(sec1_desc)

        # Category button grid
        cat_grid = QGridLayout()
        cat_grid.setSpacing(10)
        for idx, cat in enumerate(CATEGORIES):
            grade_part = f" ({cat.grade_label})" if cat.grade_label else ""
            btn = QPushButton(f"{cat.short_label}{grade_part}   —   {cat.duration_minutes} min")
            btn.setObjectName("CategoryBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, c=cat: self.category_selected.emit(c))
            self._category_buttons[cat.code] = btn
            cat_grid.addWidget(btn, idx // 2, idx % 2)
        left_layout.addLayout(cat_grid)

        # Optional custom category input (auto-assigned 90 min unless 'A')
        custom_row = QHBoxLayout()
        custom_row.setSpacing(8)
        self._custom_input = QLineEdit()
        self._custom_input.setPlaceholderText("Other category (e.g., G or Open) — auto 90 min")
        self._custom_input.returnPressed.connect(self._apply_custom_category)
        custom_row.addWidget(self._custom_input, 1)

        apply_custom_btn = QPushButton("Select")
        apply_custom_btn.setObjectName("SecondaryBtn")
        apply_custom_btn.setCursor(Qt.PointingHandCursor)
        apply_custom_btn.clicked.connect(self._apply_custom_category)
        custom_row.addWidget(apply_custom_btn)
        left_layout.addLayout(custom_row)

        # Primary navigation CTA -> Poster Page
        self._continue_btn = QPushButton("Continue to Poster  →")
        self._continue_btn.setObjectName("PrimaryBtn")
        self._continue_btn.setCursor(Qt.PointingHandCursor)
        self._continue_btn.clicked.connect(self.continue_to_poster.emit)
        left_layout.addWidget(self._continue_btn)

        left_layout.addStretch(1)

        # Isolated 10-Second Test Timer Section
        test_card = QFrame()
        test_card.setObjectName("TestCard")
        test_layout = QVBoxLayout(test_card)
        test_layout.setContentsMargins(16, 14, 16, 14)
        test_layout.setSpacing(10)

        test_title = QLabel(f"Test Timer ({TEST_DURATION_SECONDS}-Second Verification)")
        test_title.setStyleSheet(
            "color: #0369A1; font-size: 14px; font-weight: 700; background: transparent;"
        )
        test_layout.addWidget(test_title)

        test_desc = QLabel(
            "Verify the countdown animation, progress bar, and TIME'S UP! screen. "
            "Completely isolated from your selected competition category."
        )
        test_desc.setWordWrap(True)
        test_desc.setStyleSheet("color: #0C4A6E; font-size: 12px; background: transparent;")
        test_layout.addWidget(test_desc)

        test_btn_row = QHBoxLayout()
        test_btn_row.setSpacing(10)
        self._test_btn = QPushButton(f"Test Timer ({TEST_DURATION_SECONDS}s)")
        self._test_btn.setObjectName("TestBtn")
        self._test_btn.setCursor(Qt.PointingHandCursor)
        self._test_btn.clicked.connect(self.test_timer_requested.emit)
        test_btn_row.addWidget(self._test_btn)

        self._exit_test_btn = QPushButton("Exit Test Mode")
        self._exit_test_btn.setObjectName("SecondaryBtn")
        self._exit_test_btn.setCursor(Qt.PointingHandCursor)
        self._exit_test_btn.clicked.connect(self.exit_test_mode_requested.emit)
        self._exit_test_btn.hide()
        test_btn_row.addWidget(self._exit_test_btn)
        test_btn_row.addStretch(1)
        test_layout.addLayout(test_btn_row)

        left_layout.addWidget(test_card)
        columns.addWidget(left_card, 5)

        # RIGHT COLUMN: Live Status Mirror & Organizer Timer Controls
        right_card = QFrame()
        right_card.setObjectName("Card")
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(24, 22, 24, 22)
        right_layout.setSpacing(16)

        sec2_title = QLabel("2. Live Countdown Control Deck")
        sec2_title.setStyleSheet(
            f"color: {ORG_TEXT_PRIMARY}; font-size: 16px; font-weight: 700; background: transparent;"
        )
        right_layout.addWidget(sec2_title)

        # Dark live preview card mirroring the participant display
        preview_box = QFrame()
        preview_box.setObjectName("PreviewBox")
        preview_box.setStyleSheet(
            """
            QFrame#PreviewBox {
                background-color: #080E23;
                border-radius: 12px;
            }
            """
        )
        prev_layout = QVBoxLayout(preview_box)
        prev_layout.setContentsMargins(22, 18, 22, 18)
        prev_layout.setSpacing(8)

        status_row = QHBoxLayout()
        self._mirror_mode_label = QLabel("OFFICIAL COMPETITION")
        self._mirror_mode_label.setStyleSheet(
            "color: #EBC35B; font-size: 11px; font-weight: 700; letter-spacing: 1.5px; background: transparent;"
        )
        status_row.addWidget(self._mirror_mode_label)
        status_row.addStretch(1)

        self._mirror_state_pill = QLabel("READY")
        self._mirror_state_pill.setStyleSheet(
            "color: #D8E0F0; background-color: rgba(255,255,255,0.10); "
            "border-radius: 6px; padding: 3px 10px; font-size: 11px; font-weight: 700;"
        )
        status_row.addWidget(self._mirror_state_pill)
        prev_layout.addLayout(status_row)

        self._mirror_cat_label = QLabel("CATEGORY A  ·  75 MINUTES")
        self._mirror_cat_label.setAlignment(Qt.AlignCenter)
        self._mirror_cat_label.setStyleSheet(
            "color: #D8E0F0; font-size: 13px; font-weight: 600; background: transparent;"
        )
        prev_layout.addWidget(self._mirror_cat_label)

        self._mirror_digits = QLabel("75:00")
        self._mirror_digits.setAlignment(Qt.AlignCenter)
        digit_font = QFont(self._mono_family)
        digit_font.setPointSize(46)
        digit_font.setWeight(QFont.Bold)
        if hasattr(digit_font, "setFeature") and hasattr(QFont, "Tag"):
            digit_font.setFeature(QFont.Tag("zero"), 1)
        self._mirror_digits.setFont(digit_font)
        self._mirror_digits.setStyleSheet("color: #FFFFFF; background: transparent;")
        prev_layout.addWidget(self._mirror_digits)

        self._mirror_bar = SmoothProgressBar(
            fill_color=TIMER_GOLD,
            track_color=TIMER_DARK_TRACK_BG,
            test_fill_color=TIMER_TEST_CYAN,
        )
        self._mirror_bar.set_bar_height(8)
        prev_layout.addWidget(self._mirror_bar)

        self._display_view_label = QLabel("Participant Display: Organizer Setup")
        self._display_view_label.setAlignment(Qt.AlignCenter)
        self._display_view_label.setStyleSheet(
            "color: #8E9BB8; font-size: 11.5px; background: transparent; padding-top: 4px;"
        )
        prev_layout.addWidget(self._display_view_label)

        right_layout.addWidget(preview_box)

        # Organizer Timer Control Buttons (Start / Pause / Resume / Reset)
        ctrl_grid = QGridLayout()
        ctrl_grid.setSpacing(10)

        self._start_btn = QPushButton("▶  Play (Start)")
        self._start_btn.setObjectName("PrimaryBtn")
        self._start_btn.setCursor(Qt.PointingHandCursor)
        self._start_btn.clicked.connect(self.start_requested.emit)
        ctrl_grid.addWidget(self._start_btn, 0, 0)

        self._pause_btn = QPushButton("Pause")
        self._pause_btn.setObjectName("SecondaryBtn")
        self._pause_btn.setCursor(Qt.PointingHandCursor)
        self._pause_btn.clicked.connect(self.pause_requested.emit)
        ctrl_grid.addWidget(self._pause_btn, 0, 1)

        self._resume_btn = QPushButton("Resume")
        self._resume_btn.setObjectName("PrimaryBtn")
        self._resume_btn.setCursor(Qt.PointingHandCursor)
        self._resume_btn.clicked.connect(self.resume_requested.emit)
        ctrl_grid.addWidget(self._resume_btn, 1, 0)

        self._reset_btn = QPushButton("Reset")
        self._reset_btn.setObjectName("DangerBtn")
        self._reset_btn.setCursor(Qt.PointingHandCursor)
        self._reset_btn.clicked.connect(self.reset_requested.emit)
        ctrl_grid.addWidget(self._reset_btn, 1, 1)

        right_layout.addLayout(ctrl_grid)

        # Quick Participant View Switches (especially handy in Dual-Window mode)
        nav_row = QHBoxLayout()
        nav_row.setSpacing(10)

        self._show_poster_btn = QPushButton("Show Poster Screen")
        self._show_poster_btn.setObjectName("SecondaryBtn")
        self._show_poster_btn.setCursor(Qt.PointingHandCursor)
        self._show_poster_btn.clicked.connect(self.continue_to_poster.emit)
        nav_row.addWidget(self._show_poster_btn)

        self._show_timer_btn = QPushButton("Show Timer Screen")
        self._show_timer_btn.setObjectName("SecondaryBtn")
        self._show_timer_btn.setCursor(Qt.PointingHandCursor)
        self._show_timer_btn.clicked.connect(self.show_timer_requested.emit)
        nav_row.addWidget(self._show_timer_btn)

        right_layout.addLayout(nav_row)

        right_layout.addStretch(1)

        # Compact Shortcut Guide
        shortcuts_box = QFrame()
        shortcuts_box.setObjectName("ShortcutsBox")
        shortcuts_box.setStyleSheet(
            f"QFrame#ShortcutsBox {{ background-color: {ORG_BG}; border: 1px solid {ORG_BORDER}; border-radius: 10px; }}"
        )
        sc_layout = QVBoxLayout(shortcuts_box)
        sc_layout.setContentsMargins(14, 10, 14, 10)
        sc_layout.setSpacing(4)
        sc_title = QLabel("Keyboard Shortcuts (Work Anywhere)")
        sc_title.setStyleSheet(
            f"color: {ORG_TEXT_PRIMARY}; font-size: 12px; font-weight: 700; background: transparent;"
        )
        sc_body = QLabel(
            "Space: Play / Pause / Resume   ·   R: Reset (with confirmation)\n"
            "←: Poster Page   ·   →: Timer Page   ·   Esc: Organizer   ·   F11: Fullscreen"
        )
        sc_body.setStyleSheet(
            f"color: {ORG_TEXT_SECONDARY}; font-size: 11.5px; background: transparent;"
        )
        sc_layout.addWidget(sc_title)
        sc_layout.addWidget(sc_body)
        right_layout.addWidget(shortcuts_box)

        columns.addWidget(right_card, 5)
        root.addLayout(columns, 1)

    def _populate_screens(self) -> None:
        self._screen_combo.clear()
        screens = QApplication.screens()
        for idx, screen in enumerate(screens):
            geo = screen.geometry()
            role = "Primary" if idx == 0 else "Projector / External"
            self._screen_combo.addItem(
                f"Display {idx + 1} ({role} · {geo.width()}×{geo.height()})"
            )
        if len(screens) > 1:
            self._screen_combo.setCurrentIndex(1)

    def _apply_custom_category(self) -> None:
        raw = self._custom_input.text().strip()
        if not raw:
            return
        self.category_selected.emit(raw)
        self._custom_input.clear()

    def set_feedback(self, message: str, *, is_warning: bool = False) -> None:
        if is_warning:
            self._feedback_frame.setStyleSheet(
                "QFrame#FeedbackBanner { background-color: #FEF3C7; border: 1px solid #FCD34D; border-radius: 10px; }"
            )
            self._feedback_label.setStyleSheet(
                "color: #92400E; font-size: 13px; font-weight: 600; background: transparent;"
            )
        else:
            self._feedback_frame.setStyleSheet(
                f"QFrame#FeedbackBanner {{ background-color: {ORG_SUCCESS_BG}; border: 1px solid #A7F3D0; border-radius: 10px; }}"
            )
            self._feedback_label.setStyleSheet(
                f"color: {ORG_SUCCESS_TEXT}; font-size: 13px; font-weight: 600; background: transparent;"
            )
        self._feedback_label.setText(message)

    def set_dual_display_state(self, active: bool, participant_page_name: str) -> None:
        self._dual_active = active
        self._participant_page_name = participant_page_name
        self._dual_btn.setText("Close Projector Window" if active else "Open Projector Window")
        self._continue_btn.setText(
            "Send Poster to Projector  →" if active else "Continue to Poster  →"
        )
        self._display_view_label.setText(
            f"Projector Window: {participant_page_name}"
            if active
            else f"Single-Screen Mode  ·  {participant_page_name}"
        )

    def refresh_state(self) -> None:
        is_test = self._session.is_test_mode
        engine = self._session.active_engine
        state = engine.state
        cat = self._session.category

        # Sync category selection highlight
        for code, btn in self._category_buttons.items():
            btn.setChecked(code == cat.code)

        # Mirror preview readout
        grade_suffix = f" ({cat.grade_label.upper()})" if cat.grade_label else ""
        if is_test:
            self._mirror_mode_label.setText("TEST MODE  (COMPETITION SAFE)")
            self._mirror_mode_label.setStyleSheet(
                "color: #38BDF8; font-size: 11px; font-weight: 700; letter-spacing: 1.5px; background: transparent;"
            )
            self._mirror_cat_label.setText(
                f"10-SECOND TEST  ·  Saved: {cat.display_label}{grade_suffix} ({cat.duration_minutes}m)"
            )
        else:
            self._mirror_mode_label.setText("OFFICIAL COMPETITION")
            self._mirror_mode_label.setStyleSheet(
                "color: #EBC35B; font-size: 11px; font-weight: 700; letter-spacing: 1.5px; background: transparent;"
            )
            self._mirror_cat_label.setText(
                f"{cat.display_label}{grade_suffix}  ·  {cat.duration_minutes} MINUTES"
            )

        state_names = {
            TimerState.IDLE: ("READY", "#D8E0F0", "rgba(255,255,255,0.10)"),
            TimerState.RUNNING: ("RUNNING", "#6EE7B7", "rgba(16,185,129,0.22)"),
            TimerState.PAUSED: ("PAUSED", "#FDE68A", "rgba(245,158,11,0.24)"),
            TimerState.FINISHED: (TIMES_UP_MESSAGE, "#FCA5A5", "rgba(239,68,68,0.28)"),
        }
        badge_text, fg, bg = state_names[state]
        self._mirror_state_pill.setText(badge_text)
        self._mirror_state_pill.setStyleSheet(
            f"color: {fg}; background-color: {bg}; border-radius: 6px; padding: 3px 10px; font-size: 11px; font-weight: 700;"
        )

        if state == TimerState.FINISHED:
            self._mirror_digits.setText(TIMER_TIMES_UP_TEXT)
            self._mirror_digits.setStyleSheet("color: #EF4444; background: transparent;")
        else:
            self._mirror_digits.setText(engine.formatted_time())
            is_final_ten = state != TimerState.IDLE and engine.remaining_seconds <= 10.0
            color = "#EF4444" if is_final_ten else "#FFFFFF"
            self._mirror_digits.setStyleSheet(f"color: {color}; background: transparent;")

        self._mirror_bar.set_progress(
            engine.progress, engine.remaining_seconds, is_test_mode=is_test
        )

        # Control button availability
        self._start_btn.setEnabled(state in (TimerState.IDLE, TimerState.FINISHED))
        self._pause_btn.setEnabled(state == TimerState.RUNNING)
        self._resume_btn.setEnabled(state == TimerState.PAUSED)
        self._reset_btn.setEnabled(state != TimerState.IDLE)
        self._exit_test_btn.setVisible(is_test)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(ORG_BG))
