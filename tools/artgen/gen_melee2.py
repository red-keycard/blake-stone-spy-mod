"""Coltello, granata e balestra con le nuove mani (stessa inquadratura delle armi)."""
import math
import os
import sys

import numpy as np

import gen_guns2 as g2
from gen_guns2 import S, box, cyl, sphere, right_grip, left_support, Y0, POLY, POLY_L, STEEL, METAL, METAL_L, CYAN
from sdf2 import hand, look_at_matrix
from sdf_render import rot_x, rot_y, rot_z, sd_tapered_capsule, sd_capsule, sd_cyl_z, sd_round_box

PM = g2.OLD_PM
SKIP = {tuple(PM.GLOVE), tuple(PM.GLOVE_D)}


def transform(shapes, R, piv, off):
    piv = np.array(piv, float)
    for sh in shapes:
        sh.pos = (sh.pos - piv) @ R.T + piv + np.array(off, float)
        sh.rot = R @ sh.rot
    return shapes


# --------------------------------------------------------------------------------- coltello
def knife(grip=(4.5, Y0 - 1.5, 26.0)):
    s = []
    gx, gy, gz = grip
    K = 1.3
    blade = lambda p: sd_tapered_capsule(p * np.array([1, 1, 3.2]), (0, 0, 0), (0, 11 * K, 0), 1.6 * K, 0.08) / 3.2
    s.append(S(blade, STEEL, 0.9, 40, pos=(gx, gy + 3.2, gz)))
    s.append(S(box((0.3, 6.0 * K, 0.1), 0.02), (90, 96, 108), pos=(gx + 0.2, gy + 3.2 + 4.8 * K, gz - 0.35)))
    s.append(S(box((0.6, 0.45, 2.4), 0.15), POLY, 0.3, pos=(gx, gy + 2.7, gz)))                       # guardia
    s.append(S(lambda p: sd_capsule(p, (0, 2.4, 0), (0, -4.0, 0), 1.1), POLY, 0.12, pos=(gx, gy, gz)))  # manico
    right_grip(s, gx, gy, gz, right_fist=True, left_hidden=True)
    return s


def knife_frames():
    # (dx, dy, rollio, imbardata, nome)
    poses = [(1.0, 0.0, 0.40, -0.25, 'knife_idle'),
             (3.5, 4.0, -0.55, -0.2, 'knife_wind'),
             (-3.0, 3.0, 1.25, 0.2, 'knife_slash1'),
             (-9.0, -1.0, 1.85, 0.4, 'knife_slash2')]
    for dx, dy, rz, ry, name in poses:
        s = knife()
        piv = (4.5, Y0 - 1.5, 26.0)
        transform(s, rot_y(ry) @ rot_z(rz), piv, (dx, dy, 0))
        g2.shoot(s, name)


# --------------------------------------------------------------------------------- granata
def grenade_ball(s, c, r=2.4):
    c = np.array(c, float)
    s.append(S(sphere(r), POLY, 0.55, 30, pos=c))
    s.append(S(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, r * 1.03, -0.22, 0.22), CYAN, emissive=True, pos=c))
    s.append(S(box((0.7, 0.5, 0.7), 0.12), (150, 156, 170), 0.8, 40, pos=c + [0, r + 0.3, 0]))
    s.append(S(sphere(0.3), (255, 70, 50), emissive=True, pos=c + [0, r + 0.9, -0.2]))
    s.append(S(lambda p: sd_capsule(p, (0.6, r + 0.4, 0), (r * 0.85, 0.9, -0.3), 0.18), (150, 156, 170), 0.8, 40, pos=c))


def grenade(held=True, open_=False):
    s = []
    c = (1.5, Y0 + 2.5, 25.0)
    if held:
        grenade_ball(s, c)
    # mano destra: palmo sul retro-destra della sfera, dita che la avvolgono davanti
    g2.right_grip(s, c[0], c[1] - 0.5, c[2], right_fist=not open_, right_open=open_, left_hidden=True)
    return s


def grenade_frames():
    g2.shoot(grenade(), 'grenade_idle')
    s = grenade()
    transform(s, rot_x(0.35), (1.5, Y0 - 1, 22), (0, 5.0, -2.0))
    g2.shoot(s, 'grenade_throw')
    s = grenade(held=False, open_=True)
    transform(s, rot_x(-0.25), (1.5, Y0 - 1, 22), (1.0, -2.5, 0))
    g2.shoot(s, 'grenade_empty')


# --------------------------------------------------------------------------------- balestra
def crossbow(loaded):
    K = 1.55
    s = []
    for sh in PM.crossbow_scene(loaded):
        c = tuple(int(round(v * 255)) for v in sh.color)
        if c in SKIP:
            continue
        f0 = sh.fn
        sh.fn = lambda p, f0=f0: f0(p / K) * K
        sh.pos = sh.pos * K + np.array([0.0, Y0 + 2.0, 21.0])
        s.append(sh)
    y = Y0 + 2.0
    s.append(S(box((1.2, 3.4, 1.8), 0.6), POLY, 0.15, pos=(0, y - 5.6, 24.0), rot=rot_x(-0.3)))   # impugnatura
    right_grip(s, 0, y - 4.8, 24.0)
    return s


def crossbow_frames():
    g2.shoot(crossbow(True), 'crossbow_loaded')
    g2.shoot(crossbow(False), 'crossbow_fired')


if __name__ == '__main__':
    out = os.environ.get('OUT')
    if out:
        g2.OUT_DIR = out
    which = os.environ.get('WHICH', 'knife,grenade,crossbow').split(',')
    if 'knife' in which:
        knife_frames()
    if 'grenade' in which:
        grenade_frames()
    if 'crossbow' in which:
        crossbow_frames()
