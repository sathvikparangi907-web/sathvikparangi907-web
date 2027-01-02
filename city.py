"""The last 20 weeks of contributions as a 3D city: one tower per active day, taller for busier days."""
import random
from datetime import date

WEEKS, WIDTH, HEIGHT = 20, 900, 400
OX, OY, U, V = 150, 158, (35.5, 5.5), (-18, 14)  # back corner; one week to the right; one day to the front
THEMES = {
    "dark": dict(sky=("#070b1a", "#1b1f4b"), ground="#10152e", tile="#1a2145", dim="#9aa4d0", text="#f0f6fc", lit="#ffd866", off="#ffffff", offo=".07",
                 car="#ffd866", star=1, edge="#2a3163",
                 tower=[("#3d56c9", "#26388f", "#1a276b"), ("#4f6bff", "#3148c4", "#213392"), ("#8b6bff", "#5b3fd0", "#3f2a9b"), ("#ff7ab8", "#c93f8a", "#8d2a6b")]),
    "light": dict(sky=("#dfe9ff", "#fff3e6"), ground="#e6ebfa", tile="#d3dbf3", dim="#55608a", text="#1f2328", lit="#fff3b8", off="#1f2a5a", offo=".16",
                  car="#e07b00", star=0, edge="#c3cdec",
                  tower=[("#b4c3ff", "#8ea3f5", "#7389de"), ("#8fa6ff", "#647ff0", "#4a63d0"), ("#b39bff", "#8a6bf0", "#6b4fd0"), ("#ff9fcb", "#ea68a8", "#c24a88")]),
}


def at(u, v, up=0):
    return OX + u * U[0] + v * V[0], OY + u * U[1] + v * V[1] - up


def poly(points, fill, extra=""):
    return f'<path d="M{"L".join("%.1f %.1f" % p for p in points)}Z" fill="{fill}"{extra}/>'


def tower_height(count, most):
    return 12 + 118 * (count / most) ** 0.6


