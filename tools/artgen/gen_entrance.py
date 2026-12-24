"""Ingresso dello STAR Institute (Piano 0): insegna, colonne illuminate, grata segreta,
tappeto rosso (decal del pavimento) e paletti col cordone.

Uso: python3 gen_entrance.py <vgapal.cpp> <out bstone_mod>
"""
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PALFILE, OUT = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], "/tmp/unused", PALFILE, OUT]
import gen_city as gc  # noqa: E402  (quantize, save_sprite, palette)

F = '/usr/share/fonts/truetype/dejavu/'
rng = np.random.default_rng(11)


def save_level_page(page, idx):
    path = os.path.join(OUT, "maps", "map_11_walls")
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, f"page_{page}.raw"), "wb") as f:
        f.write(idx.T.astype(np.uint8).tobytes())


def marble(base=(22, 20, 26)):
    img = np.zeros((64, 64, 3)) + base
    img += rng.normal(0, 2.5, (64, 64, 1))
    # venature
    for _ in range(5):
        x, y = rng.uniform(0, 64), rng.uniform(0, 64)
        a = rng.uniform(0, math.pi)
        for t in range(60):
            xi, yi = int(x + math.cos(a) * t) % 64, int(y + math.sin(a) * t * 0.6) % 64
            img[yi, xi] += 10
    return img


def sign_strip(text, width, height=22, size=17, align="center"):
    """Lettere dorate illuminate su fascia scura; restituisce RGB float (height x width)."""
    im = Image.new('RGB', (width * 4, height * 4), (14, 12, 16))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(F + 'DejaVuSans-Bold.ttf', size * 4)
    w = d.textlength(text, font=font)
    # spaziatura uniforme tra le lettere
    spacing = size * 0.5
    total = w + spacing * (len(text) - 1)
    # allineata verso la casella vicina, cosi' la parola si legge continua tra due muri
    x = {"right": width * 4 - total - spacing / 2, "left": spacing / 2}.get(align, (width * 4 - total) / 2)
    glow = Image.new('L', im.size, 0)
    gd = ImageDraw.Draw(glow)
    for ch in text:
        gd.text((x, height * 2 - size * 2.3), ch, font=font, fill=255)
        x += d.textlength(ch, font=font) + spacing
    g = np.asarray(glow.filter(ImageFilter.GaussianBlur(6))).astype(float) / 255.0
    core = np.asarray(glow).astype(float) / 255.0
    arr = np.asarray(im).astype(float)
    arr += g[..., None] * np.array([120, 80, 20])
    arr = arr * (1 - core[..., None]) + core[..., None] * np.array([255, 214, 120])
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((width, height), Image.LANCZOS)
    return np.asarray(out).astype(float)


def entrance_tiles():
    """4 muri d'ingresso: insegna 'STAR' (2 caselle) e 'INSTITUTE' (2 caselle)."""
    tiles = []
    # ogni casella ha le sue lettere: nessuna lettera tagliata sul bordo tra due muri
    for text, size, al in (("ST", 17, "right"), ("AR", 17, "left"), ("INST", 12, "right"), ("ITUTE", 12, "left")):
        strip = sign_strip(text, 64, 22, size, al)
        if True:
            img = marble()
            # cornice dorata sopra e sotto l'insegna
            img[2:3, :] = (200, 160, 70)
            img[27:28, :] = (200, 160, 70)
            img[4:26, :] = strip
            # vetrata con luce calda dell'atrio
            img[32:62, 3:61] = (120, 92, 50)
            for y in range(32, 62):
                img[y, 3:61] += (y - 32) * 1.2
            img[32:62, 31:33] = (40, 36, 30)
            img[46:47, 3:61] = (40, 36, 30)
            # sagome dentro (ospiti al gala)
            for cx in (14, 46):
                if rng.random() < 0.8:
                    img[38:62, cx - 3:cx + 3] = (55, 40, 30)
                    img[35:39, cx - 2:cx + 2] = (60, 44, 34)
            img[62:64, :] = (90, 80, 60)
            tiles.append(np.clip(img, 0, 255))
    return tiles


