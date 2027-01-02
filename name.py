"""The name as 3D particles that collapse into a brainwave and form again. Run by hand: python name.py

Writes name-dark.webp, name-light.webp and a still of each, all with a transparent background."""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEXT, W, H, N, FRAME_MS, COUNT = "SATHVIK PARANGI", 900, 190, 108, 72, 46_000
THEMES = {  # letter face, letter depth, hot core, hot edge
    "dark": [(226, 233, 243), (84, 98, 120), (255, 176, 60), (255, 74, 20)],
    "light": [(36, 42, 52), (140, 150, 166), (240, 120, 0), (214, 48, 10)],
}


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def blur(layers, radius):
    """Gaussian blur of (layers, height, width) through the FFT, with empty space around it."""
    h, w = H + 64, W + 64
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    kernel = np.exp(-2 * (np.pi * radius) ** 2 * (fy ** 2 + fx ** 2))
    return np.fft.irfft2(np.fft.rfft2(layers, (h, w)) * kernel, (h, w))[:, :H, :W]


def letters(rng):
    """Points in the text, centred on 0, with depth; and how close each is to an outline."""
    font = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 99)
    font.set_variation_by_axes([700, 100])
    mask = Image.new("L", (W, H))
    ImageDraw.Draw(mask).text((W / 2, H / 2), TEXT, font=font, fill=255, anchor="mm")
    soft = np.asarray(mask.filter(ImageFilter.GaussianBlur(3)), float) / 255
    ys, xs = np.nonzero(np.asarray(mask) > 128)
    edge = np.clip((1 - soft[ys, xs]) * 2, 0, 1)
    pick = rng.choice(len(xs), COUNT, p=(.35 + edge) / (.35 + edge).sum())
    p = np.stack([xs[pick] + rng.random(COUNT) - W / 2, ys[pick] + rng.random(COUNT) - H / 2], 1)
    depth = np.where(rng.random(COUNT) < .62, 0, rng.random(COUNT)) * 18
    return p, depth, edge[pick]


def wave(x, t):
    """A travelling brainwave: a quiet rhythm with sharp spikes."""
    y = 5 * np.sin(x * .04 - t * 9) + 3 * np.sin(x * .095 + t * 6)
    for k in range(-3, 4):
        u = (x - (k * 217 + t * 195)) / 7
        y += -60 * np.exp(-u ** 2) + 35 * np.exp(-(u - 2.3) ** 2) - 12 * np.exp(-((u - 6) / 2) ** 2)
    return y


def render(theme):
    rng = np.random.default_rng(2)
    face, back, hot, ember = (np.array(c, float) for c in THEMES[theme])
    p, depth, edge = letters(rng)
    across = (p[:, 0] + W / 2) / W
    line_x = (rng.random(COUNT) - .5) * W * .97
    spread, lift = rng.normal(size=COUNT) * 1.2, rng.normal(size=(COUNT, 2)) * 32
    late = .25 * rng.random(COUNT)
    frames = []
    for f in range(N):
        # 0 = name, 1 = brainwave. The change runs from left to right.
        m = smooth((f - 50 - 11 * (across + late)) / 13) - smooth((f - 76 - 11 * (across + late)) / 15)
        t = (f - 63) / N * 2.2
        yaw = .2 * np.sin(2 * np.pi * (f + 6) / N)
        zoom = 1 / (1 + (p[:, 0] * np.sin(yaw) + depth) / 1300)
        name_x, name_y = (p[:, 0] * np.cos(yaw) - (depth - 8) * np.sin(yaw) * 2.2) * zoom, (p[:, 1] + depth * .16) * zoom
        fly = np.sin(np.pi * m)
        x = name_x * (1 - m) + line_x * m + fly * lift[:, 0]
        y = name_y * (1 - m) + (wave(line_x, t) + spread) * m + fly * lift[:, 1]
        pulse = np.exp(-((across - (f - 6) / 38) / .045) ** 2)  # a spark running through the letters
        heat = np.clip(np.maximum(m * 1.1, pulse), 0, 1)[:, None]
        cold = face + (back - face) * (depth / 18)[:, None] ** .5
        glow = hot + (ember - hot) * np.clip(fly + .5 * (1 - edge) * pulse, 0, 1)[:, None]
        colour = cold * (1 - heat) + glow * heat
        weight = np.where(depth > 0, .3, .8 + .5 * edge) * (1 - .45 * m) * (1 + .5 * heat[:, 0])
        ix, iy = (x + W / 2).astype(int), (y + H / 2).astype(int)
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
        cell = iy[ok] * W + ix[ok]
        layers = [np.bincount(cell, weight[ok], W * H)] + [np.bincount(cell, weight[ok] * colour[ok, k], W * H) for k in range(3)]
        layers = np.stack(layers).reshape(4, H, W)
        total = np.maximum(sum(gain * blur(layers, radius) for radius, gain in ((.5, 1.5), (2.5, .5), (8, .22 if theme == "dark" else .1))), 0)
        alpha = np.clip((1 - np.exp(-1.7 * total[0]) - .05) / .95, 0, 1)  # fades to nothing, without a visible rim
        rgb = total[1:] / np.maximum(total[0], 1e-6)
        out = np.concatenate([np.clip(rgb, 0, 255), alpha[None] * 255]).transpose(1, 2, 0)
        frames.append(Image.fromarray(out.astype("uint8"), "RGBA"))
    frames[0].save(f"name-{theme}.webp", save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, quality=40, alpha_quality=45, method=4)
    frames[0].save(f"name-{theme}-still.webp", quality=90)
    return theme


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        print(list(pool.map(render, THEMES)))
