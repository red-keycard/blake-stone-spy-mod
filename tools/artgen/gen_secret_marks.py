"""Righe sul pavimento davanti ai passaggi segreti: graffi lasciati dal muro che scorre (hd/secret_<n|e|s|w>.png).
La lettera e' il lato verso cui si spinge. Uso: python3 tools/artgen/gen_secret_marks.py"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

rng = np.random.default_rng(98)
S = 256
light = np.zeros((S, S)); dark = np.zeros((S, S))
yy, xx = np.mgrid[0:S, 0:S].astype(float)
# il muro sta in alto (nord): solchi paralleli che gli vanno incontro, piu' marcati vicino al muro
for x0 in (30, 47, 84, 128, 135, 171, 214, 226):
    length = rng.uniform(170, 262); w = rng.uniform(3.4, 6.2)
    c = x0 + np.sin(yy / 70 + x0) * 2.2
    fade = np.clip((length - yy) / 70, 0, 1) * (0.72 + 0.28 * np.sin(yy * .19 + x0) * np.sin(yy * .043 + x0 * 2))
    light = np.maximum(light, np.exp(-((xx - c) / w) ** 2) * fade)
    dark = np.maximum(dark, np.exp(-((xx - c - w * 1.5) / (w * .9)) ** 2) * fade)
dust = np.clip(1 - yy / 46, 0, 1) * (0.45 + 0.25 * rng.random((S, S))) * np.clip(np.minimum(xx, S - xx) / 26, 0, 1)   # polvere contro il muro
a = np.clip(np.maximum(np.maximum(light * .97, dark * .85), dust * .8), 0, 1)
k = np.clip(light + dust * .7, 0, 1)[..., None]
rgb = np.array([26, 24, 22]) * (1 - k) + np.array([236, 226, 200]) * k
im = Image.fromarray(np.dstack([rgb, a * 255]).clip(0, 255).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(.7))
for name, rot in (('n', 0), ('w', 90), ('s', 180), ('e', 270)):
    im.rotate(rot).save(os.path.join(paths.MOD, 'hd', f'secret_{name}.png'), optimize=True)
print('SEGNI OK')
