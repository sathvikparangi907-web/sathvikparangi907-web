"""The last 20 weeks of contributions as brain activity: every active day is an EEG spike that fires a rotating brain.

The brain is a solid 3D surface, ray marched pixel by pixel. Writes brain.webp (one frame per day, loops without a jump)
and brain-still.webp. Needs numpy and pillow."""
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from functools import partial

import numpy as np
from PIL import Image, ImageDraw, ImageFont

S = 2  # pixels per unit, so it stays sharp on high resolution screens
W, H, WEEKS, FRAME_MS = 900, 420, 20, 75
CX, CY, SCALE, TILT = 450, 166, 166, 0.28
LINE, LINE_AHEAD, TEXT, TEXT_DIM, BORDER = 172, 62, 214, 140, 48  # greys; the background is pure black
PARTS = [(np.array(c), np.array(r)) for c, r in [  # centre and size
    ((0, 0, .06), (.68, .95, .64)), ((.43, .2, -.27), (.25, .52, .22)), ((-.43, .2, -.27), (.25, .52, .22)),  # cerebrum, temporal lobes
    ((0, -.62, -.38), (.46, .32, .23)), ((0, -.3, -.6), (.11, .13, .3))]]  # cerebellum, stem


def fold(p, i):
    """0 at the bottom of a groove, 1 on top of a fold."""
    if i < 3:  # the zero lines of a warped gyroid make a brain-like labyrinth
        q = p * 17.5 + 1.5 * np.sin(p[:, [1, 2, 0]] * 5.3 + i) + .5 * np.sin(p[:, [2, 0, 1]] * 13)
        f = np.clip(np.abs((np.sin(q) * np.cos(q[:, [1, 2, 0]])).sum(1)) / 1.15, 0, 1)
        f = np.sqrt(f * (2 - f) + .07) / 1.035  # round tops, narrow grooves
        return f * (1 - np.exp(-(p[:, 0] / .04) ** 2)) if i == 0 else f  # the gap between the two halves
    return np.abs(np.sin(p[:, 2] * 42 + 3 * p[:, 0] ** 2)) ** .7 if i == 3 else np.ones(len(p))


def distance(p, want_fold=False, folds=True):
    """Roughly how far each point is from the surface."""
    best, groove = np.full(len(p), 9.), np.ones(len(p))
    for i, (centre, size) in enumerate(PARTS):
        e = (p - centre) / size
        k = np.sqrt((e * e).sum(1)) + 1e-9
        d = k * (k - 1) / np.sqrt(((e / size) ** 2).sum(1) + 1e-9)
        near = d < (.02 if folds else -9)  # folds only matter close to the surface, and only go inwards
        f = np.ones(len(p))
        if near.any():
            f[near] = fold(p[near], i)
        d = d + (.062 if i < 3 else .022) * (1 - f)
        if i == 0:
            d = np.maximum(d, -.3 - p[:, 2])  # flat underneath
        closer = d < best
        best, groove = np.where(closer, d, best), np.where(closer, f, groove)
    return (best, groove) if want_fold else best


def to_brain(a, b, w, angle):
    """From right, up, towards the viewer, to brain coordinates."""
    c, s, ct, st = np.cos(angle), np.sin(angle), np.cos(TILT), np.sin(TILT)
    y = b * st - w * ct
    return np.stack([a * c + y * s, y * c - a * s, b * ct + w * st], 1)


def march(a, b, angle):
    """Follow rays from the viewer until they touch the brain. Returns the depth, and which rays hit."""
    w, hit = np.full(len(a), 1.05), np.zeros(len(a), bool)
    for folds, step, close in ((False, .9, .002), (True, .5, .0006)):  # first the smooth outer shape, which is quick
        active, hit = np.flatnonzero(hit) if folds else np.arange(len(a)), np.zeros(len(a), bool)
        for _ in range(110):
            d = distance(to_brain(a[active], b[active], w[active], angle), folds=folds)
            w[active] -= np.maximum(d * step, .0003)
            hit[active[d < close]] = True
            active = active[(d >= close) & (w[active] > -1.1)]
            if not len(active):
                break
    for _ in range(7):  # settle exactly on the surface
        w[hit] -= distance(to_brain(a[hit], b[hit], w[hit], angle)) * .4
    return w, hit


def draw_brain(f, n, spots):
    """Grey values of the brain on day f."""
    angle = 2 * np.pi * f / n
    gy, gx = np.mgrid[0:330 * S, (CX - 175) * S:(CX + 175) * S]
    a, b = ((gx.ravel() + .5) / S - CX) / SCALE, (CY - (gy.ravel() + .5) / S) / SCALE
    w, hit = march(a, b, angle)
    a, b, w = a[hit], b[hit], w[hit]
    p = to_brain(a, b, w, angle)
    here, groove = distance(p, True)
    eps = .005
    normal = np.stack([distance(to_brain(a + eps, b, w, angle)) - here, distance(to_brain(a, b + eps, w, angle)) - here,
                       distance(to_brain(a, b, w + eps, angle)) - here], 1)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-9
    key = np.clip(normal @ (np.array([-.45, .62, .64])), 0, 1)
    fill = np.clip(normal @ (np.array([.75, -.1, .65])), 0, 1)
    rim = (1 - np.clip(normal[:, 2], 0, 1)) ** 3
    shade = (.1 + .8 * key ** 1.25 + .14 * fill + .5 * rim) * (.03 + .97 * np.clip(groove * 1.15 - .12, 0, 1) ** 1.3)
    fire = np.zeros(len(p))
    for day, (spot, power) in spots.items():
        age = (f - day) % n
        if age < 16:
            d = np.linalg.norm(p - spot, axis=1)
            fire = np.maximum(fire, power * np.maximum(np.exp(-(d / (.17 + .12 * power)) ** 2) * np.exp(-age / 3.5), .95 * np.exp(-((d - .075 * age) / .05) ** 2) * np.exp(-age / 5)))
    grey = 165 * shade * (1 + 2.1 * fire) + 80 * fire * groove ** 2
    out = np.zeros(gx.size)
    out[hit] = 210 * (1 - np.exp(-grey / 150))
    return out.reshape(gx.shape)


