#!/usr/bin/env python3
"""Entry point for the QMO 2026 Poster & Interactive Countdown Timer Application."""

from __future__ import annotations

import argparse
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from qmo_timer.config import DEFAULT_CATEGORY_CODE
from qmo_timer.main_window import MainWindow


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Quantum Mathematics Olympiad 2026 — Organizer, Poster & Countdown Timer"
    )
    parser.add_argument(
        "--category",
        default=DEFAULT_CATEGORY_CODE,
        help="Initial competition category (A = 75 min; B, C, D, E, F, B-F, etc. = 90 min).",
    )
    parser.add_argument(
        "--fullscreen",
        action="store_true",
        help="Launch the main window in fullscreen mode (press F11 anytime to toggle).",
    )
    parser.add_argument(
        "--dual",
        action="store_true",
        help="Automatically open both the Organizer Window and the Participant Projector Window.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("QMO 2026 Countdown Timer")
    app.setOrganizationName("Junior Challenge League")

    # Auto-enable dual-window projector mode if --dual is specified OR 2+ displays are connected
    auto_dual = args.dual or len(app.screens()) > 1

    window = MainWindow(
        initial_category=args.category,
        start_fullscreen=args.fullscreen,
        start_dual_display=auto_dual,
    )
    _ = window
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
