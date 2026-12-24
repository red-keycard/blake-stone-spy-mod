"""Texture dei livelli della mod: muri (64x64, palette del gioco) e pavimenti/soffitti HD (256x256 PNG).

Uso: python3 tools/artgen/gen_level_textures.py [--sheet FILE.png]
- Muri: mod/bstone_mod/maps/map_<livello>_walls/page_<p>.raw, con p = (codice muro - 1) * 2 e +1 (lato in ombra).
  Valgono solo in quel livello: il motore ripristina le pagine originali quando si cambia piano.
- Pavimenti e soffitti: mod/bstone_mod/hd/fl_*.png, usati come decalcomanie (write_lines(..., "decals", ...)).
Tutto e' disegnato qui: nessun file esterno, nessuna grafica del gioco originale.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
from sdf2 import palette, quantize  # noqa: E402

OUT = paths.MOD
Q = 4                      # si disegna a 256 e si riduce a 64
rng = np.random.default_rng(2612)

# codici muro usati dai livelli nuovi (liberi: non sono interruttori, distributori o ascensori)
W = dict(
    # metro (41)
    TRAIN_SIDE=46, TRAIN_WIN=48, TRAIN_DOOR=50, TRAIN_NOSE=52, TILE=62, TILE_SIGN=56, POSTER=59,
    # cargo (71)
    PORTHOLE=10, BULK=1, BULK2=2, ENGINE=16, CREW=42, HAZ=33, BRIDGE=26, CARGOBOX=34,
    # scafo (86)
    HULL=1, HULL2=2, HULLWIN=10, SPACE=9, PANEL=16, LOCKDOOR=33,
    # villa (87, 88, 89)
    HEDGE=3, VFACADE=4, VWINDOW=5, VDOOR=6, SEA=9, ROCKW=54, GRATE=20, VAULT=7, VAULT2=8, WOODP=42, PAINT1=43, PAINT2=44, BOOKS=52,
    DAMASK=1, DAMASK2=2, FIREPL=34, MARBLEW=16, CURTAIN=10, PARAPET=46, NIGHTSEA=48, SKYLIGHT=59, KITCHEN=62,
    # ascensori della villa
    ELEV_SIGN=50, ELEV_SIDE=22, ELEV_CAB=26, ELEV_PANEL=56, ELEV_DOOR=60,
)


def blank(c):
    im = Image.new('RGB', (64 * Q, 64 * Q), c)
    return im, ImageDraw.Draw(im)


def grain(im, amt=6, blur=0.0, scale=1):
    a = np.asarray(im, float)
    h, w = a.shape[:2]
    n = rng.normal(0, amt, (h // scale, w // scale, 1)).repeat(scale, 0).repeat(scale, 1)[:h, :w]
    im = Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8))
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


def vshade(im, top=1.12, bot=0.8):
    a = np.asarray(im, float)
    k = np.linspace(top, bot, a.shape[0])[:, None, None]
    return Image.fromarray(np.clip(a * k, 0, 255).astype(np.uint8))


def R(d, x0, y0, x1, y1, c, hi=None, lo=None, w=1):
    """rettangolo in pixel del gioco (0..64) con bordo chiaro e scuro"""
    d.rectangle([x0 * Q, y0 * Q, x1 * Q - 1, y1 * Q - 1], fill=c)
    if hi:
        d.rectangle([x0 * Q, y0 * Q, x1 * Q - 1, (y0 + w) * Q - 1], fill=hi)
        d.rectangle([x0 * Q, y0 * Q, (x0 + w) * Q - 1, y1 * Q - 1], fill=hi)
    if lo:
        d.rectangle([x0 * Q, (y1 - w) * Q, x1 * Q - 1, y1 * Q - 1], fill=lo)
        d.rectangle([(x1 - w) * Q, y0 * Q, x1 * Q - 1, y1 * Q - 1], fill=lo)


def El(d, cx, cy, r, c, ry=None):
    ry = ry or r
    d.ellipse([(cx - r) * Q, (cy - ry) * Q, (cx + r) * Q, (cy + ry) * Q], fill=c)


def rivets(d, pts, c=(190, 196, 206), lo=(40, 44, 52)):
    for x, y in pts:
        El(d, x + .4, y + .5, 1.1, lo)
        El(d, x, y, .9, c)


def text(d, s, x, y, h, c):
    from PIL import ImageFont
    try:
        f = ImageFont.truetype('DejaVuSans-Bold.ttf', int(h * Q))
    except OSError:
        f = ImageFont.load_default()
    d.text((x * Q, y * Q), s, font=f, fill=c, anchor='mm')


# ------------------------------------------------------------------ metro
def train(kind):
    im, d = blank((58, 74, 92))
    R(d, 0, 0, 64, 6, (40, 44, 52), (84, 90, 100)); R(d, 0, 6, 64, 44, (166, 174, 182)); R(d, 0, 40, 64, 47, (150, 30, 26), (206, 70, 56), (90, 14, 12)); R(d, 0, 47, 64, 56, (120, 128, 138), None, (60, 64, 72)); R(d, 0, 56, 64, 64, (22, 22, 26))
    for x in (12, 46): El(d, x, 62, 6, (54, 56, 62)); El(d, x, 62, 2.4, (120, 124, 130))
    if kind in ('win', 'side'):
        for x in ((4, 28), (36, 60)):
            R(d, x[0], 12, x[1], 32, (24, 30, 36), (90, 96, 104), (200, 204, 210)); R(d, x[0] + 2, 14, x[1] - 2, 30, (34, 52, 62))
            d.line([(x[0] + 4) * Q, 28 * Q, (x[0] + 12) * Q, 15 * Q], fill=(92, 124, 136), width=5)
            if kind == 'win': R(d, x[0] + 2, 23, x[1] - 2, 30, (74, 48, 30)); d.line([(x[0] + 13) * Q, 14 * Q, (x[0] + 17) * Q, 21 * Q, (x[0] + 12) * Q, 27 * Q], fill=(160, 186, 196), width=2)
    if kind == 'door':
        R(d, 8, 8, 56, 56, (130, 138, 148), (196, 202, 210), (60, 64, 70)); R(d, 31, 9, 33, 55, (30, 32, 36))
        for x in (12, 36): R(d, x, 14, x + 16, 36, (30, 44, 54), (80, 86, 94), (190, 196, 204))
        R(d, 9, 40, 55, 46, (176, 142, 30))
    if kind == 'nose':
        R(d, 6, 10, 58, 34, (24, 36, 46), (90, 96, 104), (200, 204, 210)); R(d, 31, 10, 33, 34, (120, 126, 134)); R(d, 14, 2, 50, 8, (18, 18, 20)); text(d, 'M3', 32, 5.2, 5, (240, 150, 40))
        for x in (10, 54): El(d, x, 51, 4, (60, 62, 68)); El(d, x, 51, 2.8, (232, 220, 170))
    im = grain(im, 4)
    # ruggine e sporco che colano
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(16):
        x = rng.integers(0, 256); y = rng.integers(20, 180); d.line([x, y, x + rng.integers(-3, 4), y + rng.integers(20, 90)], fill=(70, 38, 20, 90), width=int(rng.integers(2, 6)))
    return vshade(im, 1.05, .82)


def tiles(kind='plain'):
    im, d = blank((60, 62, 60))
    for j in range(8):
        for i in range(8):
            v = int(rng.integers(-12, 12)); c = (182 + v, 188 + v, 174 + v)
            if j in (2,): c = (26 + v // 2, 92 + v, 78 + v)
            if rng.random() < .05: c = (92, 84, 72)
            R(d, i * 8 + .4, j * 8 + .4, i * 8 + 7.8, j * 8 + 7.8, c, tuple(min(255, q + 34) for q in c), tuple(int(q * .7) for q in c), .6)
    if kind == 'sign':
        R(d, 4, 14, 60, 34, (16, 40, 92), (220, 224, 230), (220, 224, 230), 1); text(d, 'UNDER', 32, 20, 9, (240, 240, 240)); text(d, 'GROUND', 32, 28.5, 8, (240, 240, 240)); El(d, 32, 48, 0, (0, 0, 0))
    if kind == 'poster':
        R(d, 14, 8, 50, 56, (206, 190, 150), (120, 110, 90), (90, 80, 64)); R(d, 16, 10, 48, 32, (34, 60, 92)); El(d, 32, 23, 8, (226, 186, 70)); d.polygon([(16 * Q, 32 * Q), (28 * Q, 20 * Q), (38 * Q, 32 * Q)], fill=(20, 34, 44)); d.polygon([(30 * Q, 32 * Q), (42 * Q, 22 * Q), (48 * Q, 32 * Q)], fill=(26, 44, 54))
        text(d, 'STAR', 32, 38, 8, (150, 30, 24)); text(d, 'TRAVEL', 32, 45, 6, (60, 50, 40)); d.polygon([(44 * Q, 8 * Q), (50 * Q, 8 * Q), (50 * Q, 17 * Q)], fill=(60, 62, 60))
    im = grain(im, 5); d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(9):
        x = rng.integers(0, 256); d.line([x, rng.integers(0, 60), x + rng.integers(-8, 8), rng.integers(120, 256)], fill=(48, 40, 28, 60), width=int(rng.integers(4, 14)))
    return vshade(im, 1.0, .72)


# ------------------------------------------------------------------ cargo e scafo
def bulkhead(v=0):
    im, d = blank((72, 82, 96))
    R(d, 0, 0, 64, 64, (76, 88, 104)); R(d, 0, 0, 64, 5, (54, 60, 70), (120, 130, 144)); R(d, 0, 57, 64, 64, (40, 44, 52), (96, 104, 116))
    R(d, 3, 8, 61, 54, (88, 100, 118), (132, 146, 164), (48, 56, 68))
    if v == 0: R(d, 8, 13, 56, 30, (72, 82, 98), (46, 54, 66), (120, 132, 150)); R(d, 8, 34, 56, 49, (72, 82, 98), (46, 54, 66), (120, 132, 150))
    else:
        for x in (10, 20, 30): R(d, x, 5, x + 5, 57, (120, 92, 52), (190, 152, 92), (64, 46, 24))
        R(d, 40, 16, 56, 34, (30, 34, 40), (110, 120, 134), (60, 66, 76)); [R(d, 42, 19 + k * 4, 54, 21 + k * 4, (64, 72, 84)) for k in range(4)]; R(d, 40, 40, 56, 46, (190, 140, 20)); text(d, 'C-7', 48, 43, 5, (20, 20, 20))
    rivets(d, [(5, 10), (59, 10), (5, 52), (59, 52), (32, 10), (32, 52)])
    return vshade(grain(im, 4), 1.08, .8)


def porthole(hull=False):
    im = bulkhead(0) if not hull else hullplate(0)
    d = ImageDraw.Draw(im)
    El(d, 32, 30, 25, (46, 50, 58)); El(d, 31.5, 29.5, 24.4, (150, 158, 170)); El(d, 32, 30, 21.6, (70, 76, 88)); El(d, 31.5, 29.5, 19.6, (6, 9, 22))
    for k in range(10):
        a = k * .6283; El(d, 32 + np.cos(a) * 22.9, 30 + np.sin(a) * 22.9, 1.1, (214, 220, 228))
    for _ in range(26):
        a, r = rng.random() * 6.28, rng.random() ** .5 * 18; El(d, 32 + np.cos(a) * r, 30 + np.sin(a) * r, .35, (240, 240, 255))
    return im


def engine():
    im, d = blank((38, 40, 46))
    for y in range(4, 60, 14): R(d, 0, y, 64, y + 9, (104, 108, 116), (168, 172, 180), (50, 52, 58), 2)
    for x in (12, 44): R(d, x, 0, x + 9, 64, (128, 76, 34), (204, 138, 74), (66, 36, 14), 2)
    for x, y in ((28, 13), (28, 41)): R(d, x, y, x + 10, y + 10, (24, 26, 30), (120, 124, 130)); El(d, x + 5, y + 5, 3.6, (226, 224, 210)); d.line([(x + 5) * Q, (y + 5) * Q, (x + 7) * Q, (y + 3) * Q], fill=(180, 20, 20), width=3)
    return vshade(grain(im, 6), 1.05, .75)


def crew():
    im, d = blank((150, 140, 118))
    R(d, 0, 0, 64, 40, (170, 162, 142)); R(d, 0, 40, 64, 43, (90, 84, 70), (206, 198, 176)); R(d, 0, 43, 64, 64, (46, 78, 84), (80, 118, 124), (24, 44, 48))
    R(d, 10, 9, 28, 32, (110, 104, 88), (70, 66, 54), (196, 190, 170)); R(d, 12, 11, 26, 30, (30, 58, 80)); El(d, 19, 21, 5, (210, 176, 110)); R(d, 38, 12, 56, 28, (232, 226, 206), (120, 114, 98), (120, 114, 98)); [R(d, 41, 15 + k * 3, 53 - k * 2, 16 + k * 3, (110, 104, 92)) for k in range(4)]
    return vshade(grain(im, 4), 1.05, .82)


def hazard(kind='door'):
    im, d = blank((80, 84, 92)); R(d, 0, 0, 64, 64, (92, 98, 108), (140, 146, 156), (50, 54, 60), 2)
    for k in range(-2, 10): d.polygon([((k * 10) * Q, 64 * Q), ((k * 10 + 5) * Q, 64 * Q), ((k * 10 + 15) * Q, 50 * Q), ((k * 10 + 10) * Q, 50 * Q)], fill=(214, 168, 20)); 
    d.rectangle([0, 49 * Q, 256, 50 * Q], fill=(30, 30, 30)); R(d, 12, 8, 52, 44, (70, 76, 86), (44, 48, 54), (130, 138, 148), 1); text(d, 'AIR' if kind == 'door' else 'LIFE', 32, 20, 11, (232, 236, 240)); text(d, 'LOCK' if kind == 'door' else 'POD', 32, 33, 11, (232, 236, 240))
    return grain(im, 4)


def bridge():
    im, d = blank((26, 30, 40)); R(d, 0, 0, 64, 64, (34, 40, 52), (70, 80, 98), (14, 16, 22), 1)
    R(d, 4, 5, 38, 28, (6, 26, 30), (90, 100, 116), (90, 100, 116)); [d.line([5 * Q, y * Q, 37 * Q, y * Q], fill=(12, 60, 62), width=2) for y in range(8, 28, 4)]
    pts = [(5 + i * 1.6, 17 + 6 * np.sin(i * .7) * np.cos(i * .23)) for i in range(20)]; d.line([(x * Q, y * Q) for x, y in pts], fill=(70, 240, 200), width=4)
    R(d, 42, 5, 60, 28, (40, 14, 10), (90, 100, 116), (90, 100, 116)); [R(d, 44, 8 + k * 5, 44 + int(rng.integers(5, 14)), 10 + k * 5, (240, 120, 40)) for k in range(4)]
    for j in range(4):
        for i in range(9): R(d, 5 + i * 6.2, 33 + j * 5, 9 + i * 6.2, 36 + j * 5, [(210, 50, 40), (60, 190, 90), (220, 170, 50), (70, 90, 110), (70, 90, 110)][int(rng.integers(0, 5))])
    R(d, 0, 56, 64, 64, (54, 62, 76), (110, 122, 140))
    return grain(im, 3)


def cargobox():
    im, d = blank((150, 66, 24)); R(d, 0, 0, 64, 64, (168, 76, 28), (222, 124, 62), (84, 34, 10), 2)
    for x in range(5, 60, 7): R(d, x, 5, x + 3.5, 59, (140, 60, 20), (206, 106, 50), (90, 36, 12))
    R(d, 15, 20, 49, 42, (208, 200, 182), (90, 80, 70), (90, 80, 70)); text(d, 'STAR', 32, 27, 9, (40, 40, 46)); text(d, 'EXPORT', 32, 36, 6.4, (150, 30, 24))
    return vshade(grain(im, 6), 1.05, .8)


def hullplate(v=0):
    im, d = blank((150, 154, 162)); R(d, 0, 0, 64, 64, (164, 168, 176), (208, 212, 218), (96, 100, 108), 1)
    R(d, 0, 31, 64, 32.4, (84, 88, 96)); R(d, 31, 0, 32.2, 31, (84, 88, 96)); R(d, 18, 32, 19.2, 64, (84, 88, 96)); R(d, 46, 32, 47.2, 64, (84, 88, 96))
    if v: R(d, 6, 6, 26, 25, (120, 126, 136), (76, 80, 88), (204, 208, 214)); [R(d, 8, 9 + k * 4, 24, 11 + k * 4, (58, 62, 70)) for k in range(4)]; R(d, 36, 8, 58, 14, (200, 60, 30)); R(d, 24, 40, 42, 56, (176, 124, 36), (236, 190, 90), (100, 66, 14)); text(d, 'S-12', 47, 11, 5, (240, 240, 240))
    rivets(d, [(3, 3), (28, 3), (35, 3), (60, 3), (3, 28), (28, 28), (35, 28), (60, 28), (3, 36), (15, 36), (22, 36), (43, 36), (50, 36), (60, 36), (3, 60), (15, 60), (22, 60), (43, 60), (50, 60), (60, 60)], (226, 230, 236), (92, 96, 104))
    im = grain(im, 5); d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(5): x, y = rng.integers(10, 246, 2); r = rng.integers(3, 8); d.ellipse([x - r, y - r, x + r, y + r], fill=(60, 62, 68, 170)); d.ellipse([x - r + 1, y - r + 2, x + r - 2, y + r - 1], fill=(30, 32, 36, 200))
    return im


def stars(planet=False):
    im, d = blank((3, 5, 14))
    for _ in range(70):
        x, y = rng.random(2) * 64; c = int(rng.integers(90, 255)); El(d, x, y, .35 + .3 * (rng.random() < .2), (c, c, min(255, c + 20)))
    if planet: El(d, 32, 104, 62, (30, 70, 130)); El(d, 32, 107, 62, (52, 108, 170))
    return im


# ------------------------------------------------------------------ villa
def hedge():
    im, d = blank((14, 40, 14))
    for _ in range(1500):
        x, y = rng.random(2) * 64; g = int(rng.integers(50, 130) * (1.15 - y / 90)); El(d, x, y, float(rng.uniform(.6, 1.7)), (int(g * .30), g, int(g * .22)), float(rng.uniform(.5, 1.1)))
    return vshade(im, 1.1, .55)


def facade(kind='plain'):
    im, d = blank((186, 182, 172)); R(d, 0, 0, 64, 64, (190, 187, 178))
    for y in range(0, 64, 16):
        R(d, 0, y, 64, y + .8, (150, 134, 110)); off = 0 if (y // 16) % 2 else 16
        for x in range(off, 65, 32): R(d, x, y, x + .8, y + 16, (150, 134, 110))
    R(d, 0, 0, 64, 5, (232, 222, 200), (250, 244, 228), (140, 126, 104)); R(d, 0, 57, 64, 64, (130, 118, 100), (176, 162, 138))
    if kind == 'window':
        R(d, 14, 10, 50, 52, (240, 232, 212), (252, 248, 236), (150, 136, 112)); R(d, 18, 14, 46, 49, (250, 206, 118)); R(d, 18, 14, 25, 49, (142, 34, 30)); R(d, 39, 14, 46, 49, (142, 34, 30)); R(d, 31.2, 14, 32.8, 49, (236, 228, 208)); R(d, 18, 29, 46, 30.6, (236, 228, 208))
        El(d, 32, 22, 2, (255, 246, 200)); R(d, 12, 51, 52, 55, (236, 228, 208), (252, 248, 236), (140, 126, 104))
    if kind == 'door':
        R(d, 8, 6, 56, 64, (240, 232, 212), (252, 248, 236), (150, 136, 112)); R(d, 13, 12, 51, 64, (78, 36, 16), (130, 70, 36), (36, 14, 6)); R(d, 31.4, 12, 32.6, 64, (30, 12, 4))
        for x in (16, 36):
            for y, h in ((16, 18), (38, 20)): R(d, x, y, x + 12, y + h, (98, 48, 22), (52, 22, 8), (146, 84, 46))
        El(d, 29, 40, 1.6, (232, 190, 80)); El(d, 35, 40, 1.6, (232, 190, 80))
    return vshade(grain(im, 5), .92, .62)


def sea(moon=False):
    im, d = blank((6, 12, 28)); a = np.zeros((256, 256, 3)); 
    for y in range(256):
        t = y / 255; a[y] = (8 + 14 * t, 14 + 22 * t, 34 + 34 * t) if t < .55 else (4, 16 + 10 * (1 - t), 34 - 10 * t)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(50): x, y = rng.random() * 64, rng.random() * 33; El(d, x, y, .35, (210, 214, 240))
    if moon: El(d, 32, 13, 6, (240, 236, 210)); El(d, 30, 12, 5.2, (14, 22, 46))
    for _ in range(60 if moon else 26):
        y = 36 + rng.random() * 27; x = 32 + rng.normal(0, 3 + (y - 36) * .35) if moon else rng.random() * 62; w = 1 + rng.random() * 3; R(d, x, y, x + w, y + .6, (150, 160, 170) if rng.random() < .5 else (60, 84, 110))
    return im


def rock():
    im, d = blank((60, 52, 44))
    for _ in range(170):
        x, y = rng.random(2) * 64; r = float(rng.uniform(2, 7)); v = int(rng.integers(40, 104)); El(d, x + .8, y + 1, r, (24, 20, 18), r * .7); El(d, x, y, r, (v, int(v * .9), int(v * .78)), r * .7)
    return vshade(grain(im.filter(ImageFilter.GaussianBlur(1.2)), 6), 1.0, .7)


def vault(v=0):
    im, d = blank((52, 44, 36))
    for j in range(6):
        y = j * 10.7; off = -8 if j % 2 else 0
        for i in range(5):
            q = int(rng.integers(-16, 16)); c = (112 + q, 94 + q, 74 + q); R(d, off + i * 16 + .5, y + .5, off + i * 16 + 15.3, y + 10.2, c, tuple(min(255, k + 30) for k in c), tuple(int(k * .6) for k in c), .9)
    if v:
        R(d, 26, 16, 38, 19, (50, 50, 54)); R(d, 30, 19, 34, 40, (60, 40, 24)); El(d, 32, 13, 5.4, (240, 110, 20), 7); El(d, 32, 14, 3.2, (255, 220, 110), 5)
    return vshade(grain(im, 6), 1.0, .66)


def grate():
    im = facade(); d = ImageDraw.Draw(im); R(d, 14, 26, 50, 60, (60, 56, 52), (170, 156, 130), (90, 80, 66), 2); R(d, 17, 29, 47, 57, (8, 8, 10))
    for x in range(19, 47, 5): R(d, x, 29, x + 1.8, 57, (96, 100, 108), (160, 164, 172), (40, 42, 46), .5)
    R(d, 17, 42, 47, 44, (96, 100, 108), (160, 164, 172))
    return im


def wood(kind='plain'):
    im, d = blank((84, 42, 18)); R(d, 0, 0, 64, 64, (96, 50, 22)); R(d, 0, 0, 64, 5, (120, 66, 32), (176, 110, 60), (50, 22, 8)); R(d, 0, 40, 64, 43, (120, 66, 32), (176, 110, 60), (50, 22, 8)); R(d, 0, 58, 64, 64, (62, 28, 10), (116, 62, 30))
    for x in (4, 36): R(d, x, 45, x + 24, 56, (82, 40, 16), (46, 20, 8), (140, 82, 44))
    if kind == 'plain':
        for x in (4, 36): R(d, x, 9, x + 24, 37, (82, 40, 16), (46, 20, 8), (140, 82, 44))
    if kind in ('p1', 'p2'):
        R(d, 8, 7, 56, 39, (196, 150, 54), (244, 210, 116), (110, 76, 20), 2)
        if kind == 'p1':   # marina al tramonto
            R(d, 11, 10, 53, 24, (222, 140, 84)); R(d, 11, 24, 53, 36, (44, 74, 100)); El(d, 32, 22, 4, (252, 226, 150)); d.polygon([(20 * Q, 30 * Q), (30 * Q, 14 * Q), (30 * Q, 30 * Q)], fill=(238, 230, 210)); d.polygon([(31 * Q, 30 * Q), (31 * Q, 17 * Q), (38 * Q, 30 * Q)], fill=(220, 208, 184)); R(d, 18, 30, 40, 32.5, (70, 34, 16))
        else:              # natura morta
            R(d, 11, 10, 53, 36, (36, 26, 22)); R(d, 11, 28, 53, 36, (108, 74, 44)); El(d, 26, 25, 5, (170, 40, 28)); El(d, 34, 26, 4.4, (206, 150, 44)); El(d, 40, 24, 3, (84, 110, 40)); R(d, 43, 14, 47, 29, (44, 74, 50)); R(d, 44, 11, 46, 15, (44, 74, 50))
    if kind == 'books':
        R(d, 2, 4, 62, 60, (40, 18, 8))
        for j in range(4):
            y = 6 + j * 13.5; x = 4.0; R(d, 2, y + 11.5, 62, y + 13, (120, 66, 32), (170, 104, 56))
            while x < 59:
                w = float(rng.uniform(1.8, 3.6)); h = float(rng.uniform(7.5, 11)); c = [(120, 26, 22), (28, 56, 84), (34, 76, 44), (140, 104, 44), (70, 44, 70), (164, 150, 118)][int(rng.integers(0, 6))]
                R(d, x, y + 11.5 - h, min(60, x + w), y + 11.5, c, tuple(min(255, k + 44) for k in c), tuple(int(k * .5) for k in c), .5); R(d, x, y + 13 - h, min(60, x + w), y + 13.6 - h, (214, 176, 90)); x += w + .3
    if kind == 'fire':
        im2, d = blank((90, 46, 20)); im = im2; R(d, 0, 0, 64, 64, (96, 50, 22)); R(d, 6, 18, 58, 64, (206, 196, 180), (240, 234, 222), (130, 120, 104), 2); R(d, 3, 14, 61, 20, (222, 212, 196), (250, 246, 236), (140, 130, 112), 1); R(d, 16, 28, 48, 64, (16, 10, 8), (90, 82, 72), (90, 82, 72))
        for _ in range(60): x = rng.normal(32, 6); h = abs(rng.normal(0, 9)); El(d, x, 58 - h, 2.6 * (1 - h / 34), [(240, 96, 16), (252, 176, 40), (255, 236, 140)][int(rng.integers(0, 3))], 3.4)
        R(d, 20, 58, 44, 61, (70, 36, 16)); R(d, 26, 5, 38, 14, (196, 150, 54), (244, 210, 116), (110, 76, 20)); El(d, 32, 9.5, 3.4, (240, 236, 224))
    return vshade(grain(im, 5), 1.05, .8)


def damask(v=0):
    base = (92, 16, 24) if v == 0 else (22, 56, 48); im, d = blank(base); hi = tuple(int(c * 1.5 + 14) for c in base)
    for j in range(-1, 5):
        for i in range(-1, 5):
            x, y = i * 16 + (8 if j % 2 else 0), j * 12 + 4; El(d, x, y, 2.2, hi, 4.2); El(d, x - 3.4, y + 1.6, 1.8, hi, 1.2); El(d, x + 3.4, y + 1.6, 1.8, hi, 1.2); El(d, x, y, 1, base, 2.2)
    R(d, 0, 0, 64, 4, (200, 160, 70), (246, 216, 130), (110, 80, 24)); R(d, 0, 46, 64, 49, (120, 66, 32), (180, 114, 62), (50, 22, 8)); R(d, 0, 49, 64, 64, (78, 38, 16), (120, 66, 32), (34, 14, 6))
    if v == 0: R(d, 29, 22, 35, 34, (196, 150, 54), (244, 210, 116), (110, 76, 20)); El(d, 32, 17, 4.6, (255, 222, 150), 5.4)
    return vshade(grain(im, 3), 1.05, .82)


def marblew():
    im, d = blank((206, 200, 188)); a = np.asarray(im, float)
    yy, xx = np.mgrid[0:256, 0:256]
    n = sum(np.sin(xx * .021 * k + np.sin(yy * .03 * k + k) * 2.2 + k * 1.7) / k for k in (1, 2, 3, 5)); a = a - (np.exp(-(n * 3.2) ** 2) * 62)[..., None] * np.array([.8, .8, .9]); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    R(d, 0, 0, 64, 5, (196, 158, 74), (244, 214, 130), (110, 80, 24)); R(d, 0, 56, 64, 64, (60, 56, 58), (120, 114, 112)); R(d, 0, 0, 2, 64, (176, 168, 156)); R(d, 62, 0, 64, 64, (150, 142, 130))
    return vshade(grain(im, 3), 1.02, .82)


def curtain():
    im, d = blank((120, 18, 26)); xx = np.arange(256); k = .62 + .38 * np.sin(xx * .147) * np.cos(xx * .031 + .4)
    a = np.asarray(im, float) * (k[None, :, None] * 1.35); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); R(d, 0, 0, 64, 7, (150, 110, 40), (240, 206, 116), (90, 60, 14))
    for x in range(0, 64, 4): R(d, x, 7, x + 2, 10, (214, 172, 80))
    return vshade(grain(im, 4), 1.05, .75)


def parapet():
    im = sea(); d = ImageDraw.Draw(im); R(d, 0, 30, 64, 35, (206, 196, 176), (240, 234, 218), (120, 110, 94)); R(d, 0, 57, 64, 64, (176, 166, 146), (214, 206, 188), (90, 82, 70))
    for x in range(3, 64, 10): El(d, x + 2, 48, 3.2, (196, 186, 166), 7); R(d, x + .6, 35, x + 3.6, 57, (196, 186, 166)); R(d, x + .6, 35, x + 1.6, 57, (232, 226, 210))
    return grain(im, 3)


def kitchen():
    im, d = blank((206, 210, 206))
    for j in range(8):
        for i in range(8):
            c = (222, 226, 220) if j < 4 else ((40, 44, 50) if (i + j) % 2 else (222, 226, 220)); R(d, i * 8 + .4, j * 8 + .4, i * 8 + 7.7, j * 8 + 7.7, c, tuple(min(255, k + 24) for k in c), tuple(int(k * .76) for k in c), .6)
    R(d, 6, 6, 58, 8, (150, 154, 160)); [R(d, x, 8, x + 1, 13, (150, 154, 160)) for x in (12, 24, 36, 48)]; [El(d, x + .5, 17, 4.4, (60, 62, 68)) for x in (12, 36)]; [El(d, x + .5, 17, 4.0, (176, 96, 44)) for x in (24, 48)]
    return vshade(grain(im, 3), 1.0, .8)


def skylight():
    im, d = blank((60, 64, 72)); R(d, 0, 0, 64, 64, (128, 132, 138), (180, 184, 190), (64, 66, 72), 2); [R(d, 5, 6 + k * 7, 59, 10 + k * 7, (70, 74, 82), (40, 42, 48), (160, 164, 170)) for k in range(7)]; R(d, 24, 54, 40, 60, (200, 60, 30))
    return vshade(grain(im, 5), .95, .7)


def elevator(kind):
    """ascensore della villa: ottone e acciaio, insegna accesa. kind: side, sign, door, cab, panel"""
    gold, gh, gl = (190, 146, 58), (246, 214, 128), (104, 74, 22)
    if kind in ('cab', 'panel'):
        im, d = blank((150, 156, 166)); [R(d, x, 0, x + 15, 64, (156, 162, 172), (206, 212, 220), (96, 100, 110)) for x in (0.5, 16.5, 32.5, 48.5)]
        R(d, 0, 0, 64, 6, (255, 246, 214)); R(d, 0, 6, 64, 8, gold, gh, gl); R(d, 0, 38, 64, 41, gold, gh, gl); R(d, 0, 58, 64, 64, (60, 62, 70))
        if kind == 'panel':
            R(d, 14, 11, 50, 55, (52, 56, 64), (120, 126, 136), (20, 22, 26), 2); R(d, 18, 14, 46, 23, (16, 6, 4)); d.polygon([(32 * Q, 15 * Q), (38 * Q, 21.5 * Q), (26 * Q, 21.5 * Q)], fill=(255, 150, 30))
            for k in range(3): El(d, 32, 30 + k * 8, 3.2, gl); El(d, 32, 30 + k * 8, 2.6, (255, 226, 130) if k == 0 else (190, 186, 174))
        return vshade(grain(im, 3), 1.08, .86)
    im, d = blank((206, 200, 188)); R(d, 0, 0, 64, 64, (196, 190, 176)); R(d, 0, 0, 64, 4, gold, gh, gl); R(d, 0, 57, 64, 64, (60, 56, 58), (120, 114, 112))
    if kind == 'side': R(d, 5, 9, 59, 52, (206, 200, 186), (150, 142, 126), (236, 230, 216), 1)
    if kind == 'sign':
        R(d, 4, 8, 60, 25, (24, 10, 4), gold, gold, 1.4); text(d, 'ELEVATOR', 32, 17, 8, (255, 178, 40))
        R(d, 20, 30, 44, 53, (30, 32, 38), gold, gold, 1.2); d.polygon([(32 * Q, 33 * Q), (40 * Q, 43 * Q), (24 * Q, 43 * Q)], fill=(90, 240, 120)); R(d, 29, 43, 35, 50, (90, 240, 120))
    if kind == 'door':
        R(d, 5, 6, 59, 64, gold, gh, gl, 2); R(d, 10, 11, 54, 64, (128, 134, 146)); R(d, 10, 11, 31.6, 64, (142, 148, 160), (196, 202, 212), (80, 84, 94)); R(d, 32.4, 11, 54, 64, (142, 148, 160), (196, 202, 212), (80, 84, 94)); R(d, 14, 18, 28, 46, (120, 126, 138), (84, 88, 98), (180, 186, 196)); R(d, 36, 18, 50, 46, (120, 126, 138), (84, 88, 98), (180, 186, 196))
    return vshade(grain(im, 3), 1.05, .84)


# livello -> {codice muro: immagine}
def level_walls():
    v = {W['HEDGE']: hedge(), W['VFACADE']: facade(), W['VWINDOW']: facade('window'), W['VDOOR']: facade('door'), W['SEA']: sea(), W['NIGHTSEA']: sea(True), W['ROCKW']: rock(), W['GRATE']: grate(), W['VAULT']: vault(), W['VAULT2']: vault(1)}
    h = {W['WOODP']: wood(), W['PAINT1']: wood('p1'), W['PAINT2']: wood('p2'), W['BOOKS']: wood('books'), W['DAMASK']: damask(), W['DAMASK2']: damask(1), W['FIREPL']: wood('fire'), W['MARBLEW']: marblew(), W['CURTAIN']: curtain(), W['KITCHEN']: kitchen(), W['VAULT']: vault(), W['VAULT2']: vault(1)}
    keep = rng.bit_generator.state           # cosi' le texture gia' approvate restano identiche
    e = {W['ELEV_' + k.upper()]: elevator(k) for k in ('sign', 'side', 'cab', 'panel', 'door')}
    hg = {W['BULK']: bulkhead(0), W['BULK2']: bulkhead(1), W['ENGINE']: engine(), W['CREW']: crew(), W['HAZ']: hazard('door'), W['BRIDGE']: bridge(), W['CARGOBOX']: cargobox()}
    ff = {2: hullplate(0), 4: hullplate(1), W['PORTHOLE']: porthole(True), W['ENGINE']: engine(), W['CREW']: crew(), W['HAZ']: hazard('pod'), W['BRIDGE']: bridge(), 52: cargobox()}
    rng.bit_generator.state = keep
    return {
        13: {**hg, **{W['ELEV_' + k.upper()]: e[W['ELEV_' + k.upper()]] for k in ('sign', 'side', 'cab', 'panel', 'door')}}, 26: ff,
        41: {W['TRAIN_SIDE']: train('side'), W['TRAIN_WIN']: train('win'), W['TRAIN_DOOR']: train('door'), W['TRAIN_NOSE']: train('nose'), W['TILE']: tiles(), W['TILE_SIGN']: tiles('sign'), W['POSTER']: tiles('poster')},
        71: {W['PORTHOLE']: porthole(), W['BULK']: bulkhead(0), W['BULK2']: bulkhead(1), W['ENGINE']: engine(), W['CREW']: crew(), W['HAZ']: hazard('pod'), W['BRIDGE']: bridge(), W['CARGOBOX']: cargobox()},
        86: {W['HULL']: hullplate(0), W['HULL2']: hullplate(1), W['HULLWIN']: porthole(True), W['SPACE']: stars(), W['PANEL']: stars(True), W['LOCKDOOR']: hazard('door')},
        87: {**v, **e}, 88: {**h, **e},
        89: {**h, **e, W['PARAPET']: parapet(), W['NIGHTSEA']: sea(True), W['SKYLIGHT']: skylight(), W['VFACADE']: facade()},
    }


# ------------------------------------------------------------------ pavimenti e soffitti (HD, 256x256)
def tile_noise(c, amt, blur=0):
    n = rng.normal(0, amt, (256, 256)); 
    if blur: k = np.fft.fftfreq(256); f = np.exp(-(k[:, None] ** 2 + k[None] ** 2) * (blur * 6.28) ** 2 / 2); n = np.real(np.fft.ifft2(np.fft.fft2(n) * f)); n *= amt / max(1e-6, n.std())
    return np.clip(np.array(c, float)[None, None] + n[..., None], 0, 255)


def floors():
    F = {}
    a = tile_noise((26, 48, 20), 9, 5) + rng.normal(0, 7, (256, 256, 1)); F['grass'] = a
    a = tile_noise((104, 94, 78), 7, 3) + rng.normal(0, 15, (256, 256, 1)); F['gravel'] = a
    def planks(c, n=4, gap=(20, 12, 6)):
        a = tile_noise(c, 3); w = 256 // n
        for i in range(n):
            k = rng.uniform(.82, 1.14); y = np.arange(256); g = np.sin(y * .05 + rng.random() * 6 + np.sin(y * .021) * 2) * 6; a[:, i * w:(i + 1) * w] = a[:, i * w:(i + 1) * w] * k + g[:, None, None]; a[:, i * w:i * w + 2] = gap; e = int(rng.integers(0, 256)); a[e:e + 2, i * w:(i + 1) * w] = gap
        return a
    F['dock'] = planks((92, 74, 54)); F['parquet'] = planks((116, 62, 28), 8, (46, 20, 8))
    def checker(c1, c2):
        a = tile_noise(c1, 3, 4); b = tile_noise(c2, 3, 4); m = (np.add.outer(np.arange(256) // 128, np.arange(256) // 128) % 2)[..., None]; a = np.where(m == 0, a, b); a[::128] *= .6; a[:, ::128] *= .6; return a
    F['marble'] = checker((206, 200, 188), (46, 44, 48)); F['kitchen'] = checker((190, 188, 180), (140, 60, 44))
    a = tile_noise((84, 72, 58), 7, 4)
    for y in range(0, 256, 64):
        a[y:y + 3] *= .5
        for x in range(32 * ((y // 64) % 2), 256, 64): a[y:y + 64, x:x + 3] *= .5
    F['flagstone'] = a
    a = tile_noise((112, 20, 28), 4, 2); a[:, :10] = (190, 146, 60); a[:, -10:] = (190, 146, 60); a[:, 14:18] = (190, 146, 60); a[:, -18:-14] = (190, 146, 60); F['carpet_ns'] = a; F['carpet_ew'] = a.transpose(1, 0, 2).copy()
    a = tile_noise((112, 20, 28), 4, 2); yy, xx = np.mgrid[0:256, 0:256]; k = (np.abs((xx % 64) - 32) + np.abs((yy % 64) - 32)); a[(k > 22) & (k < 26)] = (170, 126, 52); F['carpet'] = a
    a = tile_noise((78, 86, 98), 4, 2); a[::128] *= .45; a[:, ::128] *= .45; a[1::128] = np.minimum(255, a[1::128] * 1.5)
    for y in range(8, 256, 16):
        for x in range(8 + (8 if (y // 16) % 2 else 0), 256, 16): a[y:y + 2, x - 3:x + 3] = np.minimum(255, a[y:y + 2, x - 3:x + 3] * 1.45)
    F['deck'] = a
    a = tile_noise((60, 64, 72), 4, 2); a[(yy % 16) < 5] *= .3; a[(xx % 64) < 8] = (96, 102, 112); F['grating'] = a
    a = tile_noise((158, 162, 170), 5, 5); a[::128] *= .55; a[:, ::128] *= .55
    for y in range(10, 256, 128):
        for x in range(10, 256, 27): a[y:y + 5, x:x + 5] = (208, 212, 218); a[y + 4:y + 6, x + 1:x + 6] = (90, 94, 102)
    F['hull'] = a; b = a.copy(); s = ((xx + yy) // 32) % 2 == 0; b[100:156][s[100:156]] = (206, 160, 24); b[100:156][~s[100:156]] = (30, 30, 34); F['hull_line'] = b
    a = tile_noise((96, 92, 88), 8, 6) + rng.normal(0, 6, (256, 256, 1)); F['roof'] = a
    a = tile_noise((206, 198, 180), 3, 6); a[(xx < 8) | (yy < 8)] = (176, 166, 146); a[((xx - 128) ** 2 + (yy - 128) ** 2 < 70 ** 2) & ((xx - 128) ** 2 + (yy - 128) ** 2 > 60 ** 2)] = (186, 152, 82); F['plaster'] = a
    a = tile_noise((70, 34, 14), 3, 3); a[(xx % 128) < 26] = tile_noise((104, 56, 26), 4, 2)[(xx % 128) < 26]; a[(yy % 128) < 26] = tile_noise((112, 62, 30), 4, 2)[(yy % 128) < 26]; F['coffer'] = a
    a = tile_noise((86, 74, 60), 8, 5); F['vaultceil'] = a
    a = np.full((256, 256, 3), (4., 6., 16.)); 
    for _ in range(46): x, y = rng.integers(2, 254, 2); c = rng.integers(90, 255); a[y:y + 2, x:x + 2] = (c, c, min(255, c + 20))
    F['starsky'] = a
    a = tile_noise((92, 98, 108), 3, 5); a[(yy % 128) < 6] *= .5; a[(xx % 128) < 6] *= .5; a[((yy % 128) > 54) & ((yy % 128) < 74) & ((xx % 128) > 20) & ((xx % 128) < 108)] = (190, 206, 214); F['deckceil'] = a
    a = tile_noise((62, 58, 52), 9, 4) + rng.normal(0, 14, (256, 256, 1))
    for _ in range(160): x, y = rng.integers(4, 250, 2); r = rng.integers(2, 6); v = rng.integers(50, 120); a[(xx - x) ** 2 + (yy - y) ** 2 < r * r] = (v, v * .95, v * .88)
    F['ballast'] = a
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for x in range(0, 256, 64): d.rectangle([x + 12, 26, x + 38, 230], fill=(58, 42, 30)); d.rectangle([x + 12, 26, x + 38, 30], fill=(88, 66, 48))
    for y0 in (62, 180):
        d.rectangle([0, y0, 256, y0 + 14], fill=(86, 90, 98)); d.rectangle([0, y0 + 2, 256, y0 + 6], fill=(190, 196, 204)); d.rectangle([0, y0 + 14, 256, y0 + 18], fill=(26, 24, 24))
        for x in range(0, 256, 64): d.rectangle([x + 18, y0 - 4, x + 32, y0 - 1], fill=(110, 70, 44)); d.rectangle([x + 18, y0 + 18, x + 32, y0 + 21], fill=(110, 70, 44))
    F['rails'] = np.asarray(im, float)
    a = tile_noise((120, 114, 104), 6, 3); a[(xx % 64) < 2] *= .6; a[(yy % 64) < 2] *= .6; F['platform'] = a
    b = a.copy(); b[200:236] = (196, 160, 30); q = ((xx % 16) - 8) ** 2 + ((yy % 16) - 8) ** 2 < 14; m = np.zeros((256, 256), bool); m[200:236] = q[200:236]; b[m] = (236, 206, 90); F['platform_edge'] = b
    return F


def puddle(seed):
    """pozzanghera: bordo irregolare, acqua scura che riflette la luce"""
    r = np.random.default_rng(seed); yy, xx = np.mgrid[0:256, 0:256]; f = np.zeros((256, 256))
    for _ in range(9): x, y = r.normal(128, 34, 2); s = r.uniform(20, 42); f += np.exp(-(((xx - x) / s) ** 2 + ((yy - y) / (s * .8)) ** 2))
    f -= np.clip((np.maximum(abs(xx - 128), abs(yy - 128)) - 96) / 30, 0, 9); a = np.clip((f - .55) * 7, 0, 1); rim = np.exp(-((f - .66) / .07) ** 2)
    w = np.sin(xx * .045 + np.sin(yy * .06 + seed) * 1.8 + seed); c = np.stack([14 + 34 * (w > .82) + rim * 60, 20 + 42 * (w > .82) + rim * 66, 28 + 50 * (w > .82) + rim * 70], -1)
    return Image.fromarray(np.dstack([np.clip(c, 0, 255), a * (150 + 50 * rim)]).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(.8))


def save_all(sheet=None):
    pal = np.array(palette()); pal = (pal * 255 if pal.max() <= 1 else pal).astype(np.uint8)
    prev = []
    for lv, walls in level_walls().items():
        dst = os.path.join(OUT, 'maps', f'map_{lv}_walls'); os.makedirs(dst, exist_ok=True)
        for f in os.listdir(dst): os.remove(os.path.join(dst, f))
        for code, im in walls.items():
            s = np.asarray(im.resize((64, 64), Image.LANCZOS), float) / 255
            for k, dim in ((0, 1.0), (1, .80)):       # due facce: una un po' in ombra, come nel gioco
                idx = quantize(np.clip(s * dim, 0, 1), np.ones((64, 64)), dither=2.2)
                with open(os.path.join(dst, f'page_{(code - 1) * 2 + k}.raw'), 'wb') as fh: fh.write(idx.T.astype(np.uint8).tobytes())
                if k == 0: prev.append((f'{lv}:{code}', Image.fromarray(pal[idx])))
        if lv == 71:      # pagine degli oblo': il motore ci fa scorrere le stelle
            c = W['PORTHOLE']
            with open(os.path.join(OUT, 'maps', 'map_71_stars.txt'), 'w') as fh: fh.write(f'{(c - 1) * 2} {(c - 1) * 2 + 1}\n')
    for n, a in floors().items():
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA'); im.save(os.path.join(OUT, 'hd', f'fl_{n}.png'), optimize=True); prev.append((n, im.convert('RGB')))
    for k, n in ((3, 'metro_water'), (8, 'puddle2'), (14, 'puddle3')): puddle(k).save(os.path.join(OUT, 'hd', n + '.png'), optimize=True)
    if sheet:
        n = 14; sh = Image.new('RGB', (n * 104, (len(prev) + n - 1) // n * 118), (30, 30, 30)); d = ImageDraw.Draw(sh)
        for i, (nm, im) in enumerate(prev): sh.paste(im.resize((100, 100), Image.NEAREST if im.width < 100 else Image.LANCZOS), (i % n * 104, i // n * 118)); d.text((i % n * 104, i // n * 118 + 102), nm, fill=(255, 255, 0))
        sh.save(sheet)
    print('TEXTURE OK')


if __name__ == '__main__':
    save_all(sys.argv[sys.argv.index('--sheet') + 1] if '--sheet' in sys.argv else None)
