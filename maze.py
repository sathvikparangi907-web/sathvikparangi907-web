"""The contribution calendar as a maze: a runner eats every active day while three bots chase it."""
import random
from collections import deque

CELL, LEFT, TOP, TICK = 16, 8, 26, 0.13  # pixels, pixels, pixels, seconds per step
COLOURS = {
    "dark": dict(bg="#0d1117", cell="#161b22", wall="#8b98a9", dim="#9198a1", run="#f2cc3d", eye="#0d1117",
                 levels=["#1f3a8a", "#2f55d4", "#5b7cfa", "#a3b8ff"], bots=["#ff5c7a", "#2dd4bf", "#c084fc"]),
    "light": dict(bg="#ffffff", cell="#eff2f5", wall="#59636e", dim="#59636e", run="#e0a800", eye="#ffffff",
                  levels=["#b6c6ff", "#7f9bff", "#4a68e8", "#2540a8"], bots=["#e11d48", "#0d9488", "#9333ea"]),
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def around(c):
    return [(c[0] + 1, c[1]), (c[0], c[1] + 1), (c[0] - 1, c[1]), (c[0], c[1] - 1)]


def build_walls(cells, rng, keep=0.42):
    """Walls between cells. A random spanning tree stays open, so every cell can be reached."""
    start = min(cells)
    seen, stack, tree = {start}, [start], set()
    while stack:
        new = [n for n in around(stack[-1]) if n in cells and n not in seen]
        if not new:
            stack.pop()
            continue
        n = rng.choice(new)
        tree.add(frozenset((stack[-1], n)))
        seen.add(n)
        stack.append(n)
    edges = sorted({tuple(sorted((c, n))) for c in cells for n in around(c) if n in cells})
    return {frozenset(e) for e in edges if frozenset(e) not in tree and rng.random() < keep}


def route(cells, walls, start, goals):
    """Shortest path from start to the nearest goal, without start itself."""
    came, queue = {start: None}, deque([start])
    while queue:
        c = queue.popleft()
        if c in goals:
            path = []
            while came[c] is not None:
                path.append(c)
                c = came[c]
            return path[::-1]
        for n in around(c):
            if n in cells and n not in came and frozenset((c, n)) not in walls:
                came[n] = c
                queue.append(n)
    raise ValueError("goal cannot be reached")


def play(cells, walls, food, rng):
    """Positions per step for the runner and each bot, and the step at which each cell is eaten."""
    here = min(cells)
    run, left, eaten = [here], set(food), {}
    while left:
        for here in route(cells, walls, here, left):
            run.append(here)
            if here in left:
                left.remove(here)
                eaten[here] = len(run) - 1
        if here in left:  # the start cell itself is food
            left.remove(here)
            eaten[here] = 0
    run += [run[-1]] * 8
    bots = []
    for i in range(3):
        b = min(cells, key=lambda c: (abs(c[0] - 7 - 3 * i) + abs(c[1] - 6 + 3 * i), c))
        path = [b]
        for k in range(1, len(run)):
            soon = run[k:k + 6]  # bots know where the runner turns back, and step aside in time
            free = [n for n in [b] + around(b) if n in cells and frozenset((b, n)) not in walls]
            way = route(cells, walls, b, {run[k]})
            if len(way) > 3 + 2 * i and way[0] not in soon and rng.random() < 0.93:
                b = way[0]
            elif b in soon or len(way) < 3:
                b = max(free, key=lambda n: (n not in soon, len(route(cells, walls, n, {run[k]}))))
            path.append(b)
        bots.append(path)
    return run, bots, eaten


def xy(c):
    return LEFT + c[0] * CELL + CELL / 2, TOP + c[1] * CELL + CELL / 2


def frames(name, path):
    """CSS keyframes, only where the direction or speed changes."""
    out, last = [], len(path) - 1
    for i, c in enumerate(path):
        if 0 < i < last and (c[0] - path[i - 1][0], c[1] - path[i - 1][1]) == (path[i + 1][0] - c[0], path[i + 1][1] - c[1]):
            continue
        out.append("%.3f%%{transform:translate(%gpx,%gpx)}" % (100 * i / last, *xy(c)))
    return f"@keyframes {name}{{{''.join(out)}}}"


def turns(path):
    out, angle, last = [], 0, len(path) - 1
    for i in range(last):
        step = (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])
        new = {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): 270}.get(step, angle)
        if i == 0 or new != angle:
            out.append(f"{100 * i / last:.3f}%{{transform:rotate({new}deg)}}")
        angle = new
    return f"@keyframes turn{{{''.join(out)}100%{{transform:rotate({angle}deg)}}}}"


