import json, os, re, sys, urllib.request
from datetime import date

SVG = os.environ.get("SVG_PATH", "contributions.svg")
COLORS = {
    "NONE": "#161f2e",
    "FIRST_QUARTILE": "#0e4f3a",
    "SECOND_QUARTILE": "#127a55",
    "THIRD_QUARTILE": "#22b07a",
    "FOURTH_QUARTILE": "#4cf0ad",
}
CELL = re.compile(r'<rect x="[\d.]+" y="[\d.]+" width="12" height="12" rx="2" fill="#[0-9a-fA-F]{6}" />')
LABEL = re.compile(r"snapshot: [^<]*")
QUERY = """query($login: String!) {
  user(login: $login) { contributionsCollection { contributionCalendar {
    weeks { contributionDays { date weekday contributionLevel } }
  } } }
}"""

def fetch_weeks():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": os.environ["GH_LOGIN"]}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]

def render(svg, weeks):
    weeks = weeks[-53:]  
    cells = "".join(
        f'<rect x="{20 + 15.8 * col:.1f}" y="{20 + 15.8 * d["weekday"]:.1f}" width="12" height="12" '
        f'rx="2" fill="{COLORS[d["contributionLevel"]]}" />'
        for col, week in enumerate(weeks)
        for d in week["contributionDays"]
    )
    first = CELL.search(svg)
    if not first:
        sys.exit("No grid squares found in the SVG")
    svg = svg[:first.start()] + cells + CELL.sub("", svg[first.start():])

    start = date.fromisoformat(weeks[0]["contributionDays"][0]["date"])
    end = date.fromisoformat(weeks[-1]["contributionDays"][-1]["date"])
    return LABEL.sub(f"snapshot: {start:%b %Y} to {end:%b} {end.day}, {end.year}", svg)

if __name__ == "__main__":
    with open(SVG, encoding="utf-8") as f:
        old = f.read()
    new = render(old, fetch_weeks())
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(new)
