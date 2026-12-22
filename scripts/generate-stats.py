"""Snapshot GitHub milestones and top languages as two matching tiles.

Data comes from the GraphQL API (GITHUB_TOKEN in Actions) with an unauthenticated REST
fallback. If a refresh fails or looks wrong, the previous snapshot stays.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request

from profile_theme import GENERATED_DIR, MODES, PALETTE, TILE, load_profile, svg, text, write_if_changed

API = "https://api.github.com"
OUTPUTS = ("milestones", "languages")
MARKS = (10, 25, 50, 100, 250, 500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000, 100_000)
ROW = 36

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) { totalCount }
    contributionsCollection { totalCommitContributions restrictedContributionsCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}
"""


def http_json(url: str, body: dict | None = None) -> dict:
    headers = {"User-Agent": "profile-stats-snapshot/2.0", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_graphql(login: str) -> dict:
    payload = http_json(f"{API}/graphql", {"query": QUERY, "variables": {"login": login}})
    if payload.get("errors") or not payload.get("data", {}).get("user"):
        raise RuntimeError(f"GraphQL error: {payload.get('errors')}")
    u = payload["data"]["user"]
    langs: dict[str, int] = {}
    for repo in u["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            langs[edge["node"]["name"]] = langs.get(edge["node"]["name"], 0) + edge["size"]
    cc = u["contributionsCollection"]
    return {
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": u["pullRequests"]["totalCount"],
        "issues": u["issues"]["totalCount"],
        "contributed": u["repositoriesContributedTo"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "followers": u["followers"]["totalCount"],
        "created": u["createdAt"],
        "languages": langs,
    }


def fetch_rest(login: str) -> dict:
    """Unauthenticated fallback for local runs (primary language weighted by repo size)."""
    user = http_json(f"{API}/users/{login}")
    repos = http_json(f"{API}/users/{login}/repos?per_page=100&type=owner")
    own = [r for r in repos if not r.get("fork")]
    langs: dict[str, int] = {}
    for r in own:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + max(1, r.get("size", 0)) * 1024
    since = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    q = lambda s: http_json(f"{API}/search/issues?q={urllib.parse.quote(s)}&per_page=1")["total_count"]  # noqa: E731
    commits = http_json(f"{API}/search/commits?q={urllib.parse.quote(f'author:{login} committer-date:>{since}')}&per_page=1")["total_count"]
    return {
        "stars": sum(r.get("stargazers_count", 0) for r in own),
        "commits": commits,
        "prs": q(f"author:{login} type:pr"),
        "issues": q(f"author:{login} type:issue"),
        "contributed": None,
        "repos": len(own),
        "followers": user["followers"],
        "created": user["created_at"],
        "languages": langs,
    }


def validate(data: dict) -> str | None:
    for key in ("stars", "commits", "prs", "issues", "repos", "followers"):
        value = data.get(key)
        if not isinstance(value, int) or value < 0 or value > 10_000_000:
            return f"implausible value for {key}: {value!r}"
    if data["repos"] == 0 or not data["languages"]:
        return "no repositories or languages returned"
    return None


def bar(y: float, share: float, c: dict[str, str]) -> str:
    width = TILE - 16
    return (
        f'<rect x="0" y="{y:g}" width="{width}" height="3" fill="{c["rule"]}"/>'
        f'<rect x="0" y="{y:g}" width="{max(3, width * min(1, share)):.1f}" height="3" fill="{c["accent"]}"/>'
    )


def render_rows(heading: str, rows: list[tuple[str, str, str, float]], c: dict[str, str]) -> str:
    """Rows of (strong text, label, right-hand note, share of the bar to fill)."""
    out = text(0, 18, heading, 16, c["ink"], 600)
    for i, (strong, label, note, share) in enumerate(rows):
        y = 52 + i * ROW
        out += (
            f'<text x="0" y="{y}" font-size="15" fill="{c["muted"]}">'
            f'<tspan fill="{c["ink"]}" font-weight="600">{strong}</tspan>{" " + label if label else ""}</text>'
            + text(TILE - 16, y, note, 14, c["muted"], 400, ' text-anchor="end"')
            + bar(y + 9, share, c)
        )
    return svg(TILE, 52 + len(rows) * ROW, f"{heading}: " + "; ".join(f"{s} {l} {n}".replace("  ", " ") for s, l, n, _ in rows), out)


def render_milestones(data: dict, mode: str) -> str:
    rows = []
    for key, label in (
        ("commits", "commits this past year"),
        ("prs", "pull requests"),
        ("followers", "followers"),
        ("stars", "stars"),
        ("repos", "public repositories"),
    ):
        value = data[key]
        goal = next((m for m in MARKS if m > value), value)
        rows.append((f"{value:,}", label, f"next {goal:,}", value / goal if goal else 0))
    return render_rows("Milestones", rows, PALETTE[mode])


def render_languages(data: dict, mode: str) -> str:
    ranked = sorted(data["languages"].items(), key=lambda kv: kv[1], reverse=True)
    total = sum(size for _, size in ranked)
    rows = [(name, "", f"{100 * size / total:.0f}%", size / total) for name, size in ranked[:5]]
    return render_rows("Languages in public repositories", rows, PALETTE[mode])


def main() -> int:
    login = load_profile()["handle"]
    data: dict | None = None
    errors: list[str] = []
    for fetcher in (fetch_graphql, fetch_rest) if os.environ.get("GITHUB_TOKEN") else (fetch_rest,):
        try:
            candidate = fetcher(login)
            problem = validate(candidate)
        except (OSError, RuntimeError, KeyError, ValueError) as exc:
            problem = str(exc)
        if problem is None:
            data = candidate
            break
        errors.append(f"{fetcher.__name__}: {problem}")
    if data is None:
        have = all((GENERATED_DIR / f"{o}-{m}.svg").exists() for o in OUTPUTS for m in MODES)
        print(f"stats refresh rejected ({'; '.join(errors)}); {'keeping previous snapshot' if have else 'no snapshot yet'}")
        return 0 if have else 1
    for mode in MODES:
        write_if_changed(GENERATED_DIR / f"milestones-{mode}.svg", render_milestones(data, mode))
        write_if_changed(GENERATED_DIR / f"languages-{mode}.svg", render_languages(data, mode))
    print("milestones and languages rendered")
    return 0


if __name__ == "__main__":
    sys.exit(main())