def signal(counts, rng, per_day=6):
    """EEG-like line: quiet noise, with a sharp spike on each active day."""
    n = len(counts) * per_day
    y = np.convolve(rng.normal(size=n + 4), [.25, .5, .7, .5, .25], "valid") * 1.7
    most = max(max(counts), 1)
    for i, c in enumerate(counts):
        if c:
            a, k = 14 + 44 * (c / most) ** .6, i * per_day + 2
            for off, part in ((-1, .25), (0, 1), (1, -.42), (2, .16)):
                if 0 <= k + off < n:
                    y[k + off] = a * part
    return y


def draw_frame(f, days, spots, wave):
    n, counts = len(days), [c for _, c in days]
    img = np.zeros((H * S, W * S))
    img[:330 * S, (CX - 175) * S:(CX + 175) * S] = draw_brain(f, n, spots)
    xs, top = np.linspace(40, W - 40, len(wave)), 295
    line = [(x * S * 2, (366 - y - top) * S * 2) for x, y in zip(xs, wave)]
    strip = Image.new("L", (W * S * 2, 105 * S * 2))  # twice as large, then shrunk, for smooth edges
    d = ImageDraw.Draw(strip)
    head = (f * 6 + 3) % len(line)
    d.line(line, fill=LINE_AHEAD, width=3)
    d.line(line[:head + 1], fill=LINE, width=6, joint="curve")
    (x, y), r = line[head], 6 * S
    d.ellipse((x - r, y - r, x + r, y + r), fill=205)
    part = img[top * S:(top + 105) * S]
    np.maximum(part, np.asarray(strip.resize((W * S, 105 * S), Image.BOX), float), out=part)
    im = Image.fromarray(img.astype("uint8"))
    d = ImageDraw.Draw(im)
    big, small = ImageFont.load_default(34 * S), ImageFont.load_default(14 * S)
    month = None
    for i, (iso, _) in enumerate(days):
        if iso[5:7] != month and (i == 0 or iso[8:] == "01") and i < n - 4:
            d.text((xs[i * 6] * S, (H - 24) * S), f"{date.fromisoformat(iso):%b}", font=small, fill=TEXT_DIM)
        month = iso[5:7]
    active = [i for i in range(f + 1) if counts[i]]
    if active:
        i = active[-1]
        fresh, day = max(.45, np.exp(-(f - i) / 10)), date.fromisoformat(days[i][0])
        d.text((40 * S, 30 * S), str(counts[i]), font=big, fill=int(TEXT * fresh + 85 * (1 - fresh)))
        d.text((40 * S, 70 * S), f"contribution{'s' * (counts[i] != 1)}, {day.day} {day:%b}", font=small, fill=TEXT_DIM)
    box, card = (0, 0, W * S - 1, H * S - 1), Image.new("L", im.size)
    d.rounded_rectangle(box, 9 * S, outline=BORDER, width=S)  # the same card as the stats
    ImageDraw.Draw(card).rounded_rectangle(box, 9 * S, fill=255)
    return Image.merge("RGBA", (im, im, im, card))


def render(days, only=None):
    """days: [(iso date, count)], oldest first. Returns one image per day."""
    rng, n = np.random.default_rng(11), len(days)
    counts = [c for _, c in days]
    most, spots = max(max(counts), 1), {}
    for i, c in enumerate(counts):  # fire on the side that faces the viewer on that day
        if c:
            a, b = rng.uniform(-.42, .42, 1), rng.uniform(-.05, .42, 1)
            w, _ = march(a, b, 2 * np.pi * i / n)
            spots[i] = to_brain(a, b, w, 2 * np.pi * i / n)[0], .4 + .6 * (c / most) ** .5
    job = partial(draw_frame, days=days, spots=spots, wave=signal(counts, rng))
    with ProcessPoolExecutor(4) as pool:
        return list(pool.map(job, only or range(n)))


def save(days):
    days = days[-WEEKS * 7:]
    frames = render(days)
    frames[0].save("brain.webp", save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, quality=72, method=3)
    frames[max(range(len(days)), key=lambda i: days[i][1])].save("brain-still.webp", quality=90)


if __name__ == "__main__":
    assert signal([0, 9, 0], np.random.default_rng(0)).argmax() == 8  # the spike sits on its own day
    from stats import fetch
    save(fetch()[1])
