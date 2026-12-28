"""Draws the lavender statistic cards from live GitHub data (standard library only).

Run by .github/workflows/update-stats.yml. If GitHub cannot be reached, the
script stops with an error and the cards from the last good run stay in place.
"""
import datetime as dt
import json
import os
import pathlib
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("PROFILE_USER", "varsh23-p")
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "stats"
FONT = "'Times New Roman', Times, serif"
TEXT, DEEP, LAV, LIGHT, BG = "#30204F", "#6841A5", "#B99AE8", "#E9DDFC", "#FBF8FF"
SHADES = ["#EEE7FA", "#D9C8F5", "#B99AE8", "#9269CF", "#6841A5"]
BARS = ["#6841A5", "#B99AE8", "#F0A9C9", "#8FCDB0", "#A9CBF2"]

# Restrained motion. Nothing starts hidden, so every value is always readable.
MOTION = """<style>
.shine{stroke-dasharray:.08 1.08;animation:shine 6s linear infinite}
.grow{animation:grow 1.4s ease-out both;transform-box:fill-box;transform-origin:left}
.now{animation:now 2.8s ease-in-out infinite}
.glow{animation:glow 8s ease-in-out infinite}
@keyframes shine{from{stroke-dashoffset:.08}to{stroke-dashoffset:-1}}
@keyframes grow{from{transform:scaleX(0)}}
@keyframes now{50%{opacity:.35}}
@keyframes glow{6%{opacity:.45}12%{opacity:1}}
</style>"""


QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def fetch():
    token = os.environ["GITHUB_TOKEN"]
    cursor, user, repos = None, None, []
    while True:
        body = json.dumps({"query": QUERY, "variables": {"login": USER, "cursor": cursor}}).encode()
        request = urllib.request.Request(
            "https://api.github.com/graphql", data=body,
            headers={"Authorization": f"bearer {token}", "User-Agent": USER},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
        if payload.get("errors") or not payload.get("data", {}).get("user"):
            raise SystemExit(f"GitHub API error: {payload.get('errors')}")
        user = payload["data"]["user"]
        repos += user["repositories"]["nodes"]
        page = user["repositories"]["pageInfo"]
        if not page["hasNextPage"]:
            return user, repos
        cursor = page["endCursor"]


def text(x, y, value, size=15, fill=TEXT, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{escape(str(value))}</text>')


def rect(x, y, w, h, fill, r=8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def save(name, w, h, title, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'role="img" aria-label="{escape(title)}" font-family="{escape(FONT)}"><title>{escape(title)}</title>'
           f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="24" fill="{BG}" stroke="#DCCDF6" stroke-width="1.5"/>'
           f'{MOTION}{body}</svg>\n')
    (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")


def streaks(days):
    longest = run = 0
    for _, count in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    # A day with nothing yet does not break the current streak until it is over.
    recent = days[:-1] if days and days[-1][1] == 0 else days
    current = 0
    for _, count in reversed(recent):
        if not count:
            break
        current += 1
    return current, longest


def card(name, w, h, title, body, subtitle=""):
    """Common layout: title at the left, optional note at the right, divider below."""
    top = text(28, 38, title, 19, TEXT, 700)
    if subtitle:
        top += text(w - 28, 38, subtitle, 13, DEEP, 400, "end")
    top += f'<path d="M28 52H{w - 28}" stroke="{LIGHT}"/>'
    save(name, w, h, title, MOTION + top + body)


def render(user, repos):
    OUT.mkdir(parents=True, exist_ok=True)
    collection = user["contributionsCollection"]
    calendar = collection["contributionCalendar"]
    weeks = [w["contributionDays"] for w in calendar["weeks"]]
    days = [(d["date"], d["contributionCount"]) for w in weeks for d in w]
    updated = dt.date.today().strftime("%d %b %Y")

    rows = [
        ("Public repositories", user["repositories"]["totalCount"]),
        ("Stars earned", sum(r["stargazerCount"] for r in repos)),
        ("Commits (last 12 months)", collection["totalCommitContributions"]),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Issues", user["issues"]["totalCount"]),
        ("Followers", user["followers"]["totalCount"]),
    ]
    body = ""
    for i, (label, value) in enumerate(rows):
        y = 80 + i * 25
        body += text(28, y, label) + text(392, y, value, 15, DEEP, 700, "end")
    card("overview", 420, 230, "GitHub Statistics", body)

    sizes = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
    total = sum(sizes.values())
    body = ""
    for i, (name, size) in enumerate(sorted(sizes.items(), key=lambda p: -p[1])[:5]):
        y, share = 76 + i * 30, size / total
        body += text(28, y, name, 14) + text(392, y, f"{share:.1%}", 13, DEEP, 700, "end")
        body += rect(28, y + 6, 364, 6, LIGHT, 3)
        body += rect(28, y + 6, max(6, round(364 * share)), 6, BARS[i], 3).replace("<rect", '<rect class="grow"')
    if not total:
        body += text(28, 80, "No public code yet")
    card("languages", 420, 230, "Top Languages", body)

    current, longest = streaks(days)
    body = f'<path d="M293 30V120M587 30V120" stroke="{LIGHT}"/>'
    for x, value, label in [(147, calendar["totalContributions"], "Contributions"),
                            (440, current, "Current streak (days)"),
                            (733, longest, "Longest streak (days)")]:
        body += text(x, 68, value, 36, DEEP, 700, "middle") + text(x, 96, label, 14, TEXT, 400, "middle")
    body += text(440, 136, f"Last 12 months · updated {updated}", 12, DEEP, 400, "middle")
    save("streak", 880, 150, "Contribution streak", body)

    last = days[-31:]
    top = max([c for _, c in last] + [1])
    points = [(56 + i * 796 / max(1, len(last) - 1), 210 - c / top * 130) for i, (_, c) in enumerate(last)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    body = ""
    for value, y in [(top, 80), (0, 210)]:
        body += f'<path d="M56 {y}H852" stroke="{LIGHT}" stroke-dasharray="3 4"/>' + text(44, y + 4, value, 12, DEEP, 400, "end")
    body += f'<polygon points="56,210 {line} {points[-1][0]:.1f},210" fill="{LIGHT}" opacity=".6"/>'
    body += f'<polyline points="{line}" fill="none" stroke="{DEEP}" stroke-width="2" stroke-linejoin="round"/>'
    body += f'<polyline class="shine" pathLength="1" points="{line}" fill="none" stroke="#F0A9C9" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
    x, y = points[-1]
    body += f'<circle class="now" cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{DEEP}"/>'
    first, final = (dt.date.fromisoformat(d).strftime("%d %b") for d in (last[0][0], last[-1][0]))
    body += text(56, 234, first, 12) + text(852, 234, final, 12, TEXT, 400, "end")
    card("activity", 880, 250, "Contribution Activity", body, "Last 31 days")

    top = max([c for _, c in days] + [1])
    body, month, labelled = "", None, -4
    for col, week in enumerate(weeks[-53:]):
        x = 28 + col * 15.6
        date = dt.date.fromisoformat(week[0]["date"])
        if date.month != month:
            if col - labelled >= 3 and col <= 50:
                body += text(x, 74, date.strftime("%b"), 12, DEEP)
                labelled = col
            month = date.month
        for day in week:
            row = dt.date.fromisoformat(day["date"]).isoweekday() % 7
            count = day["contributionCount"]
            level = 0 if not count else min(4, 1 + int(count / top * 3.999))
            square = rect(x, 82 + row * 15.6, 12.5, 12.5, SHADES[level], 3)
            if count:  # a soft left-to-right shimmer on active days only
                square = square.replace("<rect", f'<rect class="glow" style="animation-delay:{col * 0.07:.2f}s"')
            body += square
    body += text(712, 210, "Less", 12, DEEP, 400, "end")
    body += "".join(rect(720 + i * 17, 200, 12, 12, c, 3) for i, c in enumerate(SHADES))
    body += text(810, 210, "More", 12, DEEP)
    body += text(28, 210, f"{calendar['totalContributions']} contributions in the last 12 months", 12, DEEP)
    card("calendar", 880, 228, "Contribution Calendar", body, f"Updated {updated}")


if __name__ == "__main__":
    render(*fetch())
