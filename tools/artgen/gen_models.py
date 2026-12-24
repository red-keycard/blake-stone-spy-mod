"""Modelli 3D semplici (pistola e coltello) renderizzati come sprite pixel art."""
import math
import os
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf_render import (Shape, render, rot_x, rot_y, rot_z, sd_capsule, sd_cyl_z, sd_round_box,
                        sd_tapered_capsule)
import gen_weapons as gw

OUT = gw.OUT

METAL = (64, 66, 74)
METAL_L = (84, 86, 96)
POLY = (36, 36, 40)
GLOVE = (196, 104, 22)
GLOVE_D = (170, 86, 14)
STEEL = (175, 182, 192)
SIGHT = (240, 240, 210)


def box(b, r):
    return lambda p: sd_round_box(p, b, r)


def cap(a, b, r):
    return lambda p: sd_capsule(p, a, b, r)


def to_sprite(rgb, alpha, name, threshold=0.45, flash=None):
    h, w, _ = rgb.shape
    cv = gw.Canvas(w, h)
    # palette del gioco: colori arbitrari -> chiavi temporanee
    for y in range(h):
        for x in range(w):
            if alpha[y, x] >= threshold:
                c = tuple(int(v * 255) for v in rgb[y, x])
                key = f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}"
                gw.C[key] = c
                cv.px[y][x] = key
    if flash:
        flash(cv)
    cv.outline()
    cv.save(name)
    return cv


# =============================================================================
# Pistola silenziata con due mani guantate
# =============================================================================

def pistol_scene(slide_back=0.0):
    sb = slide_back
    s = []
    # carrello
    s.append(Shape(box((1.2, 1.45, 9), 0.25), METAL, 0.55, 30, pos=(0, 0, 9 - sb)))
    s.append(Shape(box((0.5, 0.55, 1.7), 0.05), METAL, pos=(1.25, 0.45, 5.5 - sb), subtract=True))   # finestra di espulsione
    for k in range(4):
        for side in (-1, 1):
            s.append(Shape(box((0.12, 1.1, 0.12), 0.02), METAL, pos=(side * 1.25, 0, 0.7 + k * 0.55 - sb), subtract=True))
    # mire con puntini luminosi
    s.append(Shape(box((0.22, 0.35, 0.3), 0.05), METAL, pos=(0, 1.75, 17 - sb)))
    for side in (-1, 1):
        s.append(Shape(box((0.32, 0.38, 0.3), 0.05), METAL, pos=(side * 0.65, 1.75, 0.6 - sb)))
        s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.16, SIGHT, 0.0, pos=(side * 0.65, 1.95, 0.25 - sb)))
    # silenziatore
    s.append(Shape(lambda p: sd_cyl_z(p, 1.55, 18.0, 33.0), METAL_L, 0.5, 25, pos=(0, -0.25, 0)))
    s.append(Shape(lambda p: sd_cyl_z(p, 1.62, 18.0, 18.6), METAL, 0.4, pos=(0, -0.25, 0)))
    # fusto e impugnatura in polimero
    s.append(Shape(box((1.1, 0.9, 6.5), 0.2), POLY, 0.15, pos=(0, -2.2, 6.5)))
    s.append(Shape(box((1.15, 4.0, 2.2), 0.5), POLY, 0.15, pos=(0, -6.0, 1.0), rot=rot_x(-0.25)))
    # ponticello del grilletto
    s.append(Shape(cap((0, 0, 0), (0, -1.6, 0.8), 0.28), POLY, pos=(0, -3.0, 6.2)))
    s.append(Shape(cap((0, -1.6, 0.8), (0, -1.8, -1.8), 0.28), POLY, pos=(0, -3.0, 6.2)))
    # mano destra (dorso verso la telecamera) che stringe l'impugnatura
    R = rot_x(-0.25)
    s.append(Shape(box((2.0, 3.3, 2.3), 1.1), GLOVE, 0.12, 8, pos=(0.5, -6.4, 0.4), rot=R))
    for i, y in enumerate((-3.7, -5.1, -6.5, -7.9)):
        s.append(Shape(cap((-2.1, 0, 0), (2.3, 0, 0), 0.78), GLOVE_D, 0.12, 8, pos=(0, y, 3.3 - i * 0.3)))
    # mano sinistra di supporto, pollice lungo il fusto
    s.append(Shape(box((1.8, 2.9, 2.2), 1.1), GLOVE_D, 0.12, 8, pos=(-1.8, -7.0, 1.8), rot=R))
    s.append(Shape(cap((0, 0, 0), (0.1, 0.4, 5.0), 0.68), GLOVE, 0.12, 8, pos=(-1.7, -2.9, 0.2)))
    s.append(Shape(cap((0, 0, 0), (-0.2, 0.9, 4.0), 0.7), GLOVE, 0.12, 8, pos=(1.8, -3.2, -0.6)))
    # polsi che escono dal fondo dello schermo
    s.append(Shape(cap((0, 0, 0), (1.5, -7.0, -6.0), 2.3), GLOVE, 0.1, 8, pos=(0.8, -8.0, -1.0)))
    s.append(Shape(cap((0, 0, 0), (-2.5, -7.0, -5.0), 2.1), GLOVE_D, 0.1, 8, pos=(-2.0, -8.5, 0.0)))
    return s


