"""Streak rules, including the December 2026 mornings that published a wrong 0 and 1."""

from __future__ import annotations

import datetime as dt
import unittest

from github_calendar import compute_streak

TODAY = dt.date(2026, 12, 22)


def history(*recent: int, before: int = 100) -> dict[dt.date, int]:
    counts = [0] + [1] * before + list(recent)
    return {TODAY - dt.timedelta(days=len(counts) - 1 - i): n for i, n in enumerate(counts)}


class StreakTest(unittest.TestCase):
    def test_unbroken(self) -> None:
        s = compute_streak(history(1, 1, 1))
        self.assertEqual((s.current, s.longest, s.pending), (103, 103, False))

    def test_today_empty_is_not_a_break(self) -> None:
        s = compute_streak(history(1, 1, 0))
        self.assertEqual((s.current, s.end), (102, TODAY - dt.timedelta(days=1)))

    def test_yesterday_not_counted_yet(self) -> None:
        s = compute_streak(history(1, 0, 0))
        self.assertEqual((s.current, s.pending), (101, True))

    def test_late_day_followed_by_activity(self) -> None:
        s = compute_streak(history(1, 0, 1, 0))
        self.assertEqual((s.current, s.pending), (101, True))

    def test_settled_gap_is_a_real_break(self) -> None:
        s = compute_streak(history(0, 1, 1, 1, 0))
        self.assertEqual((s.current, s.longest, s.pending), (3, 100, False))

    def test_long_inactive(self) -> None:
        self.assertEqual(compute_streak(history(0, 0, 0, 0, 0, 0)).current, 0)


if __name__ == "__main__":
    unittest.main()
