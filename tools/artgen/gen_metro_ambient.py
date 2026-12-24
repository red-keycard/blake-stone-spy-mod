"""Assets for the metro setting.

Produce:
  hd/metro_water.png      floor puddle (decal, 256x256, transparent background)
  hd/metro_rail.png       rail along the tunnel (decal, 256x256, transparent background)
  sprites/sprite_955.vsp  rat (64x64 in the game format, free id)

Usage: python3 tools/artgen/gen_metro_ambient.py
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import os
import random
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from sdf2 import quantize

OUT = paths.MOD
RAT_SPRITE_ID = 955  # first free id after the 954 already used (900-954)


def water_texture():
    """Puddle: irregular edge, dark bottom and light reflections."""
    size = 256
    rng = random.Random(41)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # irregular shape: an ellipse whose radius varies along the edge
    pts = []
    for k in range(72):
        ang = 2 * np.pi * k / 72
        r = 0.36 + 0.05 * np.sin(3 * ang + 1.2) + rng.uniform(-0.02, 0.02)
        pts.append((size / 2 + np.cos(ang) * r * size, size / 2 + np.sin(ang) * r * size))
    draw.polygon(pts, fill=(18, 26, 34, 205))
    # thin light edge, like the meniscus of the water
    draw.line(pts + [pts[0]], fill=(70, 90, 105, 230), width=3)
    # reflections
    for _ in range(5):
        x, y = rng.uniform(80, 176), rng.uniform(90, 166)
        draw.ellipse([x - 12, y - 3, x + 12, y + 3], fill=(120, 150, 165, 120))
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    img.save(os.path.join(OUT, "hd", "metro_water.png"))


def rail_texture():
    """Two steel rails crossing the tile horizontally."""
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for y0 in (96, 150):
        # rail body
        draw.rectangle([0, y0, size, y0 + 14], fill=(92, 96, 104, 255))
        # shiny top
        draw.rectangle([0, y0, size, y0 + 3], fill=(170, 176, 186, 255))
        # shadow below
        draw.rectangle([0, y0 + 13, size, y0 + 14], fill=(40, 42, 48, 255))
    # dark wooden sleepers, at intervals
    for x in range(0, size, 64):
        draw.rectangle([x + 10, 84, x + 28, 170], fill=(56, 40, 28, 255))
    img.save(os.path.join(OUT, "hd", "metro_rail.png"))


def rat_sprite():
    """Rat in profile, 64x64, with tail and red eye."""
    size = 64
    rgba = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(rgba)
    fur = (96, 88, 80, 255)
    fur_dark = (58, 52, 48, 255)
    belly = (130, 120, 110, 255)
    # body
    draw.ellipse([14, 26, 46, 44], fill=fur)
    # belly
    draw.ellipse([20, 36, 42, 44], fill=belly)
    # testa
    draw.ellipse([40, 28, 56, 40], fill=fur)
    # muzzle
    draw.polygon([(54, 32), (62, 34), (54, 37)], fill=fur_dark)
    # ear
    draw.ellipse([42, 22, 50, 30], fill=fur_dark)
    # legs
    draw.rectangle([22, 42, 26, 48], fill=fur_dark)
    draw.rectangle([34, 42, 38, 48], fill=fur_dark)
    # thin curved tail
    draw.line([(14, 34), (4, 30), (2, 22), (6, 18)], fill=fur_dark, width=2)
    # eye
    draw.point((50, 33), fill=(200, 30, 30, 255))
    rgb01 = np.asarray(rgba.convert("RGB"), dtype=np.float64) / 255.0
    alpha = np.asarray(rgba.split()[3], dtype=np.float64) / 255.0
    return quantize(rgb01, alpha)


def save_sprite(sprite_id, idx):
    """Same column by column format as the other sprites (see gen_pickups.py)."""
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


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "hd"), exist_ok=True)
    water_texture()
    rail_texture()
    save_sprite(RAT_SPRITE_ID, rat_sprite())
    print("METRO AMBIENCE OK")