def column_tile():
    """Colonna di marmo scuro con lanterna calda."""
    img = marble((28, 26, 32))
    img[:, 0:4] = (60, 56, 64)
    img[:, 60:64] = (60, 56, 64)
    # lanterna
    cy = 26
    yy, xx = np.mgrid[0:64, 0:64]
    d = np.hypot(xx - 32, (yy - cy) * 0.8)
    img += np.clip(1 - d / 26, 0, 1)[..., None] ** 2 * np.array([150, 110, 50])
    img[cy - 7:cy + 8, 27:37] = (255, 220, 140)
    img[cy - 8:cy - 6, 25:39] = (40, 34, 24)
    img[cy + 7:cy + 9, 25:39] = (40, 34, 24)
    img[62:64, :] = (90, 80, 60)
    return np.clip(img, 0, 255)


def vent_tile():
    """Pannello di servizio con grata: il passaggio segreto (muro spingibile)."""
    img = gc.star_facade.__wrapped__() if hasattr(gc.star_facade, '__wrapped__') else None
    base = np.zeros((64, 64, 3)) + (30, 50, 90)
    for x in range(64):
        base[:, x, :] += 18 * math.sin(x * 0.21) + 10
    base[:, 0:2] = base[:, 62:64] = (150, 156, 170)
    base[0:2, :] = (150, 156, 170)
    # grata in basso
    base[38:60, 14:50] = (70, 74, 82)
    for y in range(40, 58, 3):
        base[y:y + 1, 16:48] = (25, 26, 30)
    base[38:39, 14:50] = base[59:60, 14:50] = (130, 134, 140)
    base[56:60, :] = (60, 230, 255)
    base[60:64, :] = (60, 64, 76)
    return np.clip(base, 0, 255)


def carpet_decal():
    """Tappeto rosso (texture HD del pavimento, 256x256, il lungo e' lungo l'asse y)."""
    W = 256
    arr = np.zeros((W, W, 4))
    yy, xx = np.mgrid[0:W, 0:W]
    inside = (xx > 40) & (xx < W - 40)
    red = np.array([150, 18, 26]) + rng.normal(0, 6, (W, W, 1))
    pile = 8 * np.sin(yy * 0.9 + xx * 0.13)
    arr[..., :3] = red + pile[..., None] * 0.3
    # bordi dorati
    gold = (np.abs(xx - 52) < 5) | (np.abs(xx - (W - 52)) < 5)
    arr[gold, :3] = (205, 160, 60)
    arr[..., 3] = np.where(inside, 255, 0)
    # ombra morbida ai lati
    edge = np.clip(np.minimum(xx - 40, W - 40 - xx) / 6.0, 0, 1)
    arr[..., :3] *= (0.75 + 0.25 * edge)[..., None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'hd', 'decal_carpet.png'))


def stanchion_sprite():
    """Paletto d'ottone con cordone di velluto rosso."""
    img = np.zeros((64, 64, 3))
    a = np.zeros((64, 64))
    for x0 in (10, 52):
        img[34:62, x0 - 1:x0 + 2] = (210, 170, 70)
        a[34:62, x0 - 1:x0 + 2] = 1
        img[32:35, x0 - 2:x0 + 3] = (240, 200, 90)
        a[32:35, x0 - 2:x0 + 3] = 1
        img[61:63, x0 - 4:x0 + 5] = (180, 140, 60)
        a[61:63, x0 - 4:x0 + 5] = 1
    for x in range(10, 53):
        t = (x - 10) / 42.0
        y = int(36 + 8 * math.sin(t * math.pi))
        img[y:y + 2, x] = (160, 20, 30)
        a[y:y + 2, x] = 1
    return gc.quantize(img, a)


if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'hd'), exist_ok=True)
    tiles = entrance_tiles()
    codes = {33: tiles[0], 34: tiles[1], 35: tiles[2], 36: tiles[3], 37: column_tile(), 38: vent_tile()}
    for code, img in codes.items():
        light = gc.quantize(img)
        dark = gc.quantize(np.clip(img * 0.8, 0, 255))
        save_level_page(2 * code - 2, light)
        save_level_page(2 * code - 1, dark)
        gc.save_preview(f'entrance_{code}', light)
    carpet_decal()
    gc.save_sprite(954, stanchion_sprite())
    print('ok')
