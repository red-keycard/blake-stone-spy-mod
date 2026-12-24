"""Particelle: sangue rosso/verde, scintille, fumo (sprite 935-952, 64x64 formato del gioco)."""
import math
import sys

import numpy as np
from PIL import Image

sys.argv = ['x']
from gen_pickups import save_sprite
from sdf2 import quantize, palette

rng = np.random.default_rng(7)
N = 64


def canvas():
    return np.zeros((N, N, 3)), np.zeros((N, N))


def splat(rgb, a, x, y, r, col, alpha=1.0):
    yy, xx = np.mgrid[0:N, 0:N]
    d = np.hypot(xx - x, yy - y)
    k = np.clip(1.0 - d / max(r, 0.6), 0, 1) ** 1.5 * alpha
    rgb[:] = rgb * (1 - k[..., None]) + np.array(col)[None, None, :] / 255.0 * k[..., None]
    a[:] = np.maximum(a, k)


def blood(color_dark, color_light, frames=4):
    parts = []
    for _ in range(70):
        ang = rng.uniform(0, 2 * math.pi)
        sp = rng.uniform(12, 48)
        parts.append([32 + rng.normal(0, 2.5), 28 + rng.normal(0, 2.5), math.cos(ang) * sp, math.sin(ang) * sp * 0.7 - 10, rng.uniform(1.4, 3.2)])
    out = []
    for f in range(frames):
        t = (f + 1) * 0.11
        rgb, a = canvas()
        fade = 1.0 - 0.5 * f / frames
        if f == 0:
            splat(rgb, a, 32, 28, 10, color_light, 0.95)
        for x0, y0, vx, vy, r in parts:
            x = x0 + vx * t
            y = y0 + vy * t + 40 * t * t
            col = color_light if r > 2.3 else color_dark
            splat(rgb, a, x, y, r * (1.0 + 0.3 * f), col, fade)
        out.append((rgb, a))
    return out


def sparks(frames=4):
    parts = []
    for _ in range(40):
        ang = rng.uniform(0, 2 * math.pi)
        sp = rng.uniform(70, 170)
        parts.append([math.cos(ang) * sp, math.sin(ang) * sp - 10])
    out = []
    for f in range(frames):
        t = (f + 1) * 0.07
        rgb, a = canvas()
        if f < 2:
            splat(rgb, a, 32, 30, 11 - f * 4, (255, 250, 220), 1.0)
        for vx, vy in parts:
            x0, y0 = 32 + vx * (t - 0.05), 30 + vy * (t - 0.05) + 60 * (t - 0.05) ** 2
            x1, y1 = 32 + vx * t, 30 + vy * t + 60 * t * t
            for s in np.linspace(0, 1, 6):
                col = (255, 240, 160) if s > 0.5 else (255, 160, 50)
                splat(rgb, a, x0 + (x1 - x0) * s, y0 + (y1 - y0) * s, 1.4, col, 1.0 - f * 0.15)
        out.append((rgb, a))
    return out


def smoke(frames=6):
    puffs = [[32 + rng.normal(0, 5), 44 + rng.normal(0, 3), rng.uniform(7, 11), rng.uniform(-6, 6)] for _ in range(10)]
    out = []
    for f in range(frames):
        t = f / (frames - 1)
        rgb, a = canvas()
        for x, y, r, vx in puffs:
            g = 80 + 50 * t
            splat(rgb, a, x + vx * t * 3, y - 26 * t, r * (1 + 1.4 * t), (g, g, g + 8), 0.9 * (1 - 0.6 * t))
        out.append((rgb, a))
    return out


sets = [
    (935, blood((110, 8, 8), (190, 20, 20))),
    (939, blood((30, 90, 10), (90, 190, 30))),
    (943, sparks()),
    (947, smoke()),
]
pal = palette().astype(np.uint8)
sheet = []
for first, frames in sets:
    for i, (rgb, a) in enumerate(frames):
        idx = quantize(np.clip(rgb, 0, 1), a, thr=0.3, dither=2.0)
        idx[:, :][idx > 0] = idx[idx > 0]
        if not (idx > 0).any():
            idx[32, 32] = 1
        save_sprite(first + i, idx)
        im = np.zeros((N, N, 3), np.uint8) + 60
        im[idx > 0] = pal[idx[idx > 0]]
        sheet.append(im)
print('ok', len(sheet))
Image.fromarray(np.concatenate(sheet, axis=1)).resize((N * len(sheet) * 3, N * 3), Image.NEAREST).save('/tmp/particles.png')