def pistol_frames():
    W, H = 48, 48
    cam = (0.0, 4.4, -15.5)
    look = (0.0, -1.4, 8.0)
    frames = [(0.0, 0.0, 0), (1.2, 0.08, 2), (0.6, 0.05, 1), (0.2, 0.02, 0), (0.0, 0.0, 0)]
    for i, (back, kick, flash) in enumerate(frames):
        shapes = pistol_scene(back)
        # rinculo: la canna si alza
        R = rot_x(-kick)
        for sh in shapes:
            sh.pos = sh.pos @ R.T
            sh.rot = R @ sh.rot
        rgb, a = render(shapes, W, H, cam, look, fov_deg=40)

        def add_flash(cv, strength=flash):
            if not strength:
                return
            # bocca del silenziatore: punto piu' alto non trasparente
            top = min((y, x) for y in range(H) for x in range(W) if cv.px[y][x] is not None)
            y0, x0 = top
            pts = [(0, -1, "fw"), (-1, -1, "fy"), (1, -1, "fy"), (0, -2, "fy"),
                   (-1, -2, "sm"), (1, -2, "sm"), (0, -3, "sm"), (-2, -1, "sm"), (2, -1, "sm")]
            for dx, dy, c in pts[: 3 + strength * 3]:
                cv.set(x0 + dx, y0 + dy + 1, c)

        to_sprite(rgb, a, f"pistol_{i}", flash=add_flash)


# =============================================================================
# Coltello da combattimento in pugno
# =============================================================================

def knife_scene():
    s = []
    # lama (lungo +y), appiattita: capsula rastremata schiacciata in x
    blade = lambda p: sd_tapered_capsule(p * np.array([3.2, 1, 1]), (0, 0, 0), (0, 11, 0), 1.6, 0.08) / 3.2
    s.append(Shape(blade, STEEL, 0.9, 40, pos=(0, 1.2, 0)))
    s.append(Shape(box((0.08, 6.0, 0.25), 0.02), (90, 96, 108), pos=(0.3, 5.0, 0.0), subtract=False))
    # guardia e manico
    s.append(Shape(box((0.5, 0.35, 1.9), 0.15), POLY, 0.3, pos=(0, 0.6, 0)))
    s.append(Shape(lambda p: sd_capsule(p, (0, 0, 0), (0, -5, 0), 0.9), POLY, 0.1, pos=(0, 0.2, 0)))
    # pugno: palmo + quattro dita avvolte + pollice
    s.append(Shape(box((1.7, 2.6, 1.6), 1.0), GLOVE, 0.12, 8, pos=(0.6, -2.4, -0.7)))
    for i in range(4):
        s.append(Shape(cap((-1.4, 0, 0.0), (1.9, 0, 0.0), 0.72), GLOVE_D, 0.12, 8, pos=(0.2, -0.6 - i * 1.25, 0.9)))
    s.append(Shape(cap((0, 0, 0), (-0.9, 1.2, 0.6), 0.65), GLOVE, 0.12, 8, pos=(-1.3, -0.6, -0.4)))
    return s


