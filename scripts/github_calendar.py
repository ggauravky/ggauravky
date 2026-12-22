"""Read GitHub's public contribution calendar and work out the streak from it."""

from __future__ import annotations

import datetime as dt
import re
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser

# GitHub can credit a day late (it has filled in days up to two days afterwards), so an
# empty day this recent is "not counted yet", not a broken streak.
SETTLE_DAYS = 3
ONE_DAY = dt.timedelta(days=1)


class CalendarParser(HTMLParser):
    """Collects {cell id: date} and {cell id: count}; the count only exists in the tooltip text."""

    def __init__(self) -> None:
        super().__init__()
        self.dates: dict[str, dt.date] = {}
        self.counts: dict[str, int] = {}
        self._tooltip_for: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "td" and values.get("data-date") and values.get("id"):
            self.dates[values["id"]] = dt.date.fromisoformat(values["data-date"])
        elif tag == "tool-tip":
            self._tooltip_for = values.get("for")

    def handle_data(self, data: str) -> None:
        if self._tooltip_for:
            match = re.match(r"\s*(No|[\d,]+) contributions?\b", data)
            if match:
                number = match.group(1)
                self.counts[self._tooltip_for] = 0 if number == "No" else int(number.replace(",", ""))
                self._tooltip_for = None


def parse_calendar(page: str) -> dict[dt.date, int]:
    parser = CalendarParser()
    parser.feed(page)
    missing = parser.dates.keys() - parser.counts.keys()
    if not parser.dates or missing:
        raise RuntimeError(f"calendar page not understood: {len(parser.dates)} days, {len(missing)} without a count")
    return {day: parser.counts[cell] for cell, day in parser.dates.items()}


def fetch_page(username: str, query: str = "") -> dict[dt.date, int]:
    url = f"https://github.com/users/{username}/contributions{query}"
    request = urllib.request.Request(url, headers={"User-Agent": "profile-readme-generator/3.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return parse_calendar(response.read().decode("utf-8", errors="replace"))


def fetch_history(username: str) -> dict[dt.date, int]:
    """Every day from the first contribution to today, oldest first."""
    recent = fetch_page(username)
    today = max(recent)
    history = dict(recent)
    for year in range(today.year, 2007, -1):
        page = fetch_page(username, f"?from={year}-01-01&to={year}-12-31")
        history.update({day: n for day, n in page.items() if day <= today})
        if not any(page.values()):
            break
    active = [day for day, n in history.items() if n]
    if not active:
        raise RuntimeError("calendar contains no contributions")
    first = min(active)
    return {first + ONE_DAY * i: history.get(first + ONE_DAY * i, 0) for i in range((today - first).days + 1)}


@dataclass(frozen=True)
class Streak:
    current: int
    start: dt.date | None
    end: dt.date | None
    longest: int
    pending: bool  # a recent day is still empty and may yet be filled in


def compute_streak(days: dict[dt.date, int]) -> Streak:
    """Current and longest run. Recomputed from scratch, so late-credited days repair themselves.

    Today being empty never ends a run. An empty day inside the settle window leaves the
    run standing up to the day before it, with its end date reported; once the window has
    passed and the day is still empty, the run is over.
    """
    today = max(days)
    longest = run = 0
    for day in sorted(days):
        run = run + 1 if days[day] else 0
        longest = max(longest, run)

    unsettled = [today - ONE_DAY * i for i in range(1, SETTLE_DAYS + 1)]
    empty = [day for day in unsettled if days.get(day, 0) == 0]
    end = min(empty) - ONE_DAY if empty else (today if days[today] else today - ONE_DAY)
    current = 0
    while days.get(end - ONE_DAY * current, 0):
        current += 1
    if not current and empty:
        # Nothing before the empty day either: count whatever has happened since.
        end = today if days[today] else today - ONE_DAY
        while days.get(end - ONE_DAY * current, 0):
            current += 1
        empty = []
    if not current:
        return Streak(0, None, None, longest, False)
    return Streak(current, end - ONE_DAY * (current - 1), end, longest, bool(empty))
