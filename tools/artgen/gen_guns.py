"""Armi del gioco ridisegnate in 3D (stile della pistola silenziata).

  sfp_0..4    Slow Fire Protector      (wp_pistol)
  rifle_0..4  Rapid Assault Weapon     (wp_burst_rifle)
  ion_0..4    Dual Neutron Disruptor   (wp_ion_cannon)
  pdu_0..4    Plasma Discharge Unit    (wp_grenade, il "bazooka")

Fotogrammi: 0 pronto, 1 carica, 2 sparo (lampo + rinculo), 3 ritorno, 4 quasi a riposo.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import math
import sys

import numpy as np

sys.argv = ['x', paths.GFX, paths.VGAPAL]
import gen_models as gm
from sdf_render import Shape, render, rot_x, rot_y, rot_z, sd_round_box, sd_capsule, sd_cyl_z

GLOVE, GLOVE_D = gm.GLOVE, gm.GLOVE_D
POLY, METAL, METAL_L, STEEL = gm.POLY, gm.METAL, gm.METAL_L, gm.STEEL
TEAL, TEAL_D, ORANGE, RED = (60, 170, 175), (30, 110, 118), (210, 120, 40), (190, 40, 36)
CYAN, WHITE_HOT, YELLOW = (90, 235, 255), (255, 255, 230), (255, 220, 90)


def box(b, r):
    return lambda p: sd_round_box(p, b, r)


def cap(a, b, r):
    return lambda p: sd_capsule(p, a, b, r)


def cyl(r, z0, z1):
    return lambda p: sd_cyl_z(p, r, z0, z1)


def sphere(r):
    return lambda p: np.linalg.norm(p, axis=-1) - r


def right_hand(s, grip_pos, tilt=-0.25):
    """Mano destra guantata sull'impugnatura e polso verso il basso a destra."""
    R = rot_x(tilt)
    gx, gy, gz = grip_pos
    s.append(Shape(box((2.0, 3.2, 2.3), 1.1), GLOVE, 0.12, 8, pos=(gx + 0.5, gy - 0.4, gz - 0.5), rot=R))
    for i, y in enumerate((2.3, 0.9, -0.5, -1.9)):
        s.append(Shape(cap((-2.1, 0, 0), (2.3, 0, 0), 0.78), GLOVE_D, 0.12, 8, pos=(gx, gy + y, gz + 2.3 - i * 0.3)))
    s.append(Shape(cap((0, 0, 0), (2.5, -9.0, -7.0), 2.4), GLOVE, 0.1, 8, pos=(gx + 0.8, gy - 2.0, gz - 1.5)))


def left_hand(s, pos, wrist_dir=(-3.0, -9.0, -6.0)):
    """Mano sinistra sotto l'arma, sul calcio anteriore."""
    x, y, z = pos
    s.append(Shape(box((2.0, 1.6, 2.6), 1.0), GLOVE_D, 0.12, 8, pos=(x, y, z)))
    for i in range(4):
        s.append(Shape(cap((-2.4, 0, 0), (2.4, 0, 0), 0.7), GLOVE, 0.12, 8, pos=(x + 0.3, y + 1.5, z - 1.6 + i * 1.05)))
    s.append(Shape(cap((0, 0, 0), wrist_dir, 2.2), GLOVE_D, 0.1, 8, pos=(x - 0.5, y - 1.0, z - 1.0)))


def flash_shapes(s, points, size, color=WHITE_HOT, glow=YELLOW):
    for (x, y, z) in points:
        s.append(Shape(sphere(size), color, emissive=True, pos=(x, y, z)))
        for k in range(6):
            a = k * math.pi / 3
            s.append(Shape(cap((0, 0, 0), (math.cos(a) * size * 1.8, math.sin(a) * size * 1.8, size * 0.8), size * 0.35),
                           glow, emissive=True, pos=(x, y, z)))


