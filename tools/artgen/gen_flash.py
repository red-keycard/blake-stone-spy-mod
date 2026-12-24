"""Muzzle flashes of the weapons: hd/flash_<colour><n>.png. Original shapes generated from scratch.

Usage: python3 tools/artgen/gen_flash.py
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

N = 512
COL = {'hot': ((1.0, .97, .84), (1.0, .70, .22), (.93, .27, .05)),       # gunpowder
       'ion': ((.95, 1.0, 1.0), (.36, .90, 1.0), (.06, .36, .95)),        # ions and magnetic rail
       'plasma': ((1.0, 1.0, .90), (1.0, .80, .25), (.95, .36, .08))}


def noise(rng, s):
    a = gaussian_filter(rng.normal(size=(N, N)), s, mode='wrap'); return a / a.std()


def flash(seed, kind):
    rng = np.random.default_rng(seed); yy, xx = np.mgrid[-1:1:N * 1j, -1:1:N * 1j]
    wx, wy = noise(rng, 14) * .016, noise(rng, 14) * .016; X, Y = xx + wx, yy + wy; r = np.hypot(X, Y)
    n = {'hot': 5, 'ion': 6, 'plasma': 8}[kind]; k = np.zeros_like(r)
    for i in range(n):                                                     # tongues of fire: wide at the base, pointed at the end
        c = 2 * np.pi * (i + rng.uniform(-.30, .30)) / n; al = X * np.cos(c) + Y * np.sin(c); la = np.abs(-X * np.sin(c) + Y * np.cos(c))
        L = rng.uniform(.50, .92); q = np.clip(al / L, 0, 1); w = rng.uniform(.13, .19) * (.55 + 1.6 * q) * (1 - q) ** .85 + 1e-4
        k = np.maximum(k, np.clip(1 - la / w, 0, 1) ** .7 * (1 - q) ** .55 * (al > 0))
    R = .46 if kind == 'plasma' else .33; k = np.maximum(k, np.clip(1 - r / R, 0, 1) ** .7)
    k = np.clip(gaussian_filter(k, 3) * (1 + noise(rng, 6) * .16 + noise(rng, 16) * .12), 0, 1)
    k = np.maximum(k, np.clip(1 - r / .24, 0, 1) ** .55); halo = np.clip(1 - np.hypot(xx, yy), 0, 1) ** 2.4 * .42
    a = np.clip(k * 2.3, 0, 1); a = np.maximum(a, halo); white, mid, edge = (np.array(c) for c in COL[kind])
    u = np.clip(k * 1.9, 0, 1)[..., None]; v = np.clip((k - .42) * 3.0, 0, 1)[..., None]
    rgb = edge * (1 - u) + mid * u; rgb = rgb * (1 - v) + white * v
    out = np.dstack([rgb, a]); return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    for kind in COL:
        for i in range(4):
            Image.fromarray(flash(100 + i + 17 * len(kind), kind), 'RGBA').save(os.path.join(paths.MOD, 'hd', f'flash_{kind}{i}.png'), optimize=True)
    print('VAMPE OK')
