"""Ritaglia i fotogrammi di fpw.py e li mette in mod/bstone_mod/hd/<arma>/ con frames.txt (pixel 1080p).

Uso: python3 tools/blender/pack_weapons.py [cartella dei render, default /tmp/fpw] [arma ...]
Si tengono 6 bit per colore: i PNG pesano meno della meta' e a occhio non cambia nulla.
"""
import os
import sys

import numpy as np
from PIL import Image

SRC = sys.argv[1] if len(sys.argv) > 1 else '/tmp/fpw'
DST = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../mod/bstone_mod/hd')
want = sys.argv[2:] or sorted(d for d in os.listdir(SRC) if os.path.isdir(os.path.join(SRC, d)))
for w in want:
    names = sorted(f[:-4] for f in os.listdir(os.path.join(SRC, w)) if f.endswith('.png'))
    out = os.path.join(DST, w)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    lines, size = [], 0
    for n in names:
        im = Image.open(os.path.join(SRC, w, n + '.png')).convert('RGBA')
        k = 1080 / im.height
        box = im.split()[3].point(lambda p: 255 if p > 3 else 0).getbbox()
        if box is None:
            continue
        x0, y0, x1, y1 = max(0, box[0] - 2), max(0, box[1] - 2), min(im.width, box[2] + 2), im.height
        c = im.crop((x0, y0, x1, y1))
        p = os.path.join(out, n + '.png')
        a = np.asarray(c).copy()
        a[..., :3] &= 0xFC
        a[a[..., 3] < 4] = 0
        Image.fromarray(a, 'RGBA').save(p, optimize=True)
        size += os.path.getsize(p)
        lines.append(f'{n} {x0 * k:.1f} {y0 * k:.1f} {(x1 - x0) * k:.1f} {(y1 - y0) * k:.1f}')
    with open(os.path.join(out, 'frames.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'{w}: {len(lines)} fotogrammi, {size // 1024} KB')
