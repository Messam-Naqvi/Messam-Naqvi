#!/usr/bin/env python3
"""Build assets/stats.svg from the GitHub API.

Counts public, non-fork repositories and groups them by primary language.
Byte-level language stats are deliberately not used: committed virtualenvs and
build caches would dominate them and misrepresent the code I wrote.

Run locally with `GITHUB_TOKEN=... python scripts/generate_stats.py`, or let the
workflow in .github/workflows/stats.yml do it weekly. Without a token the
contribution count is skipped.
"""
import datetime as dt
import json
import os
import urllib.request

USER = "Messam-Naqvi"
TOKEN = os.environ.get("GITHUB_TOKEN")

BG1, BG2 = "#0B1220", "#142039"
TEAL, VIOLET, AMBER = "#5EEAD4", "#A78BFA", "#FBBF24"
TEXT, MUTED, LINE = "#E6EDF3", "#8B9BB4", "#26334F"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
PALETTE = [TEAL, VIOLET, AMBER, "#F472B6", "#60A5FA", "#34D399"]


def api(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-stats"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def repos():
    out, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}")
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def contributions():
    if not TOKEN:
        return None
    q = {"query": 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}',
         "variables": {"u": USER}}
    try:
        res = api("https://api.github.com/graphql", json.dumps(q).encode())
        return res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    except Exception:
        return None


def main():
    rs = [r for r in repos() if not r["fork"] and r["name"] != USER and not r["private"]]
    langs = {}
    for r in rs:
        langs[r["language"] or "No code detected"] = langs.get(r["language"] or "No code detected", 0) + 1
    ordered = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))
    total = len(rs)
    contrib = contributions()

    w = 1200
    rows = len(ordered)
    h = max(190, 92 + rows * 34)
    bars = []
    for i, (name, n) in enumerate(ordered):
        y = 78 + i * 34
        bw = int(440 * n / ordered[0][1])
        c = PALETTE[i % len(PALETTE)]
        bars.append(
            f'<text x="520" y="{y + 15}" font-size="17" fill="{TEXT}">{name}</text>'
            f'<rect x="680" y="{y}" width="440" height="20" rx="10" fill="{LINE}"/>'
            f'<rect x="680" y="{y}" width="{bw}" height="20" rx="10" fill="{c}"/>'
            f'<text x="1136" y="{y + 15}" font-size="16" fill="{MUTED}" text-anchor="end">{n}</text>'
        )
    contrib_block = ""
    if contrib is not None:
        contrib_block = (
            f'<text x="40" y="150" font-size="54" font-weight="700" fill="{VIOLET}">{contrib}</text>'
            f'<text x="40" y="178" font-size="17" fill="{MUTED}">public contributions, last 12 months</text>'
        )
    today = dt.date.today().isoformat()
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{total} public repositories grouped by primary language">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG1}"/><stop offset="1" stop-color="{BG2}"/></linearGradient></defs>
<style>text {{ font-family: {FONT}; }}</style>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="url(#bg)" stroke="{LINE}" stroke-width="2"/>
<text x="40" y="52" font-size="54" font-weight="700" fill="{TEAL}" dy="14">{total}</text>
<text x="40" y="94" font-size="17" fill="{MUTED}">public repositories</text>
{contrib_block}
<text x="520" y="46" font-size="15" fill="{MUTED}" letter-spacing="1">PRIMARY LANGUAGE PER REPOSITORY</text>
{''.join(bars)}
<text x="{w-40}" y="{h-14}" font-size="12" fill="{MUTED}" text-anchor="end">generated {today} from the GitHub API</text>
</svg>
"""
    os.makedirs("assets", exist_ok=True)
    with open("assets/stats.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print(total, ordered, contrib)


if __name__ == "__main__":
    main()
