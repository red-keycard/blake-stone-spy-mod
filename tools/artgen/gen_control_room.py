"""Assets of the metro control room.

Produce:
  sprites/sprite_956.vsp  64x64 desk monitor (teal screen, dark desk)

On a floor the mod sprites are placed with map code 600 + (id - 900):
so sprite 956 becomes object 656 of the maps (notes/MAPS.md).

Usage: python3 tools/artgen/gen_control_room.py
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import os
import struct

import numpy as np
from PIL import Image, ImageDraw

from sdf2 import quantize

OUT = paths.MOD
MONITOR_SPRITE_ID = 956  # 955 is the rat (gen_metro_ambient.py)


def monitor_sprite():
    """Monitor: teal screen with lines of text, grey case, dark desk and keyboard."""
    size = 64
    rgba = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(rgba)
    wood = (46, 36, 28, 255)
    wood_light = (74, 58, 42, 255)
    wood_dark = (28, 22, 18, 255)
    case = (58, 60, 66, 255)
    case_light = (94, 98, 106, 255)
    case_dark = (32, 34, 38, 255)

    # --- desk: light top, dark side
    draw.rectangle([2, 53, 61, 58], fill=wood)
    draw.rectangle([2, 53, 61, 54], fill=wood_light)
    draw.rectangle([2, 59, 61, 63], fill=wood_dark)

    # --- keyboard on the top
    draw.rectangle([17, 48, 46, 52], fill=case_dark)
    for row, y in enumerate((49, 51)):
        for x in range(19, 45, 3):
            draw.rectangle([x, y, x + 1, y], fill=case_light)

    # --- monitor stand
    draw.rectangle([29, 40, 34, 46], fill=case_dark)
    draw.rectangle([24, 45, 39, 47], fill=case)

    # --- monitor case
    draw.rectangle([11, 5, 52, 42], fill=case)
    draw.rectangle([11, 5, 52, 6], fill=case_light)
    draw.rectangle([11, 5, 12, 42], fill=case_light)
    draw.rectangle([11, 41, 52, 42], fill=case_dark)
    draw.rectangle([51, 5, 52, 42], fill=case_dark)

    # --- screen: teal, lighter at the top
    # (all colours are opaque: quantize() makes anything with low alpha transparent,
    #  so the scan lines are recomputed darker instead of being overlaid)
    screen = [15, 9, 48, 37]
    for y in range(screen[1], screen[3] + 1):
        t = (y - screen[1]) / max(1, screen[3] - screen[1])
        # from phosphor teal (56,150,132) to a dark background (10,34,32)
        r = int(56 - 46 * t)
        g = int(150 - 116 * t)
        b = int(132 - 100 * t)
        if (y - screen[1]) % 2 == 1:
            r, g, b = int(r * 0.62), int(g * 0.62), int(b * 0.62)
        draw.rectangle([screen[0], y, screen[2], y], fill=(r, g, b, 255))

    # lines of "text" on the phosphor
    text = (150, 245, 210, 255)
    for i, (y, x1) in enumerate(((12, 44), (15, 38), (18, 41), (21, 34), (24, 44), (27, 30))):
        draw.rectangle([18, y, x1, y + 1], fill=text)
        draw.rectangle([18 + (i * 5) % 9, y + 2, 20 + (i * 5) % 9, y + 2], fill=(96, 190, 160, 255))
    # chart at the bottom: phosphor bars
    for i, h in enumerate((2, 4, 3, 6, 5, 7, 4, 6, 3, 5)):
        x = 18 + i * 3
        draw.rectangle([x, 35 - h, x + 1, 35], fill=(120, 230, 190, 255))

    # reflection on the glass: two short light strips at the top left (opaque)
    for i, (x0, y0) in enumerate(((17, 11), (18, 13))):
        draw.rectangle([x0, y0, x0 + 7 - i * 2, y0 + 1], fill=(120, 210, 186, 255))
    # inner frame of the glass
    draw.rectangle(screen, outline=case_dark)
    # power light
    draw.rectangle([46, 39, 47, 40], fill=(120, 240, 140, 255))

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
    save_sprite(MONITOR_SPRITE_ID, monitor_sprite())
    print("CONTROL ROOM OK")