# -----------------------------------------------------------------------------
# Slow Fire Protector: pistola pesante a energia
# -----------------------------------------------------------------------------
def sfp_scene(fire):
    s = []
    s.append(Shape(box((1.5, 1.7, 8.0), 0.5), TEAL, 0.5, 30, pos=(0, 0, 8.0)))
    s.append(Shape(box((1.65, 0.45, 7.0), 0.2), RED, 0.4, 20, pos=(0, 0.9, 8.5)))
    s.append(Shape(cyl(1.1, 15.0, 19.5), METAL_L, 0.6, 40, pos=(0, -0.2, 0)))
    s.append(Shape(cyl(0.6, 19.0, 19.7), (20, 20, 24), 0.2, pos=(0, -0.2, 0)))
    for z in (10.5, 12.0, 13.5):
        s.append(Shape(cyl(1.95, z, z + 0.4), METAL, 0.5, 30, pos=(0, -0.1, 0)))
    s.append(Shape(cyl(0.9, 2.0, 6.0), CYAN, emissive=True, pos=(0, -1.6, 0)))      # cella di energia
    s.append(Shape(box((0.25, 0.4, 0.3), 0.05), METAL, pos=(0, 2.0, 15.5)))
    for side in (-1, 1):
        s.append(Shape(box((0.3, 0.4, 0.3), 0.05), METAL, pos=(side * 0.7, 2.0, 0.8)))
    s.append(Shape(box((1.15, 4.0, 2.2), 0.5), POLY, 0.15, pos=(0, -5.4, 1.2), rot=rot_x(-0.25)))
    right_hand(s, (0, -5.6, 1.2))
    s.append(Shape(box((1.8, 2.9, 2.2), 1.1), GLOVE_D, 0.12, 8, pos=(-1.8, -6.6, 2.2), rot=rot_x(-0.25)))
    s.append(Shape(cap((0, 0, 0), (-2.5, -7.0, -5.0), 2.1), GLOVE_D, 0.1, 8, pos=(-2.0, -8.5, 0.5)))
    if fire:
        flash_shapes(s, [(0, -0.2, 20.5)], 0.9 * fire, WHITE_HOT, CYAN)
    return s


# -----------------------------------------------------------------------------
# Rapid Assault Weapon: fucile d'assalto a raffica
# -----------------------------------------------------------------------------
def rifle_scene(fire):
    s = []
    # castello e copricanna ventilato
    s.append(Shape(box((1.7, 1.9, 7.5), 0.4), TEAL_D, 0.5, 30, pos=(0, 0, 4.5)))
    s.append(Shape(box((1.75, 0.35, 7.0), 0.1), ORANGE, 0.5, 30, pos=(0, -0.6, 4.5)))
    s.append(Shape(box((1.45, 1.5, 6.5), 0.4), METAL, 0.55, 30, pos=(0, 0.1, 17.0)))
    for k in range(5):
        for side in (-1, 1):
            s.append(Shape(box((0.4, 0.5, 0.45), 0.05), METAL, pos=(side * 1.45, 0.3, 12.5 + k * 1.8), subtract=True))
    s.append(Shape(cyl(0.55, 23.0, 30.0), STEEL, 0.7, 50, pos=(0, 0.2, 0)))
    s.append(Shape(cyl(0.95, 28.5, 31.0), METAL_L, 0.6, 40, pos=(0, 0.2, 0)))           # spegnifiamma
    # binario e mirino olografico
    s.append(Shape(box((0.7, 0.25, 9.0), 0.05), METAL, 0.4, pos=(0, 2.1, 6.0)))
    s.append(Shape(box((1.25, 1.3, 1.1), 0.25), POLY, 0.3, pos=(0, 3.3, 3.5)))
    s.append(Shape(box((0.85, 0.85, 0.15), 0.05), (70, 120, 150), 0.9, 80, pos=(0, 3.45, 2.4)))
    s.append(Shape(sphere(0.17), (255, 50, 40), emissive=True, pos=(0, 3.45, 2.3)))
    s.append(Shape(box((0.3, 0.6, 0.3), 0.05), METAL, pos=(0, 2.6, 21.0)))
    # caricatore e impugnatura
    s.append(Shape(box((1.0, 3.6, 1.7), 0.3), POLY, 0.2, pos=(0, -4.2, 8.0), rot=rot_x(0.2)))
    s.append(Shape(box((1.1, 3.8, 2.0), 0.5), POLY, 0.15, pos=(0, -4.4, 0.5), rot=rot_x(-0.3)))
    # calcio verso la spalla (esce in basso)
    s.append(Shape(box((1.4, 1.6, 5.0), 0.4), TEAL_D, 0.4, pos=(0, -0.8, -5.0)))
    right_hand(s, (0, -4.6, 0.6), -0.3)
    left_hand(s, (0.0, -2.4, 15.0))
    if fire:
        flash_shapes(s, [(0, 0.2, 31.8)], 1.5 * fire)
    return s