def draw(theme, weeks):
    """weeks: list of weeks, each a list of (iso date, weekday 0-6, level 0-4)."""
    t, rng = COLOURS[theme], random.Random(4)
    level = {(x, day): lv for x, w in enumerate(weeks) for _, day, lv in w}
    cells, food = set(level), {c for c, lv in level.items() if lv}
    walls = build_walls(cells, rng)
    run, bots, eaten = play(cells, walls, food, rng)
    last, secs = len(run) - 1, (len(run) - 1) * TICK
    css = [frames("run", run), turns(run)] + [frames(f"bot{i}", b) for i, b in enumerate(bots)]
    body, month = [], None
    for x, w in enumerate(weeks):
        m = int(w[0][0][5:7])
        if m != month and x < len(weeks) - 2 and (x > 1 or len(weeks) < 4 or int(weeks[2][0][0][5:7]) == m):
            body.append(f'<text x="{LEFT + x * CELL + 1}" y="17">{MONTHS[m - 1]}</text>')
        month = m
    for c in sorted(cells):
        px, py = LEFT + c[0] * CELL + 1.5, TOP + c[1] * CELL + 1.5
        body.append(f'<rect x="{px}" y="{py}" width="13" height="13" rx="3" fill="{t["cell"]}"/>')
        if c in food:
            p, n = 100 * eaten[c] / last, f"e{c[0]}_{c[1]}"
            css.append(f"@keyframes {n}{{0%,{p:.3f}%{{opacity:1}}{min(p + .4, 99.9):.3f}%,100%{{opacity:0}}}}")
            body.append(f'<rect class="a" style="animation-name:{n}" x="{px}" y="{py}" width="13" height="13" rx="3" fill="{t["levels"][level[c] - 1]}"/>')
    d = ""
    for a, b in sorted(tuple(sorted(w)) for w in walls):
        px, py = LEFT + b[0] * CELL, TOP + b[1] * CELL
        d += f"M{px} {py}" + (f"v{CELL}" if a[0] != b[0] else f"h{CELL}")
    body.append(f'<path d="{d}" stroke="{t["wall"]}" stroke-width="1.6" stroke-linecap="round"/>')
    for i, colour in enumerate(t["bots"]):  # small robots: antenna, head, two eyes
        px, py = xy(bots[i][0])
        body.append(f'<g class="a" style="animation-name:bot{i};transform:translate({px}px,{py}px)"><path d="M0-8v3" stroke="{colour}" stroke-width="1.6"/><circle cy="-8" r="1.5" fill="{colour}"/>'
                    f'<rect x="-6.5" y="-5.5" width="13" height="11" rx="3" fill="{colour}"/><path d="M-3-1.5v3M3-1.5v3" stroke="{t["eye"]}" stroke-width="2.2"/></g>')
    px, py = xy(run[0])
    body.append(f'<g class="a" style="animation-name:run;transform:translate({px}px,{py}px)"><g class="a" style="animation-name:turn;animation-timing-function:step-end">'
                f'<path d="M0 0L30-13V13Z" fill="{t["run"]}" opacity=".16"/><circle class="c" r="3.5" fill="none" stroke="{t["run"]}" stroke-width="7"/></g></g>')
    width, height = 2 * LEFT + len(weeks) * CELL, TOP + 7 * CELL + 10
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Contribution calendar as a maze, with a runner eating every active day">
<style>text{{font:11px "Segoe UI",Helvetica,Arial,sans-serif;fill:{t["dim"]}}}.a{{animation:{secs:.1f}s linear infinite}}.c{{stroke-dasharray:18.3 22;stroke-dashoffset:-1.85;animation:c .26s linear infinite alternate}}
@keyframes c{{to{{stroke-dasharray:22 22;stroke-dashoffset:0}}}}@media(prefers-reduced-motion:reduce){{.a,.c{{animation:none!important}}}}
{"".join(css)}</style>
<rect width="{width}" height="{height}" rx="8" fill="{t["bg"]}"/>{"".join(body)}</svg>
'''


if __name__ == "__main__":
    for seed in range(20):
        rng = random.Random(seed)
        cells = {(x, y) for x in range(52) for y in range(7)} | {(52, 0), (52, 1)}
        walls, food = build_walls(cells, rng), set(rng.sample(sorted(cells), 25))
        run, bots, eaten = play(cells, walls, food, rng)
        assert set(eaten) == food and all(run[i] == c for c, i in eaten.items())
        for path in [run] + bots:
            for a, b in zip(path, path[1:]):
                assert a == b or (b in around(a) and frozenset((a, b)) not in walls)
        for b in bots:
            assert not any(b[i] == run[i] or (b[i] == run[i - 1] and b[i - 1] == run[i]) for i in range(1, len(run))), "caught"
    print("ok")
