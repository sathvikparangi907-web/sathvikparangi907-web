"""Draws the stats cards on the profile. GitHub Actions runs it every day; needs GITHUB_TOKEN."""
import json, os, urllib.request

USER = "sathvikparangi907-web"
SKIP = {"HTML", "CSS", "Shell", "PowerShell"}  # mostly generated pages and small scripts
THEMES = {  # black and white, like the brain; "greys" are the languages, most used first
    "dark": dict(bg="#000000", line="#32302d", text="#e1d6c8", dim="#989188", hot="#c5bcb0", track="#282624",
                 greys=["#c5bcb0", "#7d776f", "#4a4641", "#cec4b7", "#6d6861", "#32302d"]),
    "light": dict(bg="#ffffff", line="#dad0c2", text="#242220", dim="#6b665f", hot="#474440", track="#efe4d5",
                  greys=["#474440", "#918a81", "#ccc2b5", "#484541", "#a1998f", "#e1d6c8"]),
}
QUERY = """query($u:String!){user(login:$u){
 pullRequests(states:MERGED){totalCount}
 contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{languages(first:20){edges{size node{name}}}}}}}"""


def streaks(days):
    """(current, longest) from [(iso date, count)], oldest first. An empty today doesn't end a streak."""
    longest = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    if days and not days[-1][1]:
        run = 0
        for _, n in reversed(days[:-1]):
            if not n:
                break
            run += 1
    return run, longest


def card(t, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 220" role="img" aria-label="{title}">
<style>text{{font-family:"Segoe UI",Helvetica,Arial,sans-serif;fill:{t["text"]}}}.d{{fill:{t["dim"]};font-size:14px}}.n{{font-size:30px;font-weight:600}}.m{{text-anchor:middle}}</style>
<rect x=".5" y=".5" width="479" height="219" rx="8" fill="{t["bg"]}" stroke="{t["line"]}"/>
{body}
</svg>
'''


def activity(t, s):
    rows = "".join(f'<text x="28" y="{54 + i * 62}" class="n">{n:,}</text><text x="28" y="{75 + i * 62}" class="d">{label}</text>'
                   for i, (n, label) in enumerate([(s["contributions"], "contributions in the last year"), (s["commits"], "commits in the last year"), (s["prs"], "pull requests merged")]))
    around = 2 * 3.14159 * 54
    share = s["current"] / max(s["longest"], 1)
    ring = (f'<circle cx="350" cy="92" r="54" fill="none" stroke="{t["track"]}" stroke-width="8"/>'
            f'<circle cx="350" cy="92" r="54" fill="none" stroke="{t["hot"]}" stroke-width="8" stroke-linecap="round" '
            f'stroke-dasharray="{around * share:.1f} {around:.1f}" transform="rotate(-90 350 92)"/>'
            f'<text x="350" y="104" class="m" style="font-size:36px;font-weight:700;fill:{t["hot"]}">{s["current"]}</text>'
            f'<text x="350" y="174" class="m" style="font-size:15px;font-weight:600">day streak</text>'
            f'<text x="350" y="195" class="d m">longest: {s["longest"]} days</text>')
    alt = f'{s["contributions"]} contributions and {s["commits"]} commits in the last year, {s["prs"]} pull requests merged, {s["current"]} day streak'
    return card(t, alt, rows + f'<path d="M232 30V190" stroke="{t["line"]}"/>' + ring)


def languages(t, langs):
    total = sum(size for _, size in langs)
    x, bar, key = 28.0, "", ""
    for i, (name, size) in enumerate(langs):
        colour = t["greys"][i]
        w = 424 * size / total
        bar += f'<rect x="{x:.1f}" y="62" width="{w:.1f}" height="12" fill="{colour}"/>'
        x += w
        cols = 2 if len(langs) > 3 else 1
        kx, ky = 34 + 220 * (i % cols), 116 + 34 * (i // cols)
        key += f'<circle cx="{kx}" cy="{ky - 5}" r="6" fill="{colour}"/><text x="{kx + 16}" y="{ky}" style="font-size:15px">{name} <tspan class="d">{100 * size / total:.1f}%</tspan></text>'
    return card(t, "Code by language: " + ", ".join(n for n, _ in langs),
                '<text x="28" y="42" style="font-size:18px;font-weight:600">Code by language</text>'
                f'<clipPath id="r"><rect x="28" y="62" width="424" height="12" rx="6"/></clipPath><g clip-path="url(#r)">{bar}</g>{key}')


def fetch():
    """The user's data, and [(iso date, count)] oldest first."""
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    reply = json.load(urllib.request.urlopen(req, timeout=30))
    if reply.get("errors"):
        raise SystemExit(reply["errors"])
    u = reply["data"]["user"]
    c = u["contributionsCollection"]
    days = [(d["date"], d["contributionCount"]) for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return u, days


def main():
    u, days = fetch()
    c = u["contributionsCollection"]
    current, longest = streaks(days)
    s = dict(contributions=c["contributionCalendar"]["totalContributions"], commits=c["totalCommitContributions"],
             prs=u["pullRequests"]["totalCount"], current=current, longest=longest)
    sizes = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]
            if n["name"] not in SKIP:
                sizes[n["name"]] = sizes.get(n["name"], 0) + e["size"]
    langs = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]
    print(s, langs)
    for name, t in THEMES.items():
        for kind, svg in (("activity", activity(t, s)), ("languages", languages(t, langs))):
            with open(f"{kind}-{name}.svg", "w", encoding="utf-8", newline="\n") as f:
                f.write(svg)


if __name__ == "__main__":
    assert streaks([("", 1), ("", 1), ("", 0), ("", 2), ("", 0)]) == (1, 2)
    assert streaks([("", 0), ("", 1), ("", 1)]) == (2, 2) and streaks([]) == (0, 0)
    main()
