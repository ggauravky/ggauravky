"""One small drawing per project, showing what the product does.

Each function draws inside 384x128 using the shared palette. To add a project, add a
function here under its slug; a project without one simply gets no drawing.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable

Colours = dict[str, str]


def box(x: float, y: float, w: float, h: float, fill: str, r: float = 0) -> str:
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}"/>'


def dot(x: float, y: float, r: float, fill: str) -> str:
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}"/>'


def small(x: float, y: float, value: str, c: Colours, anchor: str = "start") -> str:
    return f'<text x="{x:g}" y="{y:g}" font-size="13" fill="{c["muted"]}" text-anchor="{anchor}">{value}</text>'


def instax(c: Colours) -> str:
    """A row of posts; the first one has just been liked."""
    heart = "M8 14.500C2 10 0 7 0 4.300A4.200 4.200 0 0 1 8 2.500 4.200 4.200 0 0 1 16 4.300C16 7 14 10 8 14.500Z"
    out = ""
    for i, likes in enumerate((108, 72, 54, 90)):
        x = i * 98
        out += box(x, 0, 90, 90, c["ramp0"], 6)
        out += f'<path d="{heart}" transform="translate({x} 104)" fill="{c["accent"] if i == 0 else c["rule"]}"/>'
        out += box(x + 24, 109, likes / 2, 5, c["ink"] if i == 0 else c["rule"], 2.5)
    out += dot(62, 28, 11, c["accent"]) + f'<path d="M0 76L30 42 52 66 66 54 90 78V84a6 6 0 0 1-6 6H6a6 6 0 0 1-6-6Z" fill="{c["ramp3"]}"/>'
    out += "".join(box(98 + 14 + k * 17, 72 - h, 11, h + 18, c["ramp2"]) for k, h in enumerate((22, 44, 30, 54)))
    out += f'<path d="M241 74C221 60 223 32 241 16 259 32 261 60 241 74Z" fill="{c["ramp3"]}"/>' + box(239.500, 40, 3, 50, c["ink"])
    out += "".join(f'<path d="M294 {y}q11.250 -12 22.500 0t22.500 0 22.500 0 22.500 0v8q-11.250 12 -22.500 0t-22.500 0 -22.500 0 -22.500 0Z" fill="{f}"/>' for y, f in ((26, c["ramp1"]), (46, c["ramp2"]), (66, c["ramp3"])))
    return out


def insightaudio(c: Colours) -> str:
    """Sound becomes a transcript, and an answer points back at the line it came from."""
    heights = (14, 30, 52, 24, 66, 84, 40, 58, 92, 70, 34, 50, 78, 44, 20, 36, 14)
    out = "".join(box(i * 7, 50 - h / 2, 4, h, c["accent"], 2) for i, h in enumerate(heights))
    for i, width in enumerate((92, 78, 96, 64, 88, 72)):
        out += box(148, 8 + i * 16, width, 6, c["accent"] if i == 2 else c["rule"], 3)
    out += f'<path d="M250 43C274 43 262 21 288 21" fill="none" stroke="{c["accent"]}" stroke-width="2"/>' + dot(290, 21, 4, c["accent"])
    for i, width in enumerate((82, 88, 70, 48)):
        out += box(302 if i == 0 else 290, 18 + i * 18, width - (12 if i == 0 else 0), 6, c["ink"], 3)
    return out + small(0, 124, "Recording", c) + small(148, 124, "Transcript", c) + small(290, 124, "Cited answer", c)


def smartmess(c: Colours) -> str:
    """A week of hostel meals: filled when eaten, faint when skipped."""
    eaten = ("1110111", "1111101", "0111110")
    out = ""
    for row, (meal, week) in enumerate(zip(("Breakfast", "Lunch", "Dinner"), eaten)):
        y = 16 + row * 36
        out += small(0, y + 5, meal, c)
        for day, ate in enumerate(week):
            x = 100 + day * 44
            out += dot(x, y, 14, c["accent"] if ate == "1" else c["ramp0"])
            if ate == "1":
                out += dot(x, y, 8, c["ramp1"])
    return out + "".join(small(100 + i * 44, 124, d, c, "middle") for i, d in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")))


def truecert(c: Colours) -> str:
    """A certificate, the code printed on it, and the public check that it is genuine."""
    out = box(0, 0, 148, 100, c["ramp0"], 4)
    out += box(16, 18, 74, 8, c["ink"], 4) + box(16, 38, 112, 5, c["muted"], 2.5) + box(16, 51, 92, 5, c["muted"], 2.5)
    out += f'<path d="M108 74l-7 22 11-6 11 6-7-22Z" fill="{c["ramp3"]}"/>' + dot(112, 72, 13, c["accent"]) + box(16, 78, 48, 3, c["ink"])
    bits = int.from_bytes(hashlib.sha256(b"TrueCert").digest(), "big")
    n, u, x0 = 14, 7, 186
    corners = ((0, 0), (n - 5, 0), (0, n - 5))
    modules = ""
    for i in range(n * n):
        col, row = i % n, i // n
        if not any(a - 1 <= col <= a + 5 and b - 1 <= row <= b + 5 for a, b in corners) and bits >> (i * 7 % 256) & 1:
            modules += f"M{x0 + col * u} {1 + row * u}h{u}v{u}h-{u}Z"
    out += f'<path shape-rendering="crispEdges" d="{modules}" fill="{c["ink"]}"/>'
    for a, b in corners:
        x, y = x0 + a * u, 1 + b * u
        out += f'<path fill-rule="evenodd" d="M{x} {y}h{5 * u}v{5 * u}h-{5 * u}ZM{x + u} {y + u}v{3 * u}h{3 * u}v-{3 * u}Z" fill="{c["ink"]}"/>'
        out += box(x + 2 * u, y + 2 * u, u, u, c["accent"])
    out += dot(346, 50, 30, c["accent"]) + f'<path d="M332 51l10 10 19-21" fill="none" stroke="{c["page"]}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
    return out + small(0, 124, "Issued", c) + small(186, 124, "Scanned", c) + small(346, 124, "Verified", c, "middle")


ART: dict[str, Callable[[Colours], str]] = {
    "instax": instax,
    "insightaudio": insightaudio,
    "smartmess": smartmess,
    "truecert": truecert,
}
