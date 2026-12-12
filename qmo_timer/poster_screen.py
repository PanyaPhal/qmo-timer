"""Page 2 — Participant-Facing Competition Poster (Pure White, All 3 Logos, Blue Typography)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .config import (
    COMPETITION_FULL_TITLE,
    CompetitionCategory,
    DMU_LOGO_PATH,
    EVENT_DATE,
    FONT_SANS_CANDIDATES,
    JCL_LOGO_PATH,
    POSTER_BG,
    POSTER_BLUE_BORDER,
    POSTER_BLUE_PRIMARY,
    POSTER_BLUE_SECONDARY,
    QMO_LOGO_PATH,
    get_category,
)
from .widgets import HairlineDivider, LogoWidget, load_original_logo_pixmap, resolve_font_family


class PosterScreen(QWidget):
    """Minimalistic, projector-ready competition poster displayed before the countdown.

    - Pure white (#FFFFFF) background.
    - All three original logos arranged cleanly near the top without modification.
    - Strictly blue competition typography throughout.
    - Dynamically displays the organizer-selected category and allocated duration.
    - Horizontally centered competition date cleanly balanced in the layout.
    - Clicking anywhere immediately transitions to the countdown timer page.
    """

    clicked = Signal()

    def __init__(
        self,
        category: CompetitionCategory | str = "A",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._sans_family = resolve_font_family(FONT_SANS_CANDIDATES)
        self._category = category if isinstance(category, CompetitionCategory) else get_category(category)

        self.setObjectName("PosterScreen")
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAutoFillBackground(True)
        self.setStyleSheet(f"QWidget#PosterScreen {{ background-color: {POSTER_BG}; }}")

        self._build_ui()
        self.set_category(self._category)

    def _build_ui(self) -> None:
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(84, 56, 84, 56)
        self._root.setSpacing(0)

        # ---- Top Header Band: All Three Original Logos Neatly Arranged ----
        logo_row = QHBoxLayout()
        logo_row.setContentsMargins(0, 0, 0, 0)
        logo_row.setSpacing(32)

        logo_row.addStretch(1)

        self._jcl_logo = LogoWidget(load_original_logo_pixmap(JCL_LOGO_PATH))
        self._jcl_logo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        logo_row.addWidget(self._jcl_logo, alignment=Qt.AlignVCenter)

        self._vdiv_left = HairlineDivider(
            QColor(POSTER_BLUE_BORDER), thickness=1, orientation=Qt.Vertical
        )
        logo_row.addWidget(self._vdiv_left, alignment=Qt.AlignVCenter)

        self._qmo_logo = LogoWidget(load_original_logo_pixmap(QMO_LOGO_PATH))
        self._qmo_logo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        logo_row.addWidget(self._qmo_logo, alignment=Qt.AlignVCenter)

        self._vdiv_right = HairlineDivider(
            QColor(POSTER_BLUE_BORDER), thickness=1, orientation=Qt.Vertical
        )
        logo_row.addWidget(self._vdiv_right, alignment=Qt.AlignVCenter)

        self._dmu_logo = LogoWidget(load_original_logo_pixmap(DMU_LOGO_PATH))
        self._dmu_logo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        logo_row.addWidget(self._dmu_logo, alignment=Qt.AlignVCenter)

        logo_row.addStretch(1)
        self._root.addLayout(logo_row)

        self._root.addSpacing(30)

        # Crisp blue horizontal rule separating the institutional logo header
        top_rule_wrap = QHBoxLayout()
        top_rule_wrap.addStretch(1)
        self._top_divider = HairlineDivider(QColor(POSTER_BLUE_BORDER), thickness=1)
        top_rule_wrap.addWidget(self._top_divider)
        top_rule_wrap.addStretch(1)
        self._root.addLayout(top_rule_wrap)

        self._root.addStretch(3)

        # ---- Main Competition Information (All Blue Typography) ----
        self._competition_title = QLabel(COMPETITION_FULL_TITLE)
        self._competition_title.setAlignment(Qt.AlignCenter)
        self._competition_title.setStyleSheet(
            f"color: {POSTER_BLUE_SECONDARY}; background: transparent;"
        )
        self._root.addWidget(self._competition_title)

        self._root.addSpacing(28)

        # Prominent Dynamic Category Headline (e.g., "CATEGORY A")
        self._category_headline = QLabel("CATEGORY A")
        self._category_headline.setAlignment(Qt.AlignCenter)
        self._category_headline.setStyleSheet(
            f"color: {POSTER_BLUE_PRIMARY}; background: transparent;"
        )
        self._root.addWidget(self._category_headline)

        self._root.addSpacing(10)

        # Dynamic Grade Range Subtitle (e.g., "GRADE 1–2")
        self._grade_label = QLabel("GRADE 1–2")
        self._grade_label.setAlignment(Qt.AlignCenter)
        self._grade_label.setStyleSheet(
            f"color: {POSTER_BLUE_SECONDARY}; background: transparent;"
        )
        self._root.addWidget(self._grade_label)

        self._root.addSpacing(22)

        # Short crisp centered royal blue accent rule
        accent_wrap = QHBoxLayout()
        accent_wrap.addStretch(1)
        self._accent_rule = HairlineDivider(QColor(POSTER_BLUE_PRIMARY), thickness=3)
        accent_wrap.addWidget(self._accent_rule)
        accent_wrap.addStretch(1)
        self._root.addLayout(accent_wrap)

        self._root.addSpacing(24)

        # Allocated Duration (updates automatically with selected category)
        self._duration_label = QLabel("TIME LIMIT: 75 MINUTES")
        self._duration_label.setAlignment(Qt.AlignCenter)
        self._duration_label.setStyleSheet(
            f"color: {POSTER_BLUE_PRIMARY}; background: transparent;"
        )
        self._root.addWidget(self._duration_label)

        self._root.addSpacing(18)

        # Horizontally centered competition date (cleanly balanced)
        self._date_label = QLabel(EVENT_DATE)
        self._date_label.setAlignment(Qt.AlignCenter)
        self._date_label.setStyleSheet(
            f"color: {POSTER_BLUE_SECONDARY}; background: transparent;"
        )
        self._root.addWidget(self._date_label)

        self._root.addStretch(4)

        self._apply_responsive_scale(1440, 900)

    def set_category(self, category: CompetitionCategory | str) -> None:
        """Dynamically update the displayed competition category, grade range, and duration."""
        resolved = category if isinstance(category, CompetitionCategory) else get_category(category)
        self._category = resolved
        self._category_headline.setText(resolved.display_label)
        if resolved.grade_label:
            self._grade_label.setText(resolved.grade_label.upper())
            self._grade_label.show()
        else:
            self._grade_label.setText("")
            self._grade_label.hide()
        self._duration_label.setText(f"TIME LIMIT: {resolved.duration_minutes} MINUTES")

    def _apply_responsive_scale(self, w: int, h: int) -> None:
        scale = min(w / 1440.0, h / 900.0)
        scale = max(0.58, min(2.2, scale))

        margin_x = int(round(max(36, w * 0.06)))
        margin_top = int(round(max(30, h * 0.06)))
        margin_bottom = int(round(max(30, h * 0.06)))
        self._root.setContentsMargins(margin_x, margin_top, margin_x, margin_bottom)

        # Symmetrically scale all three original logos preserving exact natural aspect ratios
        side_h = int(round(min(h * 0.13, w * 0.095)))
        center_h = int(round(side_h * 1.42))

        self._jcl_logo.setFixedSize(
            max(130, int(round(side_h * self._jcl_logo.aspect_ratio))),
            max(54, side_h),
        )
        self._qmo_logo.setFixedSize(
            max(160, int(round(center_h * self._qmo_logo.aspect_ratio))),
            max(84, center_h),
        )
        self._dmu_logo.setFixedSize(
            max(130, int(round(side_h * self._dmu_logo.aspect_ratio))),
            max(54, side_h),
        )

        vdiv_h = max(44, int(round(side_h * 0.78)))
        self._vdiv_left.setFixedHeight(vdiv_h)
        self._vdiv_right.setFixedHeight(vdiv_h)

        self._top_divider.setFixedWidth(int(round(min(w * 0.78, 1080 * scale))))
        self._accent_rule.setFixedWidth(int(round(96 * scale)))

        def make_font(pt: float, weight: QFont.Weight, spacing: float = 0.0) -> QFont:
            f = QFont(self._sans_family)
            f.setPointSizeF(max(9.0, pt * scale))
            f.setWeight(weight)
            if spacing:
                f.setLetterSpacing(QFont.AbsoluteSpacing, spacing * scale)
            return f

        self._competition_title.setFont(make_font(25, QFont.Bold, 3.8))
        self._category_headline.setFont(make_font(66, QFont.ExtraBold, 5.4))
        self._grade_label.setFont(make_font(24, QFont.Bold, 3.8))
        self._duration_label.setFont(make_font(20, QFont.Bold, 3.0))
        self._date_label.setFont(make_font(16, QFont.DemiBold, 3.2))

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(POSTER_BG))

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._apply_responsive_scale(self.width(), self.height())

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)