def knife_frames():
    W, H = 60, 48
    cam = (0, 0, -24)
    # (spostamento x, y, rotazione z, rotazione y, nome)
    poses = [
        (5.5, -5.5, 0.45, -0.5, "knife_idle"),
        (7.5, -2.0, -0.55, -0.4, "knife_wind"),
        (0.5, -3.5, 1.35, 0.3, "knife_slash1"),
        (-5.5, -6.5, 1.95, 0.6, "knife_slash2"),
    ]
    for x, y, rz, ry, name in poses:
        shapes = knife_scene()
        R = rot_z(rz) @ rot_y(ry)
        for sh in shapes:
            sh.pos = sh.pos @ R.T + np.array([x, y, 0])
            sh.rot = R @ sh.rot
        # avambraccio: dal palmo verso un punto fisso fuori dallo schermo in basso
        palm = np.array([0.6, -2.4, -0.7]) @ R.T + np.array([x, y, 0])
        anchor = np.array([x * 0.4 + 7.0, -26.0, -2.0])
        shapes.append(Shape(cap((0, 0, 0), tuple(anchor - palm), 2.1), GLOVE, 0.1, 8, pos=tuple(palm)))
        rgb, a = render(shapes, W, H, cam, (0, 0, 0), fov_deg=42)

        def streak(cv, name=name):
            if name == "knife_slash1":
                gw.streak(cv, 30, 32, 20, math.radians(-160), math.radians(-25))
            elif name == "knife_slash2":
                gw.streak(cv, 30, 26, 22, math.radians(-175), math.radians(-55))

        to_sprite(rgb, a, name, flash=streak)


# =============================================================================
# Balestra
# =============================================================================
WOOD = (132, 84, 42)
WOOD_D = (104, 64, 30)
STRING = (205, 200, 172)
FLETCH = (190, 40, 30)


CHROME = (150, 156, 170)
CYAN = (60, 230, 255)
CYAN_D = (20, 150, 190)


def crossbow_scene(loaded):
    """Balestra a impulsi: corpo nero, binario cromato, bracci con energia ciano."""
    s = []
    # corpo principale (polimero nero) e binario cromato superiore
    s.append(Shape(box((1.0, 0.9, 8.5), 0.25), POLY, 0.25, 14, pos=(0, -0.6, 6.0)))
    s.append(Shape(box((0.45, 0.22, 8.8), 0.06), CHROME, 0.8, 40, pos=(0, 0.42, 6.5)))
    s.append(Shape(box((0.14, 0.2, 8.6), 0.02), CHROME, pos=(0, 0.6, 6.5), subtract=True))   # guida del dardo
    # fianchi con luci di stato
    for side in (-1, 1):
        s.append(Shape(box((0.08, 0.12, 2.5), 0.03), CYAN, 0.0, pos=(side * 1.02, -0.4, 6.0), emissive=True))
    # testa con emettitore
    s.append(Shape(box((1.3, 0.8, 0.7), 0.25), POLY, 0.3, pos=(0, -0.3, 14.6)))
    s.append(Shape(lambda p: sd_cyl_z(p, 0.45, 15.2, 15.6), CYAN, 0.0, pos=(0, -0.3, 0), emissive=True))
    bend = 1.6 if loaded else 0.5
    tips = []
    for side in (-1, 1):
        a = (side * 1.0, 0.1, 14.6)
        b = (side * 6.0, 0.1, 14.6 - bend * 0.4)
        c = (side * 11.0, 0.1, 14.6 - bend)
        s.append(Shape(lambda p, a=a, b=b: sd_tapered_capsule(p, a, b, 0.55, 0.42), POLY, 0.45, 25))
        s.append(Shape(lambda p, b=b, c=c: sd_tapered_capsule(p, b, c, 0.42, 0.3), POLY, 0.45, 25))
        # striscia di energia sui bracci
        s.append(Shape(cap((a[0], 0.45, a[2]), (c[0] * 0.92, 0.42, c[2]), 0.12), CYAN, 0.0, emissive=True))
        s.append(Shape(lambda p, c=c: np.linalg.norm(p - np.array(c), axis=-1) - 0.42, CHROME, 0.9, 40))   # puleggia
        tips.append(c)
    if loaded:
        nut = (0, 0.6, 3.6)
        for t in tips:
            s.append(Shape(cap(t, nut, 0.1), CYAN, 0.0, emissive=True))                     # corda di energia
        s.append(Shape(cap((0, 0.7, 3.9), (0, 0.7, 16.0), 0.15), CHROME, 0.8, 40))           # dardo
        s.append(Shape(lambda p: sd_tapered_capsule(p, (0, 0.7, 16.0), (0, 0.7, 17.6), 0.34, 0.02), CYAN, 0.0, emissive=True))
        for side in (-1, 1):
            s.append(Shape(box((0.03, 0.28, 0.7), 0.01), CYAN_D, 0.05, pos=(side * 0.2, 0.85, 5.0), emissive=True))
    else:
        s.append(Shape(cap(tips[0], tips[1], 0.07), CYAN_D, 0.0, emissive=True))
    s.append(Shape(box((0.7, 0.45, 0.6), 0.1), CHROME, 0.6, pos=(0, 0.35, 3.4)))             # meccanismo
    # mani
    s.append(Shape(box((1.7, 1.7, 1.9), 1.0), GLOVE, 0.12, 8, pos=(0.7, -2.2, 1.0)))
    for i in range(3):
        s.append(Shape(cap((-1.2, 0, 0), (1.6, 0, 0), 0.62), GLOVE_D, 0.12, 8, pos=(0.3, -1.7 - i * 1.0, 2.6)))
    s.append(Shape(box((1.6, 1.1, 1.8), 0.9), GLOVE_D, 0.12, 8, pos=(-0.4, -1.8, 8.5)))
    s.append(Shape(cap((0, 0, 0), (5.0, -14.0, -9.0), 2.0), GLOVE, 0.1, 8, pos=(1.0, -2.5, 0.5)))
    s.append(Shape(cap((0, 0, 0), (-6.0, -12.0, -10.0), 1.9), GLOVE_D, 0.1, 8, pos=(-0.6, -2.0, 8.0)))
    return s