# -----------------------------------------------------------------------------
# Dual Neutron Disruptor: due canne a energia con bobine luminose
# -----------------------------------------------------------------------------
def ion_scene(fire):
    s = []
    s.append(Shape(box((2.8, 1.9, 6.0), 0.6), TEAL, 0.5, 30, pos=(0, 0, 5.0)))
    s.append(Shape(box((3.5, 0.4, 6.0), 0.1), (40, 40, 48), 0.4, pos=(0, 1.2, 4.5)))
    for side in (-1, 1):
        x = side * 2.0
        s.append(Shape(cyl(1.0, 9.0, 27.0), METAL, 0.6, 40, pos=(x, 0.3, 0)))
        s.append(Shape(cyl(0.55, 26.5, 27.6), (20, 30, 40), 0.3, pos=(x, 0.3, 0)))
        for k in range(5):
            z = 11.0 + k * 3.2
            s.append(Shape(cyl(1.45, z, z + 0.9), CYAN, emissive=True, pos=(x, 0.3, 0)))
            s.append(Shape(cyl(1.55, z + 0.9, z + 1.4), METAL_L, 0.5, 30, pos=(x, 0.3, 0)))
    s.append(Shape(box((1.2, 1.2, 2.5), 0.3), (40, 40, 48), 0.3, pos=(0, 2.4, 2.0)))
    s.append(Shape(sphere(0.25), (60, 255, 120), emissive=True, pos=(0, 2.5, 0.8)))
    s.append(Shape(box((1.2, 3.8, 2.0), 0.5), POLY, 0.15, pos=(0, -4.6, 1.0), rot=rot_x(-0.3)))
    right_hand(s, (0, -4.8, 1.0), -0.3)
    left_hand(s, (0.0, -2.6, 12.0))
    if fire:
        flash_shapes(s, [(-2.0, 0.3, 28.2), (2.0, 0.3, 28.2)], 1.1 * fire, WHITE_HOT, CYAN)
    return s


