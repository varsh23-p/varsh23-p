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

# Looping effects, so they are visible whenever the card scrolls into view.
# Nothing starts hidden: a viewer without animation still sees every value.
MOTION = """<style>
.draw{stroke-dasharray:1;animation:draw 7s ease-in-out infinite}
.grow{animation:breathe 4s ease-in-out infinite}
.row{animation:nudge 6s ease-in-out infinite}
.num{animation:float 4s ease-in-out infinite}
.dot{animation:pulse 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
.cell{animation:wave 5s ease-in-out infinite}
@keyframes draw{0%{stroke-dashoffset:1}35%,100%{stroke-dashoffset:0}}
@keyframes breathe{50%{opacity:.55}}
@keyframes nudge{8%{transform:translateX(5px)}16%{transform:none}}
@keyframes float{50%{transform:translateY(-6px)}}
@keyframes pulse{50%{transform:scale(1.7)}}
@keyframes wave{8%{opacity:.35}16%{opacity:1}}

</style>"""


def animated(element, name, delay):
    """Give one SVG element an animation class and a staggered start."""
    tag, rest = element.split(" ", 1)
    return f'{tag} class="{name}" style="animation-delay:{delay:.2f}s" {rest}'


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


def render(user, repos):
    OUT.mkdir(parents=True, exist_ok=True)
    collection = user["contributionsCollection"]
    calendar = collection["contributionCalendar"]
    weeks = [w["contributionDays"] for w in calendar["weeks"]]
    days = [(d["date"], d["contributionCount"]) for w in weeks for d in w]
    updated = dt.date.today().strftime("%d %b %Y")

    body = text(24, 40, "GitHub Statistics", 20, DEEP, 800)
    rows = [
        ("Public repositories", user["repositories"]["totalCount"]),
        ("Stars earned", sum(r["stargazerCount"] for r in repos)),
        ("Commits (last 12 months)", collection["totalCommitContributions"]),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Issues", user["issues"]["totalCount"]),
        ("Followers", user["followers"]["totalCount"]),
    ]
    for i, (label, value) in enumerate(rows):
        y = 74 + i * 26
        body += animated(text(24, y, label), "row", i * 0.25) + animated(text(396, y, value, 15, DEEP, 700, "end"), "row", i * 0.25)
    save("overview", 420, 230, "GitHub statistics", body)

    sizes = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
    total = sum(sizes.values())
    body = text(24, 40, "Top Languages", 20, DEEP, 800)
    for i, (name, size) in enumerate(sorted(sizes.items(), key=lambda p: -p[1])[:5]):
        y, share = 68 + i * 32, size / total
        body += text(24, y, name, 14) + text(396, y, f"{share:.1%}", 13, DEEP, 700, "end")
        body += rect(24, y + 6, 372, 8, LIGHT, 4) + animated(rect(24, y + 6, max(8, round(372 * share)), 8, BARS[i], 4), "grow", i * 0.4)
    if not total:
        body += text(24, 80, "No public code yet")
    save("languages", 420, 230, "Top languages by code size", body)

    current, longest = streaks(days)
    body = ""
    for x, value, label in [(150, calendar["totalContributions"], "Contributions"),
                            (440, current, "Current streak (days)"),
                            (730, longest, "Longest streak (days)")]:
        body += animated(text(x, 76, value, 40, DEEP, 800, "middle"), "num", x / 440) + text(x, 106, label, 15, TEXT, 600, "middle")
    body += text(440, 140, f"Last 12 months · updated {updated}", 12, DEEP, 400, "middle")
    save("streak", 880, 160, "Contribution streak", body)

    last = days[-31:]
    top = max([c for _, c in last] + [1])
    points = [(50 + i * 780 / max(1, len(last) - 1), 200 - c / top * 130) for i, (_, c) in enumerate(last)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    body = text(30, 40, "Activity, last 31 days", 20, DEEP, 800)
    for value, y in [(top, 70), (0, 200)]:
        body += f'<path d="M50 {y}H830" stroke="{LIGHT}"/>' + text(38, y + 4, value, 12, DEEP, 400, "end")
    body += f'<polygon points="50,200 {line} {points[-1][0]:.1f},200" fill="{LIGHT}" opacity=".8"/>'
    body += f'<polyline class="draw" pathLength="1" points="{line}" fill="none" stroke="{DEEP}" stroke-width="2.5" stroke-linejoin="round"/>'
    body += "".join(animated(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#F0A9C9"/>', "dot", i * 0.08) for i, (x, y) in enumerate(points))
    body += text(50, 230, last[0][0], 12) + text(830, 230, last[-1][0], 12, TEXT, 400, "end")
    route = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    body += ("<style>" + FLAP + ".ride{opacity:0;offset-rotate:0deg;animation:ride 9s linear infinite}"
             "@keyframes ride{0%{opacity:1;offset-distance:0%}95%{opacity:1;offset-distance:100%}100%{opacity:0;offset-distance:100%}}"
             "</style>")
    body += f'<g class="ride" style="offset-path:path(\'{route}\')">{butterfly(32)}</g>'
    save("activity", 880, 260, "Contribution activity for the last 31 days", body)

    butterfly_calendar(weeks[-53:], max([c for _, c in days] + [1]), calendar["totalContributions"],
                   sum(1 for _, c in days if c))


def butterfly(size):
    """A pastel butterfly centred on 0,0, about `size` pixels wide, with flapping wings."""
    wing = ('<path d="M0 -1C3 -11 11 -12 11 -6C11 -2 7 0 0 0Z" fill="#9269CF"/>'
            '<path d="M0 0C7 0 10 3 8 7C6 10 2 8 0 1Z" fill="#F08BBA"/>'
            '<circle cx="7" cy="-6" r="1.6" fill="#FBF8FF"/>')
    return (f'<g transform="scale({size / 22:.3f})"><g class="flap">{wing}</g>'
            f'<g transform="scale(-1 1)"><g class="flap">{wing}</g></g>'
            '<path d="M0 -4V6M0 -4L-3 -9M0 -4L3 -9" stroke="#30204F" stroke-width="1.6" '
            'stroke-linecap="round" fill="none"/></g>')


def flower():
    petals = "".join(f'<circle cx="{x}" cy="{y}" r="3.6" fill="#EE86B6"/>'
                     for x, y in [(0, -4.2), (4, -1.3), (2.5, 3.4), (-2.5, 3.4), (-4, -1.3)])
    return petals + '<circle r="2.4" fill="#FFD977"/>'


FLAP = ".flap{animation:flap .32s ease-in-out infinite alternate}@keyframes flap{to{transform:scaleX(.65)}}"


def butterfly_calendar(weeks, top, total, active):
    """The calendar, with a butterfly that turns coding days into flowers."""
    loop, travel = 14.0, 11.0          # seconds per cycle, and seconds spent crossing
    start, end = 14, 866               # butterfly's first and last x position
    css = (
        "<style>"
        f".fly{{opacity:0;animation:fly {loop}s linear infinite}}"
        ".bob{animation:bob 1.1s ease-in-out infinite alternate}"
        + FLAP +
        f".love{{opacity:0;animation:love {loop}s ease-out infinite;transform-box:fill-box;transform-origin:center}}"
        f"@keyframes fly{{0%{{opacity:1;transform:translateX({start}px)}}"
        f"{travel / loop:.1%}{{opacity:1;transform:translateX({end}px)}}"
        f"{travel / loop + 0.02:.1%},100%{{opacity:0;transform:translateX({end}px)}}}}"
        "@keyframes bob{from{transform:translateY(80px)}to{transform:translateY(152px)}}"
                "@keyframes love{0%{opacity:0;transform:scale(.3)}3%{opacity:1;transform:scale(1.7)}"
        "7%,55%{opacity:1;transform:scale(1)}65%,100%{opacity:0;transform:scale(1)}}"
        ""
        "</style>"
    )
    body = css + text(30, 38, "Contribution Calendar", 20, DEEP, 800)
    body += text(850, 38, "my butterfly turns coding days into flowers", 14, DEEP, 400, "end")
    blooms = ""
    for col, week in enumerate(weeks):
        for day in week:
            row = dt.date.fromisoformat(day["date"]).isoweekday() % 7
            count = day["contributionCount"]
            level = 0 if not count else min(4, 1 + int(count / top * 3.999))
            x, y = 30 + col * 15.5, 62 + row * 15.5
            body += rect(x, y, 12.5, 12.5, SHADES[level], 3)
            if count:
                arrive = travel * (x + 6 - start) / (end - start)
                blooms += (f'<g transform="translate({x + 6.25} {y + 6.25})">'
                           f'<g class="love" style="animation-delay:{arrive:.2f}s">'
                           f'{rect(-7, -7, 14, 14, BG, 3)}{flower()}</g></g>')
    body += blooms
    body += (f'<g class="fly"><g class="bob"><g transform="rotate(12)">'
             f'{butterfly(48)}</g></g></g>')
    body += text(30, 194, f"{total} contributions · {active} active days · last 12 months", 13, DEEP)
    body += text(850, 194, "darker = more", 13, DEEP, 400, "end")
    save("calendar", 880, 210, "GitHub contribution calendar with a flying butterfly", body)


if __name__ == "__main__":
    render(*fetch())
