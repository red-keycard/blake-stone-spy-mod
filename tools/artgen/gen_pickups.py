"""Caricatori da raccogliere nei livelli (sprite 927-934, 64x64 nel formato del gioco)."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import math
import os
import struct
import sys

import numpy as np

from sdf_render import Shape, render, rot_x, rot_y, rot_z, sd_round_box, sd_capsule, sd_cyl_z
from sdf2 import quantize

OUT = paths.MOD
DARK, MID, LIGHT = (44, 46, 54), (80, 84, 96), (150, 154, 164)
CYAN, ORANGE, RED, BRASS, TEAL = (90, 235, 255), (255, 140, 50), (190, 36, 32), (215, 170, 70), (20, 150, 150)


def box(b, r):
    return lambda p: sd_round_box(p, b, r)


def cylz(r, z0, z1):
    return lambda p: sd_cyl_z(p, r, z0, z1)


def sph(r):
    return lambda p: np.linalg.norm(p, axis=-1) - r


def save_sprite(sprite_id, idx):
    cols = [x for x in range(64) if (idx[:, x] > 0).any()]
    left, right = cols[0], cols[-1]
    ncols = right - left + 1
    header_size = 4 + 2 * ncols
    runs_per_col = []
    for x in range(left, right + 1):
        runs, y = [], 0
        while y < 64:
            if idx[y, x] > 0:
                s = y
                while y < 64 and idx[y, x] > 0:
                    y += 1
                runs.append((s, y))
            else:
                y += 1
        runs_per_col.append(runs)
    cmd_size = sum(len(r) * 6 + 2 for r in runs_per_col)
    pixel_base = header_size + cmd_size
    offsets, cmd_bytes, pixels = [], bytearray(), bytearray()
    for x, runs in zip(range(left, right + 1), runs_per_col):
        offsets.append(header_size + len(cmd_bytes))
        for s, e in runs:
            pos = pixel_base + len(pixels)
            pixels += bytes(idx[s:e, x].tolist())
            cmd_bytes += struct.pack("<HHH", e * 2, (pos - s) & 0xFFFF, s * 2)
        cmd_bytes += struct.pack("<H", 0)
    data = struct.pack("<HH", left, right) + b"".join(struct.pack("<H", o) for o in offsets) + cmd_bytes + pixels
    os.makedirs(os.path.join(OUT, "sprites"), exist_ok=True)
    with open(os.path.join(OUT, "sprites", f"sprite_{sprite_id}.vsp"), "wb") as f:
        f.write(data)


def mag_box(s, x, z, ang, h=3.2, col=DARK, strip=None):
    R = rot_y(ang)
    s.append(Shape(box((0.75, h / 2, 1.5), 0.18), col, 0.35, 20, pos=(x, h / 2, z), rot=R))
    s.append(Shape(box((0.6, 0.2, 1.2), 0.05), BRASS, 0.7, 40, pos=(x, h + 0.15, z), rot=R))
    if strip:
        s.append(Shape(box((0.78, h / 2 - 0.4, 0.15), 0.03), strip, emissive=True, pos=(x, h / 2, z - 1.45), rot=R))


def item(kind):
    s = []
    if kind == 0:      # SFP: due caricatori da pistola
        mag_box(s, -0.9, 0.2, 0.3, h=2.4)
        mag_box(s, 0.9, -0.3, -0.2, h=2.4, col=MID)
    elif kind == 1:    # fucile: due caricatori lunghi con striscia ciano
        mag_box(s, -1.0, 0.0, 0.2, h=4.0, strip=CYAN)
        mag_box(s, 1.0, 0.4, -0.3, h=4.0, strip=CYAN)
    elif kind == 2:    # cella ionica
        s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.3, 0.0, 4.2), MID, 0.5, 30))
        for y in (0.9, 2.1, 3.3):
            s.append(Shape(lambda p, y=y: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.36, y, y + 0.5), CYAN, emissive=True))
        s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.7, 4.1, 4.6), LIGHT, 0.6, 40))
    elif kind == 3:    # bombola di plasma
        s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.6, 0.0, 3.8), (60, 64, 74), 0.5, 30))
        s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.65, 1.3, 2.4), ORANGE, emissive=True))
        s.append(Shape(sph(1.2), (90, 94, 104), 0.5, 30, pos=(0, 3.9, 0)))
    elif kind == 4:    # scatola di cartucce
        s.append(Shape(box((2.2, 1.1, 1.4), 0.1), RED, 0.25, 12, pos=(0, 1.1, 0)))
        s.append(Shape(box((2.0, 0.15, 1.2), 0.05), (230, 220, 200), 0.2, pos=(0, 2.25, 0)))
        for i in range(4):
            s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.42, 0.0, 1.6), RED, 0.4, 20, pos=(-1.4 + i * 0.95, 2.2, -0.1)))
            s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.45, 0.0, 0.4), BRASS, 0.8, 40, pos=(-1.4 + i * 0.95, 2.1, -0.1)))
    elif kind == 5:    # cella del fucile a rotaia
        s.append(Shape(box((0.9, 0.9, 2.2), 0.3), (50, 54, 64), 0.5, 30, pos=(0, 0.9, 0), rot=rot_y(0.5)))
        s.append(Shape(box((0.95, 0.5, 1.6), 0.1), (200, 250, 255), emissive=True, pos=(0, 1.2, 0), rot=rot_y(0.5)))
    elif kind == 6:    # dardi della balestra
        for i, a in enumerate((-0.25, 0.0, 0.25)):
            R = rot_y(a)
            s.append(Shape(lambda p: sd_capsule(p, (0, 0, -2.8), (0, 0, 2.4), 0.16), LIGHT, 0.7, 40, pos=(-0.6 + i * 0.6, 0.25 + i * 0.05, 0), rot=R))
            s.append(Shape(box((0.03, 0.3, 0.6), 0.02), RED, 0.2, pos=(-0.6 + i * 0.6, 0.45, -2.4), rot=R))
            s.append(Shape(lambda p: sd_cyl_z(p, 0.25, 2.4, 3.0), (120, 124, 134), 0.8, 40, pos=(-0.6 + i * 0.6, 0.25, 0), rot=R))
    else:              # due granate
        for x, z in ((-1.1, 0.2), (1.1, -0.2)):
            s.append(Shape(sph(1.15), (50, 54, 60), 0.5, 30, pos=(x, 1.15, z)))
            s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.2, -0.15, 0.15), CYAN, emissive=True, pos=(x, 1.15, z)))
            s.append(Shape(box((0.3, 0.25, 0.3), 0.05), LIGHT, 0.6, pos=(x, 2.35, z)))
    return s


if __name__ == '__main__':
    from PIL import Image
    sheet = []
    for k in range(8):
        rgb, a = render(item(k), 64, 64, (0, 19.0, -36.0), (0, 1.6, 0), fov_deg=34, light=(-0.5, 0.8, -0.4), ss=4)
        rgb = np.clip(rgb, 0, 1)
        idx = quantize(rgb, a, dither=2.0)
        # appoggia l'oggetto sul pavimento dello sprite (ultima riga)
        rows = np.nonzero((idx > 0).any(axis=1))[0]
        shift = 63 - rows.max()
        idx = np.roll(idx, shift, axis=0)
        if shift > 0:
            idx[:shift] = 0
        save_sprite(927 + k, idx)
        from sdf2 import palette
        pal = palette().astype(np.uint8)
        im = np.zeros((64, 64, 3), np.uint8) + 60
        im[idx > 0] = pal[idx[idx > 0]]
        sheet.append(im)
        print(k, rows.max() - rows.min() + 1, flush=True)
    Image.fromarray(np.concatenate(sheet, axis=1)).resize((64 * 8 * 4, 256), Image.NEAREST).save('/tmp/pickups.png')
