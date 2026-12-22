"""Shared palette, type and tile helpers. Every generated asset reads from here.

Text lives in 400px tiles: two sit side by side on a desktop profile and wrap to one
column on a phone, so type never shrinks below a readable size.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "data" / "profile.json"
GENERATED_DIR = ROOT / "assets" / "generated"
SECTIONS_DIR = ROOT / "assets" / "sections"

MODES = ("light", "dark")
TILE = 400
WIDE = 804

# Neutral greys plus one accent (marigold). snake.yml repeats the ramp; validate-assets.py checks it matches.
PALETTE: dict[str, dict[str, str]] = {
    "light": {
        "page": "#FFFFFF",  # only for marks cut out of an accent shape
        "ink": "#1F1F1F",
        "muted": "#666666",
        "rule": "#E2E2E2",
        "accent": "#B97900",
        "ramp0": "#EBEBEB",
        "ramp1": "#F3DFB0",
        "ramp2": "#E2B95C",
        "ramp3": "#C08A1A",
        "ramp4": "#8A5A00",
    },
    "dark": {
        "page": "#1A1A1A",
        "ink": "#F0F0F0",
        "muted": "#9E9E9E",
        "rule": "#333333",
        "accent": "#F0B43C",
        "ramp0": "#262626",
        "ramp1": "#4A3A14",
        "ramp2": "#80601A",
        "ramp3": "#BC8A26",
        "ramp4": "#F0B43C",
    },
}

# The same stack GitHub uses, so the tiles read as part of the page.
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"


def load_profile() -> dict:
    return json.loads(PROFILE_PATH.read_text(encoding="utf-8"))


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def svg(width: int, height: int, title: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="t" font-family="{FONT}">\n'
        f'<title id="t">{esc(title)}</title>\n{body}\n</svg>\n'
    )


def text(x: float, y: float, value: object, size: int, fill: str, weight: int = 400, extra: str = "") -> str:
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}"{extra}>{esc(value)}</text>'


def wrap(value: str, limit: int) -> list[str]:
    lines: list[str] = []
    for word in value.split():
        if lines and len(lines[-1]) + 1 + len(word) <= limit:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    return lines


def paragraph(x: float, y: float, value: str, size: int, fill: str, limit: int, leading: int) -> str:
    return "".join(text(x, y + i * leading, line, size, fill) for i, line in enumerate(wrap(value, limit)))


def write_if_changed(path: Path, content: str) -> bool:
    payload = content.encode("utf-8")
    if path.exists() and path.read_bytes() == payload:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return True


def picture(asset: str, alt: str, width: int | None = TILE) -> str:
    """One-line light/dark <picture> of a committed asset (one line: stray whitespace would break tile rows)."""
    size = f' width="{width}"' if width else ""
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{asset}-dark.svg" />'
        f'<img src="./assets/{asset}-light.svg" alt="{esc(alt)}"{size} /></picture>'
    )
