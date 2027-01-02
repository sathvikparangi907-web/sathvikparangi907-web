"""The last 20 weeks of contributions as brain activity: every active day is an EEG spike that fires a rotating brain.

Writes brain.webp (one frame per day, loops without a jump) and brain-still.webp. Needs numpy and pillow."""
from datetime import date

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, WEEKS, FRAME_MS = 900, 420, 20, 75
CX, CY, SCALE, TILT = 450, 166, 166, 0.28
# soft black and white: a smooth grey brain on pitch black, active areas in silver, nothing pure white
BG, HALO = np.zeros(3), np.zeros(3)
BACK, FRONT = np.array([46, 46, 46.]), np.array([54, 54, 54.])
CORE, RING, LINE = np.array([255, 255, 255.]), np.array([255, 255, 255.]), (172, 172, 172)


def make_brain(rng, n=260_000):
    """Surface points, normals and brightness: a folded cerebrum, temporal lobes, cerebellum and stem."""
    def shell(k, centre, size):
        d = rng.normal(size=(k, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        normal = d / size
        return d * size + centre, normal / np.linalg.norm(normal, axis=1, keepdims=True)

    def inside(p, centre, size):
        return (((p - centre) / size) ** 2).sum(1) < .97

    parts = [(.66, (0, 0, .06), (.68, .95, .64)), (.09, (.43, .2, -.27), (.25, .52, .22)), (.09, (-.43, .2, -.27), (.25, .52, .22)),
             (.12, (0, -.62, -.38), (.46, .32, .23)), (.04, (0, -.3, -.6), (.11, .13, .3))]
    parts = [(s, np.array(c, float), np.array(r, float)) for s, c, r in parts]
    P, N, B = [], [], []
    for i, (share, centre, size) in enumerate(parts):
        p, nrm = shell(int(n * share), centre, size)
        keep = ~np.any([inside(p, c, r) for j, (_, c, r) in enumerate(parts) if j != i], axis=0)
        if i == 0:
            keep &= p[:, 2] > -.34
        p, nrm = p[keep], nrm[keep]
        if i < 3:  # folds: the zero lines of a warped gyroid make a brain-like labyrinth
            q = p * 13 + 1.2 * np.sin(p[:, [1, 2, 0]] * 5.3 + i)
            g = np.abs((np.sin(q) * np.cos(q[:, [1, 2, 0]])).sum(1))
            fold = np.clip(g / .55, 0, 1) ** 1.3
        elif i == 3:
            fold = .25 + .75 * np.abs(np.sin(p[:, 2] * 42 + 3 * p[:, 0] ** 2)) ** 1.5
        else:
            fold = np.full(len(p), .8)
        if i == 0:  # the gap between the two halves
            gap = np.exp(-(p[:, 0] / .045) ** 2)
            fold = fold * (1 - gap)
            p = p * (1 - .1 * gap[:, None])
        P.append(p * (1 - .045 * (1 - fold[:, None])))
        N.append(nrm)
        B.append(.07 + .93 * fold)
    return np.concatenate(P), np.concatenate(N), np.concatenate(B)


def view(p, angle):
    """Turn around the vertical axis, then tilt. Returns right, up, towards the viewer."""
    c, s, ct, st = np.cos(angle), np.sin(angle), np.cos(TILT), np.sin(TILT)
    x, y, z = p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 2]
    return np.stack([x, z * ct + y * st, z * st - y * ct], 1)


def blur(img, r):
    return np.asarray(Image.fromarray(np.clip(img, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r)), float)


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


def render(days, only=None):
    """days: [(iso date, count)], oldest first. Returns one RGB image per day."""
    rng, n = np.random.default_rng(11), len(days)
    counts, most = [c for _, c in days], max(max(c for _, c in days), 1)
    P, N, B = make_brain(rng)
    base = BACK + np.clip((P[:, 1:2] + .9) / 1.8, 0, 1) * (FRONT - BACK)
    spots = {}
    for i, c in enumerate(counts):  # fire on the side that faces the viewer on that day
        if c:
            facing = np.flatnonzero((view(N, 2 * np.pi * i / n)[:, 2] > .72) & (B > .6))
            spots[i] = P[rng.choice(facing)]
    wave, x0, x1, base_y = signal(counts, rng), 40, W - 40, 366
    xs, ys = np.linspace(x0, x1, len(wave)), base_y - wave
    line = list(zip(xs.tolist(), ys.tolist()))
    big, small = ImageFont.load_default(34), ImageFont.load_default(14)
    gy, gx = np.mgrid[0:H, 0:W]
    halo = np.exp(-(((gx - CX) / 300) ** 2 + ((gy - CY) / 170) ** 2))[..., None] * HALO
    card = Image.new("L", (W, H))
    ImageDraw.Draw(card).rounded_rectangle((0, 0, W - 1, H - 1), 9, fill=255)
    out = []
    for f in only or range(n):
        v, nz = view(P, 2 * np.pi * f / n), view(N, 2 * np.pi * f / n)[:, 2]
        px, py = (CX + v[:, 0] * SCALE).astype(int), (CY - v[:, 1] * SCALE).astype(int)
        cell = (py // 4) * W + px // 4
        nearest = np.full(H * W, -9.)
        np.maximum.at(nearest, cell, v[:, 2])
        seen = (nz > 0) & (v[:, 2] > nearest[cell] - .12)
        light = np.where(seen, B ** 1.15 * (.28 + .5 * np.clip(nz, 0, 1) + .9 * (1 - np.clip(nz, 0, 1)) ** 3), 0)
        colour = base * light[:, None]
        flash, core_all, ring_all = 0., np.zeros(len(P)), np.zeros(len(P))
        for i, spot in spots.items():
            age = (f - i) % n
            if age < 16:
                power = .4 + .6 * (counts[i] / most) ** .5
                d = np.linalg.norm(P - spot, axis=1)
                core = np.exp(-(d / (.15 + .12 * power)) ** 2) * np.exp(-age / 3.5)
                ring = np.exp(-((d - .075 * age) / .05) ** 2) * np.exp(-age / 5)
                core_all, ring_all = np.maximum(core_all, core * power), np.maximum(ring_all, ring * power)
                flash += power * np.exp(-age / 3)
        # firing replaces the blue instead of adding to it, so it keeps its own colour
        mix = np.clip(core_all + ring_all, 0, 1)[:, None]
        fire = (core_all[:, None] * CORE + ring_all[:, None] * RING) * np.where(seen, .1 + .9 * B, 0)[:, None]
        colour = colour * (1 - .85 * mix) + fire * .68
        img = np.stack([np.bincount(py * W + px, colour[:, k], H * W) for k in range(3)], 1).reshape(H, W, 3)
        img *= np.minimum(1, 235 / np.maximum(img.max(2, keepdims=True), 1))  # keep the hue when points pile up
        img = BG + halo * (1 + .5 * min(flash, 2)) + img * .12 + 1.0 * blur(img, 1.35) + .25 * blur(img, 3)
        img = 205 * (1 - np.exp(-np.maximum(img - 5, 0) / 125))  # soft highlights, and the background stays pitch black

        head = (f * 6 + 3) % len(line)
        layer = Image.new("RGB", (W * 3, H * 3))  # drawn three times larger and shrunk, for smooth edges
        d = ImageDraw.Draw(layer)
        d.line([(x * 3, y * 3) for x, y in line], fill=(62, 62, 62), width=3)
        d.line([(x * 3, y * 3) for x, y in line[:head + 1]], fill=LINE, width=5, joint="curve")
        hx, hy = line[head]
        d.ellipse((hx * 3 - 9, hy * 3 - 9, hx * 3 + 9, hy * 3 + 9), fill=(205, 205, 205))
        img = np.maximum(img, np.asarray(layer.resize((W, H), Image.BOX), float))
        im = Image.fromarray(np.clip(img, 0, 255).astype("uint8"))
        d = ImageDraw.Draw(im)
        month = None
        for i, (iso, _) in enumerate(days):
            if iso[5:7] != month and (i == 0 or iso[8:] == "01") and i < n - 4:
                d.text((xs[i * 6], H - 20), f"{date.fromisoformat(iso):%b}", font=small, fill=(125, 125, 125))
            month = iso[5:7]
        active = [i for i in range(f + 1) if counts[i]]
        if active:
            i = active[-1]
            fresh = max(.45, np.exp(-(f - i) / 10))
            day = date.fromisoformat(days[i][0])
            d.text((40, 30), str(counts[i]), font=big, fill=tuple(int(a * fresh + b * (1 - fresh)) for a, b in zip((214, 214, 214), (85, 85, 85))))
            d.text((40, 70), f"contribution{'s' * (counts[i] != 1)}, {day.day} {day:%b}", font=small, fill=(145, 145, 145))
        d.rounded_rectangle((0, 0, W - 1, H - 1), 9, outline=(48, 48, 48))  # the same card as the stats
        im.putalpha(card)
        out.append(im)
    return out


def save(days):
    days = days[-WEEKS * 7:]
    frames = render(days)
    frames[0].save("brain.webp", save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, quality=62, method=4)
    frames[max(range(len(days)), key=lambda i: days[i][1])].save("brain-still.webp", quality=88)
    return frames


if __name__ == "__main__":
    assert signal([0, 9, 0], np.random.default_rng(0)).argmax() == 8  # the spike sits on its own day
    from stats import fetch
    save(fetch()[1])