# -----------------------------------------------------------------------------
# Plasma Discharge Unit: lanciarazzi al plasma ("bazooka")
# -----------------------------------------------------------------------------
def pdu_scene(fire):
    s = []
    s.append(Shape(cyl(3.0, -6.0, 26.0), TEAL_D, 0.5, 30, pos=(0, 1.2, 0)))
    s.append(Shape(cyl(2.3, -6.5, 26.5), (14, 14, 18), 0.2, pos=(0, 1.2, 0)))           # interno del tubo
    s.append(Shape(cyl(3.4, 23.0, 26.5), METAL_L, 0.6, 40, pos=(0, 1.2, 0)))            # bocca rinforzata
    s.append(Shape(cyl(3.4, -6.5, -3.5), METAL_L, 0.6, 40, pos=(0, 1.2, 0)))            # anello posteriore
    for z in (4.0, 12.0):
        s.append(Shape(cyl(3.15, z, z + 1.2), RED, 0.4, 20, pos=(0, 1.2, 0)))
    s.append(Shape(cyl(2.25, -6.6, -6.3), (40, 20, 18), 0.2, pos=(0, 1.2, 0)))  # fondo del tubo
    s.append(Shape(cyl(1.0, -6.7, -6.4), (200, 70, 40), emissive=True, pos=(0, 1.2, 0)))  # spia del plasma
    # ottica laterale e impugnature
    s.append(Shape(box((0.9, 1.0, 3.0), 0.3), POLY, 0.3, pos=(-3.8, 3.4, 4.0)))
    s.append(Shape(cyl(0.55, 1.0, 1.2), (70, 120, 150), 0.9, 80, pos=(-3.8, 3.4, 0)))
    s.append(Shape(box((1.1, 3.6, 2.0), 0.5), POLY, 0.15, pos=(0, -4.2, 3.0), rot=rot_x(-0.3)))
    s.append(Shape(box((1.0, 3.0, 1.8), 0.5), POLY, 0.15, pos=(0, -3.8, 13.0), rot=rot_x(-0.2)))
    right_hand(s, (0, -4.6, 3.0), -0.3)
    left_hand(s, (0.0, -3.4, 13.5))
    if fire:
        flash_shapes(s, [(0, 1.2, 27.5)], 2.2 * fire, (255, 240, 200), (255, 120, 40))
        s.append(Shape(sphere(2.4 * fire), (255, 160, 90), emissive=True, pos=(0, 1.2, -7.5)))   # vampata dietro
    return s


ONLY0 = False


def frames(name, scene_fn, W, H, cam, look, fov):
    plan = [(0.0, 0.0, 0.0), (0.02, 0.3, 0.0), (0.10, 1.4, 1.0), (0.05, 0.6, 0.0), (0.015, 0.15, 0.0)]
    for i, (kick, back, fire) in enumerate(plan[:1] if ONLY0 else plan):
        shapes = scene_fn(fire)
        R = rot_x(-kick)
        for sh in shapes:
            sh.pos = sh.pos @ R.T - np.array([0, 0, back])
            sh.rot = R @ sh.rot
        rgb, a = render(shapes, W, H, cam, look, fov_deg=fov)
        gm.to_sprite(rgb, a, f'{name}_{i}')
        print(name, i)


import os
ONLY0 = os.environ.get('ONLY0') is not None
if not os.environ.get('SHOP_GUNS'):
  frames('sfp', sfp_scene, 56, 56, (0.0, 14.0, -26.0), (0.0, -2.5, 9.0), 22)
  frames('rifle', rifle_scene, 104, 80, (0.0, 20.0, -34.0), (0.0, -4.0, 11.0), 24)
  frames('ion', ion_scene, 104, 80, (0.0, 20.0, -34.0), (0.0, -4.5, 11.0), 26)
  frames('pdu', pdu_scene, 110, 84, (0.0, 24.0, -36.0), (0.0, -3.5, 10.0), 28)