def windows(a, b, c, d, v, h, t, rng):
    """Window grid on the wall from (a, b) to (c, d) on the ground plan."""
    out, rows = "", int((h - 8) // 9)
    for r in range(rows):
        for k in range(2):
            lo, hi = .16 + .4 * k, .44 + .4 * k
            p = [at(a + (c - a) * s, b + (d - b) * s, 6 + r * 9 + e) for s, e in ((lo, 0), (hi, 0), (hi, 5), (lo, 5))]
            if rng.random() < .55:
                blink = f' class="w" style="animation-delay:-{rng.random() * 9:.1f}s"' if rng.random() < .3 else ""
                out += poly(p, t["lit"], blink)
            else:
                out += poly(p, t["off"], f' opacity="{t["offo"]}"')
    return out


def tower(u, v, count, level, most, t, rng):
    h, (top, front, side) = tower_height(count, most), t["tower"][level - 1]
    a, b, c, d = u + .13, v + .13, u + .87, v + .87
    body = (poly([at(a, d), at(c, d), at(c, d, h), at(a, d, h)], front) + poly([at(c, d), at(c, b), at(c, b, h), at(c, d, h)], side)
            + poly([at(a, b, h), at(c, b, h), at(c, d, h), at(a, d, h)], top) + windows(a, d, c, d, v, h, t, rng) + windows(c, d, c, b, v, h, t, rng))
    clip = [at(a, d), at(c, d), at(c, b), (at(c, b)[0], -60), (at(a, d)[0], -60)]
    n = f"k{u}_{v}"
    return (f'<clipPath id="{n}">{poly(clip, "#000")}</clipPath><g clip-path="url(#{n})">'
            f'<g class="g" style="--h:{h + 30:.0f}px;animation-delay:{.05 * (u + v):.2f}s">{body}</g></g>')


def draw(theme, weeks):
    """weeks: list of weeks, each a list of (iso date, weekday 0-6, level 0-4, count)."""
    t, rng, weeks = THEMES[theme], random.Random(5), weeks[-WEEKS:]
    days = {(u, d[1]): d for u, w in enumerate(weeks) for d in w}
    n = len(weeks)
    best = max(days.values(), key=lambda d: d[3])
    most = max(best[3], 1)
    out = []
    if t["star"]:
        out += [f'<circle cx="{rng.randint(10, 890)}" cy="{rng.randint(8, 72)}" r="{rng.choice((.7, .9, 1.3))}" fill="#fff" class="w" style="animation-delay:-{rng.random() * 9:.1f}s" opacity=".8"/>' for _ in range(60)]
    slab = [at(-.35, -.35), at(n + .35, -.35), at(n + .35, 7.35), at(-.35, 7.35)]
    out.append(poly([slab[3], slab[2], (slab[2][0], slab[2][1] + 9), (slab[3][0], slab[3][1] + 9)], t["edge"])
               + poly([slab[2], slab[1], (slab[1][0], slab[1][1] + 9), (slab[2][0], slab[2][1] + 9)], t["edge"], ' opacity=".7"') + poly(slab, t["ground"]))
    out += [poly([at(u + .07, v + .07), at(u + .93, v + .07), at(u + .93, v + .93), at(u + .07, v + .93)], t["tile"]) for u, v in sorted(days)]
    for v, secs, back in ((1, 9, 0), (2, 13, 1), (4, 11, 0), (5, 8, 1), (7, 10, 0)):
        (x1, y1), (x2, y2) = at(0, v), at(n, v)
        if back:
            x1, y1, x2, y2 = x2, y2, x1, y1
        out.append(f'<circle r="2" fill="{t["car"]}" class="car" style="--a:translate({x1:.0f}px,{y1:.0f}px);--b:translate({x2:.0f}px,{y2:.0f}px);animation-duration:{secs}s;animation-delay:-{rng.random() * secs:.1f}s"/>')
    for (u, v), d in sorted(days.items(), key=lambda kv: (sum(kv[0]), kv[0])):
        if d[2]:
            out.append(tower(u, v, d[3], d[2], most, t, rng))
            if d is best:
                flag = (u, v)
    month = None
    for u, w in enumerate(weeks):
        m = date.fromisoformat(w[0][0])
        if m.month != month and (u or m.day <= 14) and u < n - 1:
            x, y = at(u + .1, 7.35)
            out.append(f'<text x="{x:.0f}" y="{y + 27:.0f}" class="d">{m:%b}</text>')
        month = m.month
    if best[3]:
        x, y = at(flag[0] + .5, flag[1] + .5, tower_height(best[3], most))
        day = date.fromisoformat(best[0])
        out.append(f'<g class="f"><path d="M{x:.1f} {y:.1f}V{y - 24:.1f}" stroke="{t["text"]}" stroke-width="1.5"/><circle cx="{x:.1f}" cy="{y - 24:.1f}" r="3" fill="{t["lit"] if t["star"] else t["car"]}" class="w"/>'
                   f'<text x="{x + 10:.1f}" y="{y - 21:.1f}" class="b">{best[3]} contributions <tspan class="d">on {day.day} {day:%b}</tspan></text></g>')
    label = f"The last {n} weeks of contributions as a 3D city, busiest day {best[3]} contributions"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{label}">
<defs><linearGradient id="s" x2="0" y2="1"><stop stop-color="{t["sky"][0]}"/><stop offset="1" stop-color="{t["sky"][1]}"/></linearGradient><clipPath id="o"><rect width="{WIDTH}" height="{HEIGHT}" rx="12"/></clipPath></defs>
<style>text{{font-family:"Segoe UI",Helvetica,Arial,sans-serif}}.d{{font-size:13px;font-weight:400;fill:{t["dim"]}}}.b{{font-size:15px;font-weight:600;fill:{t["text"]}}}
.g{{animation:g 1.1s cubic-bezier(.2,.9,.3,1) backwards}}.f{{animation:f .6s 1.8s backwards}}.w{{animation:w 9s infinite}}.car{{animation:car linear infinite}}
@keyframes g{{from{{transform:translateY(var(--h))}}}}@keyframes f{{from{{opacity:0}}}}@keyframes w{{0%,70%,100%{{opacity:1}}78%,92%{{opacity:.15}}}}@keyframes car{{from{{transform:var(--a)}}to{{transform:var(--b)}}}}
@media(prefers-reduced-motion:reduce){{.g,.f,.w{{animation:none}}.car{{display:none}}}}</style>
<g clip-path="url(#o)"><rect width="{WIDTH}" height="{HEIGHT}" fill="url(#s)"/>{"".join(out)}</g></svg>
'''


if __name__ == "__main__":
    import xml.dom.minidom
    empty = [[(f"2026-01-{1 + 7 * w + d:02}", d, 0, 0) for d in range(7)] for w in range(3)]
    busy = empty[:2] + [[("2026-01-15", 0, 4, 9), ("2026-01-16", 1, 1, 1)]]
    for weeks, towers in ((empty, 0), (busy, 2)):
        for theme in THEMES:
            svg = draw(theme, weeks)
            xml.dom.minidom.parseString(svg)
            assert svg.count('class="g"') == towers
    assert tower_height(1, 50) < tower_height(20, 50) < tower_height(50, 50) == 130
    print("ok")
