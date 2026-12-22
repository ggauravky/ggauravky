"""Build README.md from templates/README.template.md and data/profile.json."""

from __future__ import annotations

import re
import sys

from profile_theme import ROOT, WIDE, esc, load_profile, picture

TEMPLATE = ROOT / "templates" / "README.template.md"
README = ROOT / "README.md"


def linked(href: str, content: str) -> str:
    return f'<a href="{esc(href)}">{content}</a>'


def links(p: dict, *keys: str) -> str:
    """Links are images because GitHub paints text links blue."""
    return "\n".join(linked(p["links"][k]["url"], picture(f"sections/link-{k}", p["links"][k]["label"], None)) for k in keys)


def project_row(proj: dict) -> str:
    """Details (open the source), then the drawing (opens the live site when there is one)."""
    target = proj.get("live") or proj["repository"]
    where = "live site" if proj.get("live") else "source"
    art = picture(f"sections/art-{proj['slug']}", f"{proj['name']}: {proj['signal']} Open the {where}.")
    details = picture(
        f"sections/project-{proj['slug']}",
        f"{proj['name']}, {proj['category'].lower()}. {proj['summary']} Built with {', '.join(proj['stack'])}. Read the source.",
    )
    return f"<p>{linked(proj['repository'], details)}\n{linked(target, art)}</p>"


def render(p: dict) -> str:
    role = p["role"]
    blocks = {
        "masthead": picture("sections/name", p["name"]) + "\n" + picture("sections/intro", f"{p['title']}. {p['positioning']}"),
        "links_top": links(p, "portfolio", "linkedin", "email"),
        "links_bottom": links(p, "email", "linkedin", "portfolio", "leetcode", "geeksforgeeks"),
        "streak": picture("generated/streak", "Total contributions, current streak and longest streak", 500)
        + "\n"
        + picture("generated/pace", "Days until the next streak milestone, daily average and best day", 300),
        "run": picture("generated/run", "Contributions per day since the first one, with the current streak highlighted", WIDE),
        "projects": "\n\n".join(project_row(proj) for proj in p["featuredProjects"]),
        "capabilities": "\n".join(
            picture(f"sections/build-{c['slug']}", f"{c['name']}: {c['detail']} {', '.join(t['label'] for t in c['tools'])}.")
            for c in p["capabilities"]
        ),
        "github": picture("generated/milestones", "GitHub milestones: commits, pull requests, followers, stars and repositories")
        + "\n"
        + picture("generated/languages", "Most used languages in public repositories"),
        "snake": picture("generated/snake", "A snake eating its way through the past year of contributions", WIDE),
        "now": picture("sections/now", f"{role['title']} at {role['company']}. Working on: {'; '.join(p['focus'])}.")
        + "\n"
        + picture("sections/study", "; ".join(f"{e['credential']}, {e['institution']}" for e in p["education"])),
    }
    text = TEMPLATE.read_text(encoding="utf-8")
    for key, value in blocks.items():
        text = text.replace("{{" + key + "}}", value)
    leftover = re.findall(r"\{\{[^}]+\}\}", text)
    if leftover:
        raise RuntimeError(f"unresolved template placeholders: {leftover}")
    return text


def main() -> int:
    README.write_text(render(load_profile()), encoding="utf-8", newline="\n")
    print("README.md built")
    return 0


if __name__ == "__main__":
    sys.exit(main())
