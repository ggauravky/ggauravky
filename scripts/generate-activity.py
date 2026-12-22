"""Draw the streak: its length, the totals, and every day so far as one silhouette."""

from __future__ import annotations

import datetime as dt
import math
import sys

from github_calendar import Streak, compute_streak, fetch_history
from profile_theme import GENERATED_DIR, MODES, PALETTE, WIDE, load_profile, svg, text, write_if_changed

ASSETS = ("streak", "pace", "run")
CARD, PACE = 500, 300  # together one 804px row; they stack on a phone


def nice(day: dt.date) -> str:
    return f"{day.day} {day:%B %Y}"


def short(day: dt.date, year: bool = True) -> str:
    return f"{day.day} {day:%b %Y}" if year else f"{day.day} {day:%b}"


def longest_span(days: dict[dt.date, int], length: int) -> tuple[dt.date, dt.date]:
    run = 0
    for day in sorted(days):
        run = run + 1 if days[day] else 0
        if run == length:
            return day - dt.timedelta(days=length - 1), day
    raise ValueError("no run of that length")


def next_goal(current: int) -> int:
    """The milestone the ring fills towards: 7, 30, 100, then every hundred days."""
    return next((g for g in (7, 30, 100) if g > current), (current // 100 + 1) * 100)


FLAME = "M12 0C13 5.500 19.500 8.500 19.500 15.500A7.500 7.500 0 0 1 4.500 15.500C4.500 12.500 6 10 7.800 8.200 8 10.200 8.800 11.400 10 12 9.500 7.500 10 3.500 12 0Z"


def render_streak(days: dict[dt.date, int], s: Streak, mode: str) -> str:
    """Total, current run in a ring that fills towards the next milestone, longest run."""
    c = PALETTE[mode]
    goal = next_goal(s.current)
    mid = ' text-anchor="middle"'
    if s.pending:
        dates = f"Counted to {short(s.end)}"
    elif s.start:
        dates = f"Since {short(s.start)}"
    else:
        dates = "Starts with the next commit"
    since = f"Since {min(days):%B %Y}"
    first, last = longest_span(days, s.longest)
    best = f"{short(first)} to now" if last == s.end else f"{short(first, first.year != last.year)} to {short(last)}"

    # The ring is open at the top, where the flame sits.
    cx, cy, r, gap = 250, 78, 50, math.radians(20)
    x, y = r * math.sin(gap), r * math.cos(gap)
    arc = f"M{cx + x:.2f} {cy - y:.2f}A{r} {r} 0 1 1 {cx - x:.2f} {cy - y:.2f}"
    filled = max(1.0, 100 * s.current / goal)
    ring = (
        "<style>@keyframes fill{from{stroke-dasharray:0 100}}"
        "@media (prefers-reduced-motion:no-preference){.fill{animation:fill 1.4s cubic-bezier(.2,.7,.2,1)}}</style>"
        f'<g fill="none" stroke-width="7" stroke-linecap="round"><path d="{arc}" stroke="{c["rule"]}"/>'
        f'<path class="fill" d="{arc}" pathLength="100" stroke-dasharray="{filled:.1f} 100" stroke="{c["accent"]}"/></g>'
        f'<path d="{FLAME}" transform="translate({cx - 14} 9) scale(1.17)" fill="{c["accent"]}"/>'
    )
    body = ring
    for x0, value, label, note, size, colour in (
        (80, f"{sum(days.values()):,}", "Contributions", since, 32, c["ink"]),
        (250, f"{s.current}", "Current streak", dates, 36, c["ramp4"]),
        (420, f"{s.longest}", "Longest streak", best, 32, c["ink"]),
    ):
        body += text(x0, 91, value, size, c["ink"], 700, mid)
        body += text(x0, 158, label, 17, colour, 600, mid) + text(x0, 182, note, 14, c["muted"], 400, mid)
    body += "".join(f'<rect x="{x0}" y="36" width="1" height="146" fill="{c["rule"]}"/>' for x0 in (160, 339))
    title = f"Current streak {s.current} days, {dates}. {sum(days.values()):,} contributions. Longest streak {s.longest} days."
    return svg(CARD, 198, title, body)


def render_pace(days: dict[dt.date, int], s: Streak, mode: str) -> str:
    c = PALETTE[mode]
    best = max(days, key=lambda d: days[d])
    goal = next_goal(s.current)
    run = [n for day, n in days.items() if s.start and s.start <= day <= s.end]
    left = goal - s.current
    rows = [
        (f"{left}", f"day{'' if left == 1 else 's'} to go until {goal}"),
        (f"{sum(run) / max(1, len(run)):.1f}", "contributions a day, on average"),
        (f"{days[best]}", f"on the best day, {short(best)}"),
    ]
    body = "".join(
        text(16, 52 + i * 48, value, 22, c["ink"], 700) + text(66, 52 + i * 48, label, 15, c["muted"])
        for i, (value, label) in enumerate(rows)
    )
    return svg(PACE, 198, "; ".join(f"{v} {label}" for v, label in rows), body)


def main_stretch(days: dict[dt.date, int]) -> dict[dt.date, int]:
    """Drop stray early days that are followed by a silence of two months or more."""
    active = [day for day in sorted(days) if days[day]]
    first = active[0]
    for before, after in zip(active, active[1:]):
        if (after - before).days > 60:
            first = after
    return {day: n for day, n in days.items() if day >= first}


def render_run(days: dict[dt.date, int], s: Streak, mode: str) -> str:
    """A step silhouette: one step per day, square-root height so single-commit days stay visible."""
    c = PALETTE[mode]
    base, top = 112, 8
    days = main_stretch(days)
    ordered = sorted(days)
    step = WIDE / len(ordered)
    peak = max(days.values()) ** 0.5

    def shape(chosen: list[dt.date], offset: int) -> str:
        path = [f"M{offset * step:.1f} {base}"]
        for i, day in enumerate(chosen):
            y = base - (6 + (base - top - 6) * days[day] ** 0.5 / peak) if days[day] else base
            path.append(f"V{y:.1f}H{(offset + i + 1) * step:.1f}")
        return "".join(path) + f"V{base}Z"

    split = ordered.index(s.start) if s.start else len(ordered)
    stop = ordered.index(s.end) + 1 if s.end else len(ordered)
    body = f'<path d="{shape(ordered[:split], 0)}" fill="{c["muted"]}" fill-opacity=".45"/>' if split else ""
    if s.start:
        body += f'<path d="{shape(ordered[split:stop], split)}" fill="{c["accent"]}"/>'
    if stop < len(ordered):
        body += f'<path d="{shape(ordered[stop:], stop)}" fill="{c["muted"]}" fill-opacity=".45"/>'
    for i, day in enumerate(ordered):
        if day.day == 1 and day.month % 3 == 1 and i * step < WIDE - 70:
            label = f"{day:%b %Y}" if day.month == 1 else f"{day:%b}"
            body += text(round(i * step, 1), 136, label, 17, c["muted"])
    title = (
        f"Contributions per day from {nice(ordered[0])} to {nice(ordered[-1])}. "
        f"The current run of {s.current} days is highlighted. Height is square-root scaled."
    )
    return svg(WIDE, 142, title, body)


def main() -> int:
    try:
        days = fetch_history(load_profile()["handle"])
    except (OSError, RuntimeError, ValueError) as exc:
        have = all((GENERATED_DIR / f"{a}-{m}.svg").exists() for a in ASSETS for m in MODES)
        print(f"calendar unavailable ({exc}); {'keeping previous snapshot' if have else 'no snapshot yet'}")
        return 0 if have else 1
    s = compute_streak(days)
    print(f"streak: current={s.current} ({s.start} to {s.end}) longest={s.longest} pending={s.pending} total={sum(days.values())}")
    for mode in MODES:
        write_if_changed(GENERATED_DIR / f"streak-{mode}.svg", render_streak(days, s, mode))
        write_if_changed(GENERATED_DIR / f"pace-{mode}.svg", render_pace(days, s, mode))
        write_if_changed(GENERATED_DIR / f"run-{mode}.svg", render_run(days, s, mode))
    return 0


if __name__ == "__main__":
    sys.exit(main())