# =============================================================================
# Granata a mano (sfera al plasma)
# =============================================================================

def grenade_scene(held=True, arm=0.0):
    s = []
    if held:
        s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 2.0, POLY, 0.5, 30, pos=(0, 1.6, 0)))
        s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.75, -0.18, 0.18), CYAN, 0.0, pos=(0, 1.4, 0), emissive=True))
        s.append(Shape(box((0.5, 0.35, 0.5), 0.1), CHROME, 0.8, pos=(0, 3.2, 0)))
        s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.3, (255, 90, 60), 0.0, pos=(0.0, 3.6, -0.3), emissive=True))
    # mano a coppa sotto la granata
    s.append(Shape(box((1.8, 1.0, 1.6), 0.9), GLOVE, 0.12, 8, pos=(0.2, -0.4, 0.2)))
    for i in range(4):
        s.append(Shape(cap((0, 0, 0), (0, 1.4, -0.6), 0.5), GLOVE_D, 0.12, 8, pos=(-1.4 + i * 0.95, 0.2, 1.3)))
    s.append(Shape(cap((0, 0, 0), (-0.6, 1.6, 0.4), 0.55), GLOVE, 0.12, 8, pos=(-1.9, -0.2, -0.3)))
    return s


def grenade_frames():
    W, H = 50, 46
    cam = (0, 0, -22)
    for name, held, x, y, rz in (("grenade_idle", True, 2.5, -3.5, 0.1),
                                 ("grenade_throw", True, 0.5, -0.5, -0.25),
                                 ("grenade_empty", False, 0.0, -3.0, -0.5)):
        shapes = grenade_scene(held)
        R = rot_z(rz)
        for sh in shapes:
            sh.pos = sh.pos @ R.T + np.array([x, y, 0])
            sh.rot = R @ sh.rot
        palm = np.array([0.2, -0.4, 0.2]) @ R.T + np.array([x, y, 0])
        anchor = np.array([x * 0.4 + 4.0, -22.0, 6.0])
        shapes.append(Shape(cap((0, 0, 0), tuple(anchor - palm), 1.8), GLOVE, 0.1, 8, pos=tuple(palm)))
        rgb, a = render(shapes, W, H, cam, (0, 0, 0), fov_deg=42)
        to_sprite(rgb, a, name)


def crossbow_frames():
    W, H = 76, 46
    cam = (0.0, 6.5, -1.0)
    look = (0.0, -0.8, 12.0)
    for loaded, name in ((True, "crossbow_loaded"), (False, "crossbow_fired")):
        rgb, a = render(crossbow_scene(loaded), W, H, cam, look, fov_deg=66)
        to_sprite(rgb, a, name)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    pistol_frames()
    knife_frames()
    crossbow_frames()
    grenade_frames()
