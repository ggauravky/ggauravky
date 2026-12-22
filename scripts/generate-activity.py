"""Draw the streak: its length, the totals, and every day so far as one silhouette."""

from __future__ import annotations

import datetime as dt
import sys

from github_calendar import Streak, compute_streak, fetch_history
from profile_theme import GENERATED_DIR, MODES, PALETTE, TILE, WIDE, load_profile, svg, text, write_if_changed

ASSETS = ("streak", "totals", "run")


def nice(day: dt.date) -> str:
    return f"{day.day} {day:%B %Y}"


def render_streak(s: Streak, mode: str) -> str:
    c = PALETTE[mode]
    unit = "day in a row" if s.current == 1 else "days in a row"
    if not s.current:
        note = "The next one starts with the next commit"
    elif s.pending:
        note = f"Counted through {nice(s.end)}"
    else:
        note = f"Every day since {nice(s.start)}"
    body = (
        f'<text x="-4" y="70" font-size="84" font-weight="700" fill="{c["accent"]}" letter-spacing="-2">{s.current}'
        f'<tspan dx="12" font-size="22" font-weight="600" fill="{c["ink"]}" letter-spacing="0">{unit}</tspan></text>'
        + text(0, 106, note, 16, c["muted"])
    )
    return svg(TILE, 120, f"{s.current} {unit}. {note}.", body)


def render_totals(days: dict[dt.date, int], s: Streak, mode: str) -> str:
    c = PALETTE[mode]
    best = max(days, key=lambda d: days[d])
    rows = [
        (f"{sum(days.values()):,}", f"contributions since {min(days):%B %Y}"),
        (f"{days[best]}", f"on the busiest day, {nice(best)}"),
    ]
    if s.longest > s.current:
        rows.append((f"{s.longest}", "days, the longest run"))
    else:
        run = [n for day, n in days.items() if s.start and s.start <= day <= s.end]
        rows.append((f"{sum(run) / max(1, len(run)):.1f}", "a day on average during this run"))
    body = "".join(
        text(0, 40 + i * 33, value, 18, c["ink"], 600) + text(62, 40 + i * 33, label, 16, c["muted"])
        for i, (value, label) in enumerate(rows)
    )
    return svg(TILE, 120, "; ".join(f"{v} {label}" for v, label in rows), body)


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
            body += text(round(i * step, 1), 134, label, 14, c["muted"])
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
        write_if_changed(GENERATED_DIR / f"streak-{mode}.svg", render_streak(s, mode))
        write_if_changed(GENERATED_DIR / f"totals-{mode}.svg", render_totals(days, s, mode))
        write_if_changed(GENERATED_DIR / f"run-{mode}.svg", render_run(days, s, mode))
    return 0


if __name__ == "__main__":
    sys.exit(main())
