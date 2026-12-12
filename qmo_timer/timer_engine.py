"""Monotonic-clock countdown engine and isolated Competition / Test Mode session."""

from __future__ import annotations

import math
import time
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Callable, Optional

from .config import CompetitionCategory, TEST_DURATION_SECONDS, get_category


class TimerState(Enum):
    IDLE = auto()
    RUNNING = auto()
    PAUSED = auto()
    FINISHED = auto()


class CountdownEngine:
    """Accurate time-based countdown engine powered by ``time.monotonic()``.

    Remaining time is always computed from ``end_monotonic - clock()`` while running,
    never by subtracting fixed deltas per UI frame. It stays strictly accurate even
    under OS stalls or temporary lag and never drops below zero.
    """

    def __init__(
        self,
        total_seconds: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._clock = clock
        self._wall_clock = wall_clock
        self._total_seconds: float = max(0.0, float(total_seconds))
        self._remaining_seconds: float = self._total_seconds
        self._state: TimerState = TimerState.IDLE
        self._end_monotonic: Optional[float] = None
        self._started_wall_time: Optional[datetime] = None

    @property
    def state(self) -> TimerState:
        self._sync()
        return self._state

    @property
    def total_seconds(self) -> float:
        return self._total_seconds

    @property
    def remaining_seconds(self) -> float:
        self._sync()
        return self._remaining_seconds

    @property
    def progress(self) -> float:
        """Fraction of time remaining in [0.0, 1.0], decreasing smoothly to 0.0."""
        self._sync()
        if self._total_seconds <= 0.0:
            return 0.0
        return max(0.0, min(1.0, self._remaining_seconds / self._total_seconds))

    @property
    def started_wall_time(self) -> Optional[datetime]:
        return self._started_wall_time

    def projected_end_wall_time(self) -> Optional[datetime]:
        """Live projected end time based on remaining seconds (adjusts after pauses)."""
        self._sync()
        if self._state == TimerState.IDLE:
            return self._wall_clock() + timedelta(seconds=self._total_seconds)
        if self._state == TimerState.FINISHED:
            return self._wall_clock()
        return self._wall_clock() + timedelta(seconds=self._remaining_seconds)

    def _sync(self) -> None:
        if self._state == TimerState.RUNNING and self._end_monotonic is not None:
            remaining = self._end_monotonic - self._clock()
            if remaining <= 0.0:
                self._remaining_seconds = 0.0
                self._end_monotonic = None
                self._state = TimerState.FINISHED
            else:
                self._remaining_seconds = remaining

    def set_duration(self, total_seconds: float) -> None:
        """Update total duration and reset timer cleanly to IDLE."""
        self._total_seconds = max(0.0, float(total_seconds))
        self.reset()

    def start(self) -> bool:
        """Start countdown from IDLE (or restart cleanly if FINISHED)."""
        self._sync()
        if self._state == TimerState.RUNNING:
            return False
        if self._state == TimerState.FINISHED:
            self._remaining_seconds = self._total_seconds
        if self._state == TimerState.IDLE or self._started_wall_time is None:
            self._started_wall_time = self._wall_clock()
        self._end_monotonic = self._clock() + self._remaining_seconds
        self._state = TimerState.RUNNING
        return True

    def pause(self) -> bool:
        """Pause an active countdown, preserving exact sub-second remaining time."""
        self._sync()
        if self._state != TimerState.RUNNING:
            return False
        self._end_monotonic = None
        self._state = TimerState.PAUSED
        return True

    def resume(self) -> bool:
        """Resume a paused countdown from the preserved remaining time."""
        self._sync()
        if self._state != TimerState.PAUSED:
            return False
        self._end_monotonic = self._clock() + self._remaining_seconds
        self._state = TimerState.RUNNING
        return True

    def reset(self) -> None:
        """Restore the original duration and return to IDLE state."""
        self._remaining_seconds = self._total_seconds
        self._end_monotonic = None
        self._started_wall_time = None
        self._state = TimerState.IDLE

    def formatted_time(self, *, show_hours: bool | None = None) -> str:
        """Format remaining time dynamically without dipping below zero.

        Dynamic format (default when ``show_hours is None``):
        - >= 60 minutes (3600s): ``HH:MM:SS`` (e.g., ``01:30:00``, ``01:15:00``, ``01:00:00``)
        - < 60 minutes (<3600s): ``MM:SS`` (e.g., ``59:59``, ``30:00``, ``00:10``, ``00:00``)
        """
        self._sync()
        if self._remaining_seconds <= 0.0:
            total_whole = 0
        elif self._state == TimerState.IDLE:
            total_whole = int(round(self._total_seconds))
        else:
            total_whole = min(int(round(self._total_seconds)), math.ceil(self._remaining_seconds))

        use_hours = (total_whole >= 3600) if show_hours is None else show_hours

        if use_hours:
            hours = total_whole // 3600
            minutes = (total_whole % 3600) // 60
            seconds = total_whole % 60
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        minutes = total_whole // 60
        seconds = total_whole % 60
        return f"{minutes:02d}:{seconds:02d}"


class CompetitionSession:
    """Holds the selected competition category and isolates Test Mode from the live exam.

    Running, pausing, resetting, or finishing the 10-second Test Timer NEVER alters
    the selected competition category or the real competition countdown engine.
    """

    def __init__(
        self,
        initial_category: CompetitionCategory | str = "A",
        *,
        test_duration_seconds: float = TEST_DURATION_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._clock = clock
        self._wall_clock = wall_clock
        self._test_duration_seconds = float(test_duration_seconds)

        self._category: CompetitionCategory = (
            initial_category
            if isinstance(initial_category, CompetitionCategory)
            else get_category(initial_category)
        )
        self._competition_engine = CountdownEngine(
            self._category.duration_seconds,
            clock=clock,
            wall_clock=wall_clock,
        )
        self._test_engine = CountdownEngine(
            self._test_duration_seconds,
            clock=clock,
            wall_clock=wall_clock,
        )
        self._is_test_mode: bool = False

    @property
    def category(self) -> CompetitionCategory:
        return self._category

    @property
    def is_test_mode(self) -> bool:
        return self._is_test_mode

    @property
    def competition_engine(self) -> CountdownEngine:
        return self._competition_engine

    @property
    def test_engine(self) -> CountdownEngine:
        return self._test_engine

    @property
    def active_engine(self) -> CountdownEngine:
        return self._test_engine if self._is_test_mode else self._competition_engine

    @property
    def active_label(self) -> str:
        if self._is_test_mode:
            return f"TEST MODE  ·  {int(round(self._test_duration_seconds))}-SECOND CHECK"
        return f"OFFICIAL EXAMINATION  ·  {self._category.display_label}"

    @property
    def active_duration_description(self) -> str:
        if self._is_test_mode:
            return f"TEST DURATION: {int(round(self._test_duration_seconds))} SECONDS"
        return f"ALLOCATED: {self._category.duration_minutes} MINUTES"

    def select_category(self, category: CompetitionCategory | str) -> CompetitionCategory:
        """Select a competition category and automatically assign its 75m/90m duration."""
        resolved = category if isinstance(category, CompetitionCategory) else get_category(category)
        self._category = resolved
        self._competition_engine.set_duration(resolved.duration_seconds)
        return resolved

    def enter_test_mode(self, *, auto_start: bool = False) -> None:
        """Switch into isolated 10-second Test Timer mode without touching competition state.

        Follows manual-start behavior by default: displays 00:10 at 100% in IDLE state
        until the organizer explicitly presses Play (Start).
        """
        self._is_test_mode = True
        self._test_engine.set_duration(self._test_duration_seconds)
        if auto_start:
            self._test_engine.start()

    def exit_test_mode(self) -> None:
        """Leave Test Mode; selected category and competition timer remain untouched."""
        self._test_engine.reset()
        self._is_test_mode = False

    def is_competition_active(self) -> bool:
        """Return True if a real competition timer is currently running or paused."""
        return (
            not self._is_test_mode
            and self._competition_engine.state in (TimerState.RUNNING, TimerState.PAUSED)
        )
