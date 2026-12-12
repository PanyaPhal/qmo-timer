"""Unit tests for dynamic HH:MM:SS / MM:SS formatting, lag resilience, reset, and Test Mode isolation."""

from __future__ import annotations

from datetime import datetime, timedelta
import unittest

from qmo_timer.config import CATEGORIES, TEST_DURATION_SECONDS, get_category
from qmo_timer.timer_engine import CompetitionSession, CountdownEngine, TimerState


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class FakeWallClock:
    def __init__(self, start: datetime) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


class TestCountdownEngineAndSession(unittest.TestCase):
    def test_category_time_rules(self) -> None:
        self.assertEqual(get_category("A").duration_minutes, 75)
        self.assertEqual(get_category("category a").duration_seconds, 75 * 60)

        for code in ("B", "C", "D", "E", "F", "B-F", "B–F", "G", "Open", "Category H"):
            cat = get_category(code)
            self.assertEqual(cat.duration_minutes, 90, f"{code} must automatically get 90 min")

        self.assertGreaterEqual(len(CATEGORIES), 6)

    def test_dynamic_time_formatting_threshold(self) -> None:
        clock = FakeClock(0.0)

        # >= 60 minutes -> HH:MM:SS
        self.assertEqual(CountdownEngine(90 * 60, clock=clock).formatted_time(), "01:30:00")
        self.assertEqual(CountdownEngine(75 * 60, clock=clock).formatted_time(), "01:15:00")
        self.assertEqual(CountdownEngine(60 * 60, clock=clock).formatted_time(), "01:00:00")

        # Transition across the 60-minute boundary automatically switches HH:MM:SS -> MM:SS
        engine = CountdownEngine(60 * 60 + 2, clock=clock)
        self.assertEqual(engine.formatted_time(), "01:00:02")
        engine.start()
        clock.advance(2.0)
        self.assertEqual(engine.formatted_time(), "01:00:00")
        clock.advance(0.1)  # 3599.9s -> ceil = 3600 -> 01:00:00
        self.assertEqual(engine.formatted_time(), "01:00:00")
        clock.advance(1.0)  # 3598.9s -> ceil = 3599 -> 59:59
        self.assertEqual(engine.formatted_time(), "59:59")

        # < 60 minutes -> MM:SS
        self.assertEqual(CountdownEngine(30 * 60, clock=clock).formatted_time(), "30:00")
        self.assertEqual(CountdownEngine(10, clock=clock).formatted_time(), "00:10")
        self.assertEqual(CountdownEngine(0, clock=clock).formatted_time(), "00:00")

    def test_accurate_timing_under_simulated_lag(self) -> None:
        clock = FakeClock(500.0)
        wall = FakeWallClock(datetime(2026, 12, 13, 13, 30, 0))
        engine = CountdownEngine(90 * 60, clock=clock, wall_clock=wall)

        self.assertTrue(engine.start())
        clock.advance(47.25)
        wall.advance(47.25)

        self.assertAlmostEqual(engine.remaining_seconds, 5400.0 - 47.25, places=6)
        self.assertEqual(engine.formatted_time(), "01:29:13")
        self.assertAlmostEqual(engine.progress, (5400.0 - 47.25) / 5400.0, places=6)

    def test_pause_resume_reset_and_zero_clamp(self) -> None:
        clock = FakeClock(100.0)
        engine = CountdownEngine(75 * 60, clock=clock)

        engine.start()
        clock.advance(600.5)  # 64m 59.5s -> 01:05:00
        self.assertTrue(engine.pause())
        self.assertAlmostEqual(engine.remaining_seconds, 3899.5, places=6)
        self.assertEqual(engine.formatted_time(), "01:05:00")

        # Elapsed time while paused must not reduce remaining time
        clock.advance(250.0)
        self.assertAlmostEqual(engine.remaining_seconds, 3899.5, places=6)

        self.assertTrue(engine.resume())
        clock.advance(3950.0)  # Overshoot past 0
        self.assertEqual(engine.state, TimerState.FINISHED)
        self.assertEqual(engine.remaining_seconds, 0.0)
        self.assertEqual(engine.progress, 0.0)
        self.assertEqual(engine.formatted_time(), "00:00")

        engine.reset()
        self.assertEqual(engine.state, TimerState.IDLE)
        self.assertEqual(engine.formatted_time(), "01:15:00")
        self.assertAlmostEqual(engine.progress, 1.0)

    def test_isolated_ten_second_test_mode_does_not_affect_competition(self) -> None:
        clock = FakeClock(200.0)
        session = CompetitionSession("B", clock=clock)
        self.assertEqual(session.category.display_label, "CATEGORY B")
        self.assertEqual(session.competition_engine.formatted_time(), "01:30:00")

        # Start real competition, let 120s pass, then pause
        session.competition_engine.start()
        clock.advance(120.0)
        session.competition_engine.pause()
        self.assertEqual(session.competition_engine.formatted_time(), "01:28:00")

        # Enter isolated 10-second Test Mode (manual start by default: IDLE at 00:10, 100%)
        session.enter_test_mode()
        self.assertTrue(session.is_test_mode)
        self.assertEqual(session.active_engine.state, TimerState.IDLE)
        self.assertEqual(session.active_engine.total_seconds, TEST_DURATION_SECONDS)
        self.assertEqual(session.active_engine.formatted_time(), "00:10")
        self.assertAlmostEqual(session.active_engine.progress, 1.0, places=6)
        self.assertFalse(session.is_competition_active())

        # Explicitly press Play (Start) to begin the 10-second countdown
        self.assertTrue(session.active_engine.start())
        self.assertEqual(session.active_engine.state, TimerState.RUNNING)

        clock.advance(4.0)
        self.assertEqual(session.active_engine.formatted_time(), "00:06")
        self.assertAlmostEqual(session.active_engine.progress, 0.6, places=6)

        clock.advance(8.0)
        self.assertEqual(session.active_engine.state, TimerState.FINISHED)
        self.assertEqual(session.active_engine.formatted_time(), "00:00")

        # Exit Test Mode -> original category & paused competition timer are 100% untouched!
        session.exit_test_mode()
        self.assertFalse(session.is_test_mode)
        self.assertEqual(session.category.display_label, "CATEGORY B")
        self.assertEqual(session.competition_engine.state, TimerState.PAUSED)
        self.assertEqual(session.competition_engine.formatted_time(), "01:28:00")
        self.assertTrue(session.is_competition_active())


if __name__ == "__main__":
    unittest.main()
