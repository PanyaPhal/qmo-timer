"""Brand constants, asset paths, typography, and category rules for QMO 2026."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


# Project paths & original unmodified branding assets
PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent
ASSETS_DIR = PROJECT_ROOT / "assets"

QMO_LOGO_PATH = ASSETS_DIR / "qmo_logo.png"
JCL_LOGO_PATH = ASSETS_DIR / "jcl_logo.jpg"
DMU_LOGO_PATH = ASSETS_DIR / "dmu_cambodia_logo.png"
TIMER_REFERENCE_PATH = ASSETS_DIR / "timer_reference.jpg"


# Competition metadata (consistent with provided logos & timer reference)
LEAGUE_NAME = "JUNIOR CHALLENGE LEAGUE"
COMPETITION_NAME = "QUANTUM MATHEMATICS OLYMPIAD"
COMPETITION_YEAR = "2026"
COMPETITION_FULL_TITLE = f"{COMPETITION_NAME} {COMPETITION_YEAR}"
EVENT_DATE = "13 DECEMBER 2026"
EVENT_VENUE = "DE MONTFORT UNIVERSITY CAMBODIA"
EXAM_INSTRUCTION = "Please remain silent and work independently."
FOOTER_TAG = f"{EVENT_DATE}  ·  QMO {COMPETITION_YEAR}"
TIMES_UP_MESSAGE = "TIME'S UP!"
TEST_DURATION_SECONDS = 10


# Poster Palette — Pure white background + QMO Royal Blue typography only
POSTER_BG = "#FFFFFF"
POSTER_BLUE_PRIMARY = "#00327D"     # Extracted directly from original QMO logo
POSTER_BLUE_SECONDARY = "#164A96"   # Harmonious medium competition blue
POSTER_BLUE_MUTED = "#4A74B5"       # Subtle blue for dividers and prompt
POSTER_BLUE_TINT = "#F2F6FC"        # Subtle hover/badge blue tint
POSTER_BLUE_BORDER = "#BFD2EC"      # Crisp hairline blue border


# Organizer Page Palette — Clean, calm light executive workspace aligned with QMO Blue
ORG_BG = "#F6F8FC"
ORG_CARD_BG = "#FFFFFF"
ORG_BORDER = "#D8E2F0"
ORG_TEXT_PRIMARY = "#0F2347"
ORG_TEXT_SECONDARY = "#4A5E80"
ORG_ACCENT_BLUE = "#00327D"
ORG_ACCENT_BLUE_HOVER = "#0B4399"
ORG_TEST_ACCENT = "#0284C7"         # Distinct sky-blue accent for Test Mode
ORG_TEST_TINT = "#E0F2FE"
ORG_SUCCESS_BG = "#ECFDF5"
ORG_SUCCESS_TEXT = "#065F46"
ORG_DANGER_TEXT = "#B91C1C"


# Timer Page Palette — Minimalist pure white background + QMO Competition Blue
TIMER_BG = "#FFFFFF"                # Pure white background
TIMER_BLUE_PRIMARY = "#00327D"      # Bold QMO royal blue countdown & progress fill
TIMER_BLUE_SECONDARY = "#164A96"    # Clean blue for silence reminder text
TIMER_RED_ALERT = "#DC2626"         # High-contrast red for final 10 seconds & "Times Up!"
TIMER_PAUSED_AMBER = "#B45309"      # Clear indicator color when paused on white background
TIMER_TRACK_BG = "#DCE6F5"          # Crisp subtle blue-tinted unfilled progress track
TIMER_SILENCE_REMINDER = "Please remain silent during the test"
TIMER_TIMES_UP_TEXT = "Times Up!"
TIMER_PAUSED_TEXT = "Paused"

# Organizer Live Preview Palette (compact dark/accent readout in Organizer Console)
TIMER_TEXT_WHITE = "#FFFFFF"
TIMER_TEXT_SOFT = "#D8E0F0"
TIMER_TEXT_MUTED = "#8E9BB8"
TIMER_GOLD = "#EBC35B"
TIMER_TEST_CYAN = "#38BDF8"
TIMER_WARNING_AMBER = "#F59E0B"
TIMER_CRITICAL_RED = "#EF4444"
TIMER_DARK_TRACK_BG = "#1A2340"


# Typography family preferences (installed on Linux + clean cross-platform fallbacks)
FONT_SANS_CANDIDATES = ("Montserrat", "Liberation Sans", "Noto Sans", "DejaVu Sans", "Arial")
FONT_MONO_CANDIDATES = ("JetBrains Mono", "Liberation Mono", "DejaVu Sans Mono", "Consolas")


@dataclass(frozen=True)
class CompetitionCategory:
    """Represents a competition category, its grade range, and allocated exam duration."""

    code: str
    short_label: str
    display_label: str
    duration_minutes: int
    grade_label: str = ""

    @property
    def duration_seconds(self) -> int:
        return self.duration_minutes * 60


# Official QMO timing & grade rules:
# - Category A (Grade 1–2): 75 minutes (only 75-minute category)
# - Category B–F and all remaining categories: 90 minutes
CATEGORIES: tuple[CompetitionCategory, ...] = (
    CompetitionCategory(
        code="A",
        short_label="Category A",
        display_label="CATEGORY A",
        duration_minutes=75,
        grade_label="Grade 1–2",
    ),
    CompetitionCategory(
        code="B",
        short_label="Category B",
        display_label="CATEGORY B",
        duration_minutes=90,
        grade_label="Grade 3–4",
    ),
    CompetitionCategory(
        code="C",
        short_label="Category C",
        display_label="CATEGORY C",
        duration_minutes=90,
        grade_label="Grade 5–6",
    ),
    CompetitionCategory(
        code="D",
        short_label="Category D",
        display_label="CATEGORY D",
        duration_minutes=90,
        grade_label="Grade 7–8",
    ),
    CompetitionCategory(
        code="E",
        short_label="Category E",
        display_label="CATEGORY E",
        duration_minutes=90,
        grade_label="Grade 9–10",
    ),
    CompetitionCategory(
        code="F",
        short_label="Category F",
        display_label="CATEGORY F",
        duration_minutes=90,
        grade_label="Grade 11–12",
    ),
    CompetitionCategory(
        code="B-F",
        short_label="Category B–F",
        display_label="CATEGORY B–F",
        duration_minutes=90,
        grade_label="Grade 3–12",
    ),
)

DEFAULT_CATEGORY_CODE = "A"


def get_category(code: str) -> CompetitionCategory:
    """Lookup a category by code (case-insensitive), applying the 75m/90m rule to any custom code."""
    cleaned = code.strip().upper().replace("–", "-")
    if cleaned.startswith("CATEGORY "):
        cleaned = cleaned[len("CATEGORY "):].strip()
    if not cleaned:
        cleaned = DEFAULT_CATEGORY_CODE

    for cat in CATEGORIES:
        if cat.code.upper() == cleaned:
            return cat

    # Rule: Category A = 75 min; every other category automatically receives 90 min.
    minutes = 75 if cleaned == "A" else 90
    return CompetitionCategory(
        code=cleaned,
        short_label=f"Category {cleaned}",
        display_label=f"CATEGORY {cleaned}",
        duration_minutes=minutes,
    )