# -----------------------------------------------------------------------------
# Armi del negozio: fucile a impulsi e fucile a rotaia
# -----------------------------------------------------------------------------
def shotgun_scene(fire, pump=0.0):
    s = []
    s.append(Shape(box((2.4, 1.6, 5.0), 0.5), (70, 74, 84), 0.5, 30, pos=(0, 0, 5.0)))
    s.append(Shape(box((2.45, 0.35, 5.5), 0.1), ORANGE, 0.5, 30, pos=(0, 0.9, 4.0)))
    for side in (-1, 1):
        s.append(Shape(cyl(0.95, 8.0, 25.0), METAL, 0.6, 40, pos=(side * 1.1, 0.4, 0)))
        s.append(Shape(cyl(0.6, 24.5, 25.3), (16, 16, 20), 0.2, pos=(side * 1.1, 0.4, 0)))
        for z in (12.0, 16.0, 20.0):
            s.append(Shape(box((0.25, 0.35, 0.9), 0.05), (255, 140, 40), emissive=True, pos=(side * 2.05, 0.4, z)))
    s.append(Shape(box((2.0, 1.4, 3.5), 0.5), POLY, 0.2, pos=(0, -1.6, 14.0 - pump)))      # pompa
    s.append(Shape(box((0.25, 0.4, 0.3), 0.05), METAL, pos=(0, 1.6, 23.0)))
    s.append(Shape(box((1.2, 3.8, 2.0), 0.5), POLY, 0.15, pos=(0, -4.4, 0.5), rot=rot_x(-0.3)))
    right_hand(s, (0, -4.6, 0.6), -0.3)
    left_hand(s, (0.0, -3.0, 14.0 - pump))
    if fire:
        flash_shapes(s, [(-1.1, 0.4, 26.0), (1.1, 0.4, 26.0)], 1.5, WHITE_HOT, (255, 140, 40))
    return s


def rail_scene(fire, charge=0.0):
    s = []
    glow = tuple(int(40 + (v - 40) * (0.4 + 0.6 * charge)) for v in CYAN)
    s.append(Shape(box((1.6, 1.6, 5.0), 0.4), (50, 54, 64), 0.5, 30, pos=(0, 0, 4.5)))
    for side in (-1, 1):
        s.append(Shape(box((0.35, 0.5, 11.0), 0.1), STEEL, 0.7, 50, pos=(side * 1.2, 0.5, 19.0)))
    s.append(Shape(cyl(0.45, 8.0, 30.0), glow, emissive=True, pos=(0, 0.5, 0)))
    for z in (10.0, 15.0, 20.0, 25.0):
        s.append(Shape(box((1.7, 0.3, 0.3), 0.05), METAL_L, 0.5, pos=(0, 0.5, z)))
    s.append(Shape(cyl(0.9, 1.5, 6.0), POLY, 0.3, pos=(0, 3.2, 0)))                         # cannocchiale
    s.append(Shape(cyl(0.6, 1.4, 1.6), (70, 120, 150), 0.9, 80, pos=(0, 3.2, 0)))
    s.append(Shape(box((1.1, 3.8, 2.0), 0.5), POLY, 0.15, pos=(0, -4.4, 0.5), rot=rot_x(-0.3)))
    right_hand(s, (0, -4.6, 0.6), -0.3)
    left_hand(s, (0.0, -2.6, 9.5))
    if fire:
        flash_shapes(s, [(0, 0.5, 31.0)], 1.4, WHITE_HOT, CYAN)
    return s


def single(name, shapes, W, H, cam, look, fov, kick=0.0):
    R = rot_x(-kick)
    for sh in shapes:
        sh.pos = sh.pos @ R.T
        sh.rot = R @ sh.rot
    rgb, a = render(shapes, W, H, cam, look, fov_deg=fov)
    gm.to_sprite(rgb, a, name)
    print(name)


if os.environ.get('SHOP_GUNS'):
    CAM, LOOK = (0.0, 20.0, -34.0), (0.0, -4.0, 11.0)
    single('shotgun_0', shotgun_scene(0), 104, 80, CAM, LOOK, 24)
    single('shotgun_1', shotgun_scene(1.0), 104, 80, CAM, LOOK, 24, 0.1)
    single('shotgun_2', shotgun_scene(0, 4.0), 104, 80, CAM, LOOK, 24)
    single('rail_0', rail_scene(0, 0.0), 104, 80, CAM, LOOK, 24)
    single('rail_1', rail_scene(0, 1.0), 104, 80, CAM, LOOK, 24)
    single('rail_2', rail_scene(1.0, 1.0), 104, 80, CAM, LOOK, 24, 0.08)
