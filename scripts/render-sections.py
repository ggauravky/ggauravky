"""Render the tiles that only change when data/profile.json does."""

from __future__ import annotations

import json
import re
import sys
import urllib.request

from profile_theme import MODES, PALETTE, ROOT, SECTIONS_DIR, TILE, load_profile, paragraph, svg, text, wrap, write_if_changed

ICONS_PATH = ROOT / "data" / "icons.json"


def fetch_icon(slug: str) -> str:
    """Path data for one Simple Icons glyph (CC0), checked before it goes into an SVG."""
    if not re.fullmatch(r"[a-z0-9]+", slug):
        raise RuntimeError(f"invalid icon slug {slug!r}")
    request = urllib.request.Request(f"https://cdn.simpleicons.org/{slug}", headers={"User-Agent": "profile-readme-generator/3.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        paths = re.findall(r'<path[^>]*\sd="([^"]+)"', response.read().decode("utf-8", errors="replace"))
    if len(paths) != 1 or not re.fullmatch(r"[MmLlHhVvCcSsQqTtAaZzEe0-9.,\-\s]+", paths[0]):
        raise RuntimeError(f"unexpected icon payload for {slug}")
    return paths[0]


def load_icons(profile: dict) -> dict[str, str]:
    """Icons are cached in data/icons.json; only newly added tools touch the network."""
    icons = json.loads(ICONS_PATH.read_text(encoding="utf-8")) if ICONS_PATH.exists() else {}
    wanted = [tool["slug"] for cap in profile["capabilities"] for tool in cap["tools"]]
    kept = {slug: icons.get(slug) or fetch_icon(slug) for slug in wanted}
    write_if_changed(ICONS_PATH, json.dumps(kept, indent=2, sort_keys=True) + "\n")
    return kept


def name_tile(p: dict, c: dict[str, str]) -> str:
    first, rest = p["name"].split(" ", 1)
    spacing = ' letter-spacing="-1.5"'
    return svg(TILE, 136, p["name"], text(-3, 54, first, 60, c["ink"], 700, spacing) + text(-3, 116, rest, 60, c["ink"], 700, spacing))


def intro_tile(p: dict, c: dict[str, str]) -> str:
    body = text(0, 26, p["title"], 18, c["ink"], 600) + paragraph(0, 54, p["positioning"], 18, c["muted"], 40, 26)
    return svg(TILE, 136, f"{p['title']}. {p['positioning']}", body)


def action(y: float, label: str, c: dict[str, str]) -> str:
    """How every link looks: ink text with a short accent rule under it."""
    return text(0, y, label, 15, c["ink"], 600) + f'<rect x="0" y="{y + 7:g}" width="22" height="3" fill="{c["accent"]}"/>'


def link_tile(label: str, c: dict[str, str]) -> str:
    width = round(len(label) * 8.2) + 24
    body = action(22, label, c)
    return svg(width, 40, label, body)


def project_tile(proj: dict, c: dict[str, str]) -> str:
    body = (
        text(-1, 34, proj["name"], 28, c["ink"], 700, ' letter-spacing="-.4"')
        + paragraph(0, 62, proj["summary"], 16, c["muted"], 46, 23)
        + (action(122, "Open the live site", c) if proj.get("live") else "")
    )
    return svg(TILE, 146, f"{proj['name']}: {proj['summary']}", body)


def built_tile(proj: dict, c: dict[str, str]) -> str:
    stack = ", ".join(proj["stack"])
    signal = wrap(proj["signal"], 48)
    body = (
        paragraph(0, 34, proj["signal"], 16, c["ink"], 48, 23)
        + paragraph(0, 34 + 23 * len(signal) + 5, stack, 15, c["muted"], 50, 22)
        + action(122, "Read the source", c)
    )
    return svg(TILE, 146, f"How {proj['name']} is built: {proj['signal']} {stack}", body)


def capability_tile(cap: dict, icons: dict[str, str], c: dict[str, str]) -> str:
    body = text(0, 20, cap["name"], 17, c["ink"], 600) + text(0, 44, cap["detail"], 15, c["muted"])
    for i, tool in enumerate(cap["tools"]):
        x = i * 98
        body += f'<path transform="translate({x:g} 60) scale(.75)" fill="{c["ink"]}" d="{icons[tool["slug"]]}"/>'
        body += text(x + 24, 74, tool["label"], 13, c["ink"])
    tools = ", ".join(tool["label"] for tool in cap["tools"])
    return svg(TILE, 104, f"{cap['name']}: {cap['detail']} {tools}", body)


def now_tile(p: dict, c: dict[str, str]) -> str:
    role = p["role"]
    body = text(0, 20, role["title"], 17, c["ink"], 600) + text(0, 44, role["company"], 15, c["muted"])
    for i, item in enumerate(p["focus"]):
        body += text(0, 78 + i * 24, item, 15, c["muted"])
    return svg(TILE, 140, f"{role['title']} at {role['company']}. Working on: {'; '.join(p['focus'])}", body)


def study_tile(p: dict, c: dict[str, str]) -> str:
    body = ""
    for i, e in enumerate(p["education"]):
        body += text(0, 20 + i * 58, e["credential"], 17, c["ink"], 600) + text(0, 44 + i * 58, e["institution"], 15, c["muted"])
    return svg(TILE, 140, "; ".join(f"{e['credential']}, {e['institution']}" for e in p["education"]), body)


def main() -> int:
    p = load_profile()
    icons = load_icons(p)
    expected = set()
    for mode in MODES:
        c = PALETTE[mode]
        tiles = {"name": name_tile(p, c), "intro": intro_tile(p, c), "now": now_tile(p, c), "study": study_tile(p, c)}
        tiles |= {f"link-{key}": link_tile(link["label"], c) for key, link in p["links"].items()}
        for proj in p["featuredProjects"]:
            tiles[f"project-{proj['slug']}"] = project_tile(proj, c)
            tiles[f"built-{proj['slug']}"] = built_tile(proj, c)
        for cap in p["capabilities"]:
            tiles[f"build-{cap['slug']}"] = capability_tile(cap, icons, c)
        for name, content in tiles.items():
            path = SECTIONS_DIR / f"{name}-{mode}.svg"
            expected.add(path)
            write_if_changed(path, content)
    for stale in set(SECTIONS_DIR.glob("*.svg")) - expected:
        stale.unlink()
    print(f"{len(expected)} section tiles current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
