"""Pezzi 3D della sala alta degli hangar: pareti, soffitto a travi, portellone, container, serbatoio, morse.

Uso: python3 tools/blender/hangar.py [--samples N] [--size N] [--preview FILE.png]
Scrive tools/blender/meshes/hangar.npz e hd/mesh_hangar_a.png (STAR Institute), _b.png (Floating Fortress), mesh_sky_a/b.png.
Ogni pezzo di parete e' largo una casella e alto 3.2: X lungo la parete, la sala sta verso -Y, Z su.
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402

import meshbake as mb  # noqa: E402
import kestrel as ship  # noqa: E402
from meshbake import M, face_to  # noqa: E402
from kestrel import bar, box, cyl, mask_text, stamp  # noqa: E402

H = 3.2
STEP = 14.0            # distanza tra i pezzi durante il calcolo della luce


def mats():
    for n, c, e in [('wall', (.40, .43, .48), 0), ('plinth', (.20, .23, .28), 0), ('beam', (.26, .28, .32), 0), ('orange', (.70, .26, .04), 0), ('dark', (.07, .075, .085), 0), ('pipe', (.36, .37, .40), 0), ('copper', (.42, .22, .10), 0),
                    ('ceil', (.20, .215, .24), 0), ('truss', (.30, .32, .36), 0), ('lamp', (1, .95, .84), 1), ('red', (1, .06, .03), 1), ('green', (.05, 1, .2), 1), ('gate', (.42, .44, .47), 0), ('haz', (.7, .48, .03), 0),
                    ('c1', (.52, .16, .05), 0), ('c2', (.07, .24, .36), 0), ('tank', (.55, .57, .58), 0), ('sign', (.02, .05, .08), 1), ('jamb', (.16, .17, .20), 0)]:
        M(n, c, e)


def back(z0=0., z1=H, x0=0., x1=1., m='wall'):
    face_to([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], m, (0, -1, 0))


def common(z0=1.12):
    """fasce che corrono lungo tutta la sala, cosi' i pezzi si uniscono"""
    if z0 < 1.0:
        box(1, .07, .34, .5, -.035, 0, 'plinth', .0)
    box(1, .10, .05, .5, -.05, 1.12, 'beam', .0); box(1, .06, .10, .5, -.03, 2.28, 'orange', .0)
    for z, r, m in ((1.30, .035, 'pipe'), (1.39, .025, 'copper')):
        bar((0, -.06, z), (1, -.06, z), r, m, 8)
    box(1, .16, .10, .5, -.08, 3.08, 'beam', .0)


def wA():
    back(); common(0)
    box(.92, .05, .70, .5, -.025, .38, 'wall', .02); box(.92, .05, .70, .5, -.025, 1.50, 'wall', .02); box(.92, .05, .58, .5, -.025, 2.44, 'wall', .02)


def wB():
    back(); common(0)
    box(.92, .05, .70, .5, -.025, .38, 'wall', .02); box(.60, .06, .46, .5, -.05, .50, 'dark', .01)
    for i in range(6): box(.56, .05, .035, .5, -.085, .53 + i * .07, 'pipe', .004, (.5, 0, 0))
    for x, r in ((.22, .06), (.40, .045), (.52, .045)): cyl(r, 1.42, 3.1, 'pipe' if r > .05 else 'copper', x=x, z=-.08, axis='Z')
    box(.26, .10, .34, .78, -.05, 1.60, 'dark', .02); box(.04, .02, .04, .72, -.105, 1.82, 'green', .003); box(.04, .02, .04, .80, -.105, 1.82, 'red', .003); box(.24, .06, .5, .78, -.03, 2.50, 'plinth', .02)


def wC():
    back(); common(0)
    box(.34, .17, H - .02, .5, -.085, 0, 'beam', .015); box(.12, .20, H - .02, .5, -.10, 0, 'truss', .01); box(.42, .22, .10, .5, -.11, 0, 'dark', .015); box(.38, .19, .55, .5, -.095, .10, 'haz', .01)
    box(.30, .14, .10, .5, -.23, 2.05, 'dark', .02); box(.24, .10, .04, .5, -.235, 2.02, 'lamp', .003)
    for z in (1.0, 1.7, 2.7): box(.40, .19, .06, .5, -.095, z, 'dark', .008)


def wD():
    """porta: sotto il metro disegna il motore"""
    back(1.0); common(1.12)
    for sx in (0, 1): box(.09, .09, 1.0, sx + (.045 if sx == 0 else -.045) * -1, -.045, 0, 'orange', .012)
    box(1.18, .10, .10, .5, -.05, 1.0, 'orange', .012); box(.72, .07, .24, .5, -.045, 1.62, 'dark', .02); box(.66, .02, .19, .5, -.085, 1.645, 'sign', .003)
    box(.92, .05, .58, .5, -.025, 2.44, 'wall', .02); box(.12, .10, .08, .5, -.10, 1.48, 'lamp', .01)


def wG():
    """finestra della sala controllo: si vede dall'altra parte"""
    back(0, .40); back(.94, H); common(0)
    for z in (.40, .94): box(1, .14, .05, .5, 0, z - .025, 'beam', .008)
    box(.05, .10, .54, 0.0, 0, .40, 'beam', .005); box(.05, .10, .54, 1.0, 0, .40, 'beam', .005)
    face_to([(0, 0, .40), (1, 0, .40), (1, 1, .40), (0, 1, .40)], 'jamb', (0, 0, 1)); face_to([(0, 0, .94), (1, 0, .94), (1, 1, .94), (0, 1, .94)], 'jamb', (0, 0, -1))
    # lato interno della stanza
    face_to([(0, 1, 0), (1, 1, 0), (1, 1, .40), (0, 1, .40)], 'plinth', (0, 1, 0)); face_to([(0, 1, .94), (1, 1, .94), (1, 1, 1.0), (0, 1, 1.0)], 'plinth', (0, 1, 0))
    box(1, .03, .04, .5, 1.01, .36, 'orange', .0)
    box(.92, .05, .70, .5, -.025, 1.50, 'wall', .02); box(.92, .05, .58, .5, -.025, 2.44, 'wall', .02)


def wN():
    wA(); box(.80, .03, .62, .5, -.055, 1.54, 'plinth', .01)


def lintel():
    back(3.0, H); box(1, .16, .10, .5, -.08, 3.08, 'beam', .0); box(1, .30, .12, .5, .05, 2.94, 'haz', .0)


def ceil():
    face_to([(0, -4, H), (4, -4, H), (4, 0, H), (0, 0, H)], 'ceil', (0, 0, -1))
    for y in (-.5, -2.5):                             # travi reticolari
        for z in (2.72, 3.10): box(4, .10, .06, 2, y, z, 'truss', .006)
        for i in range(8):
            a, b = i * .5, (i + 1) * .5
            bar((a, y, 2.76 if i % 2 else 3.10), (b, y, 3.10 if i % 2 else 2.76), .022, 'truss', 6)
    for x in (.0, 2.0): box(.10, 4, .12, x + .05, -2, 3.08, 'beam', .006)
    for x in (1.0, 3.0):
        box(.52, .34, .10, x, -1.5, 3.02, 'dark', .02); box(.44, .26, .03, x, -1.5, 3.005, 'lamp', .004)
        bar((x, -1.5, 3.1), (x, -1.5, H), .02, 'dark', 6)
    cyl(.10, -4, 0, 'pipe', x=2.55, z=2.98); cyl(.06, -4, 0, 'copper', x=2.76, z=3.02); box(.4, 4, .05, 3.6, -2, 3.05, 'dark', .006)


def gate():
    """portellone 10 x 3 che sale"""
    box(10, .16, 3.0, 5, .10, 0, 'gate', .01)
    for i in range(6): box(10, .10, .10, 5, .0, .25 + i * .50, 'beam', .01)
    for x in (1.25, 3.75, 6.25, 8.75): box(.18, .14, 2.9, x, -.02, .02, 'truss', .01)
    box(10, .20, .16, 5, .06, 0, 'haz', .01)
    for x in (2.5, 5.0, 7.5): box(.9, .06, .30, x, .01, 1.83, 'dark', .02)
    box(.09, .09, .09, .3, -.05, 2.2, 'red', .01); box(.09, .09, .09, 9.7, -.05, 2.2, 'red', .01)


def container(m):
    box(1.90, .90, .90, 1, -.5, .03, m, .01)
    for i in range(13):
        for y in (-.95, -.05): box(.06, .035, .76, .16 + i * .14, y, .10, m, .004)
    for x in (.05, 1.95):
        for y in (-.95, -.05): box(.09, .09, .96, x, y, 0, 'dark', .008)
    for y in (-.95, -.05):
        for z in (0, .88): box(1.94, .06, .08, 1, y, z, 'dark', .006)
    for q in (-.30, -.70): box(.05, .36, .74, 1.96, q, .11, m, .006); bar((2.0, q + .1, .08), (2.0, q + .1, .9), .014, 'pipe', 6)


def tank():
    cyl(.92, .22, 2.35, 'tank', x=1, z=-1, axis='Z', seg=24, bev=0); cyl(.92, 2.35, 2.62, 'tank', x=1, z=-1, axis='Z', r2=.45, seg=24, bev=.03); cyl(.74, 0, .24, 'dark', x=1, z=-1, axis='Z', seg=24)
    for z in (.45, 1.15, 1.85): cyl(.945, z, z + .06, 'beam', x=1, z=-1, axis='Z', seg=24, bev=.006)
    for a in range(4):
        t = math.pi / 4 + a * math.pi / 2; box(.12, .12, .5, 1 + .80 * math.cos(t), -1 + .80 * math.sin(t), 0, 'beam', .01)
    for i in range(12): box(.30, .03, .03, 1, -1.99, .22 + i * .18, 'pipe', .004)
    for x in (.84, 1.16): bar((x, -1.99, .1), (x, -1.99, 2.45), .018, 'pipe', 6)
    bar((1.5, -1.8, .5), (1.5, -1.99, .5), .06, 'copper'); bar((1.5, -1.96, .5), (1.5, -1.96, .02), .06, 'copper'); box(.16, .05, .16, .45, -1.90, .72, 'red', .02)


def clamp():
    """morsa che trattiene la gondola: la base sta nella casella, il braccio va verso -X"""
    box(.62, .80, .30, .55, -.5, 0, 'dark', .02); box(.44, .56, .34, .60, -.5, .28, 'orange', .03); box(.50, .30, .16, .30, -.5, .56, 'beam', .02, (0, .10, 0))
    for y in (-.24, -.76): box(.34, .12, .26, .10, y, .50, 'truss', .02); bar((.62, y, .20), (.18, y, .56), .045, 'pipe')
    box(.08, .50, .40, .0, -.5, .52, 'dark', .015); box(.10, .10, .07, .66, -.5, .62, 'red', .012)


PARTS = dict(wA=wA, wB=wB, wC=wC, wD=wD, wG=wG, wN=wN, lintel=lintel, ceil=ceil, gate=gate, cont1=lambda: container('c1'), cont2=lambda: container('c2'), tank=tank, clamp=clamp)


def paint(P0, pos, nor, mid, names, part, var):
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    col = np.zeros(pos.shape, np.float32); emi = np.zeros_like(col)
    for i, n in enumerate(names):
        c, e = mb.SRC[n]; s = mid == i; col[s] = c
        if e and n != 'sign': emi[s] = np.array(c) * 1.15
    ix = {n: i for i, n in enumerate(PARTS)}
    is_ = lambda *k: np.isin(mid, [names.index(q) for q in k if q in names]); prt = lambda *k: np.isin(part, [ix[q] for q in k])
    gpos = pos + np.stack([part * 7.3, part * 0., part * 0.], -1).astype(np.float32)
    n1, n2, n3 = mb.noise(gpos, 2.4, 1), mb.noise(gpos, 9, 2), mb.noise(gpos, 33, 3)
    # segnaletica
    hz = is_('haz'); col[hz] = np.where((((np.where(prt('gate', 'lintel'), x, y + x) + z) * 3.2) % 1 < .5)[hz][:, None], (.70, .47, .03), (.05, .05, .055))
    front = nor[..., 1] < -.6
    if var == 'a': big, sm, dr = '07', 'STAR HANGAR', 'EXIT'
    else: big, sm, dr = 'D3', 'DOCKING BAY', 'DECK'
    s = prt('wN') & is_('plinth') & front & (z > 1.5); stamp(col, s, x - .14, z - 1.66, .72, .42, mask_text(big, .72, .42, 260), (.80, .80, .76)); stamp(col, s, x - .14, z - 1.57, .72, .07, mask_text(sm, .72, .07, 260), (.75, .30, .05))
    s = is_('sign'); stamp(emi, s & front, x - .20, z - 1.665, .60, .15, mask_text(dr, .60, .15, 260), (.15, 1.0, .35) if var == 'a' else (1.0, .55, .10)); col[s] = .02
    s = prt('gate') & is_('gate') & front
    for q in (0.2, 2.6, 5.05, 7.45): stamp(col, s, x - q - .35, z - .85, 1.6, 1.3, mask_text(big, 1.6, 1.3, 160), (.72, .50, .06), .8)
    s = prt('gate') & is_('dark') & front & (z > 1.8); emi[s & (np.abs(((x * 9) % 1) - .5) < .2) & (np.abs(z - 1.98) < .05)] = (.9, .5, .1)
    s = prt('tank') & is_('tank'); u = np.arctan2(y + 1, x - 1); stamp(col, s & (z > 1.2) & (z < 1.8), u + 2.6, z - 1.30, 1.0, .34, mask_text('H2 FUEL', 1.0, .34, 220), (.65, .10, .04)); col[s & (np.abs(z - 2.08) < .09)] = (.70, .26, .04)
    for nm, t in (('cont1', 'STAR CARGO'), ('cont2', 'S.T.A.R. 212')):
        s = prt(nm) & is_('c1', 'c2') & (np.abs(nor[..., 1]) > .6); stamp(col, s & front, x - .35, z - .36, 1.3, .26, mask_text(t, 1.3, .26, 200), (.78, .76, .70), .85); stamp(col, s & ~front, 1.65 - x, z - .36, 1.3, .26, mask_text(t, 1.3, .26, 200), (.78, .76, .70), .85)
    # fughe e rivetti
    w = is_('wall', 'ceil', 'plinth', 'gate'); a = np.where(np.abs(nor[..., 2]) > .6, y, z)
    L = np.maximum(mb.lines(x, .5, .25, .007) * prt('wA', 'wB', 'wD', 'wG', 'ceil', 'gate'), mb.lines(a, .40, .16, .007)); col[w] *= (1 - .4 * L)[w][:, None]
    rv = (np.abs((x * 12.5) % 1 - .5) < .16) & (np.abs((a - .16) % .40 - .035) < .010); col[w & rv] *= .6
    if var == 'b':                                 # fortezza: metallo bruno, piu' vecchio
        k = is_('wall', 'gate', 'ceil', 'plinth', 'beam', 'truss', 'jamb'); col[k] *= np.array((1.02, .84, .74), np.float32); col[is_('orange')] = (.42, .07, .05)
        rust = np.clip((n1 * .7 + n3 * .5 - .58) * 4, 0, 1) * .55; col[k] += ((np.array((.24, .10, .04)) - col[k]) * rust[k][:, None])
    dirt = np.clip((n1 - .40) * 1.5 + (.6 - z) * .35, 0, .6); drip = np.clip(mb.noise(np.stack([gpos[..., 0] * 7, y * .5, z * .30], -1), 4, 9) - .52, 0, 1) * 1.3 * (np.abs(nor[..., 2]) < .5)
    k = mid >= 0; col[k] *= ((1 - .45 * dirt) * (1 - .45 * drip) * (.92 + .16 * n2))[k][:, None]
    chip = is_('orange', 'haz', 'c1', 'c2') & (n3 > .70) & (n2 > .5); col[chip] = (.16, .16, .17)
    return col, emi


def sky(name, var):
    """oltre il portellone: notte sulla citta' (STAR Institute) o spazio con il pianeta (fortezza)"""
    W, Hh = 2048, 768; rng = np.random.default_rng(5); yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32); v = 1 - yy / Hh
    a = np.zeros((Hh, W, 3), np.float32)
    a += (np.array((.012, .018, .045)) * (1 + 0 * v)[..., None])
    n = mb.noise(np.stack([xx / 160, yy / 160, xx * 0], -1), 1, 3); a += np.clip(n - .45, 0, 1)[..., None] * np.array((.05, .05, .11))
    for _ in range(900):
        x, y, b = rng.integers(2, W - 2), rng.integers(2, Hh - 2), rng.random() ** 4
        a[y, x] += .45 + .9 * b
        if b > .5: a[y - 1:y + 2, x] += .3 * b; a[y, x - 1:x + 2] += .3 * b
    if var == 'a':
        d = np.hypot(xx - 1480, yy - 352); moon = np.clip((64 - d) / 2, 0, 1); a = a * (1 - moon[..., None]) + moon[..., None] * np.array((.92, .90, .80)) * (.75 + .5 * mb.noise(np.stack([xx / 22, yy / 22, xx * 0], -1), 1, 8) - .15)[..., None]; a += np.exp(-np.clip(d - 60, 0, None) / 55)[..., None] * np.array((.10, .11, .15))
        a += (np.exp(-np.clip(v - .24, 0, 1) * 6) * .42)[..., None] * np.array((.9, .45, .22))
        for layer, (base, hh, c) in enumerate((((.27, .12, (.075, .085, .14))), (.23, .15, (.045, .05, .09)), (.15, .16, (.02, .023, .045)))):
            x = 0
            while x < W:
                w = int(rng.integers(26, 92)); t = base + rng.random() ** 2 * hh; y0 = int((1 - t) * Hh); a[y0:, x:x + w] = c
                if rng.random() < .25: a[y0 - int(rng.integers(12, 44)):y0, min(W - 1, x + w // 2)] = c
                for wy in range(y0 + 7, Hh, 9):
                    for wx in range(x + 4, min(W, x + w - 4), 7):
                        if rng.random() < .28 + .1 * layer: a[wy:wy + 4, wx:wx + 3] = np.array(((1.0, .72, .32), (.75, .85, 1.0), (1.0, .85, .55))[rng.integers(3)]) * (.6 + .6 * rng.random())
                x += w + int(rng.integers(0, 7))
    else:
        d = np.hypot(xx - 620, yy - 900); r = 620; ins = np.clip((r - d) / 2, 0, 1); nx, ny = (xx - 620) / r, (yy - 900) / r; nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1)); lit = np.clip(nx * .55 - ny * .62 + nz * .45, 0.02, 1)
        c = mb.noise(np.stack([xx / 120 + n * 2, yy / 45, xx * 0], -1), 1, 12); cl = np.clip((c - .48) * 4, 0, 1)[..., None]; pl = np.array((.10, .22, .42)) * (1 - cl) + np.array((.82, .84, .86)) * cl
        a = a * (1 - ins[..., None]) + pl * lit[..., None] * ins[..., None]; a += (np.exp(-np.abs(d - r) / 16) * np.clip(lit + .25, 0, 1))[..., None] * np.array((.15, .35, .70))
        # campo di forza che tiene l'aria nella baia: velo azzurro con righe e onde
        ln = np.clip(1 - np.abs((yy % 24) - 12) / 1.6, 0, 1) * .10 + np.clip(1 - np.abs((xx % 96) - 48) / 1.4, 0, 1) * .05
        wv = np.clip(np.sin(yy / 38 + np.sin(xx / 150) * 2.2), 0, 1) ** 5 * .07
        a += (ln + wv + .025)[..., None] * np.array((.20, .75, 1.0))
    mb.save_png(name, np.clip(a, 0, 1) ** (1 / 1.35))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--samples', type=int, default=64); ap.add_argument('--size', type=int, default=2048); ap.add_argument('--sky', action='store_true', help='solo i panorami'); a = ap.parse_args(); size = a.size
    sky('mesh_sky_a', 'a'); sky('mesh_sky_b', 'b')
    if a.sky: return
    ship.BEVEL = 0.0
    mb.reset(); mats()
    for i, (n, f) in enumerate(PARTS.items()):
        before = set(bpy.context.scene.objects); f()
        for o in set(bpy.context.scene.objects) - before: o.location.x += i * STEP
    bpy.context.view_layer.update()
    P, Nn, I, names = mb.gather(); part = np.floor((P[:, :, 0].mean(1) + 2.0) / STEP).astype(int)
    print(len(P), 'triangoli', {n: int((part == i).sum()) for i, n in enumerate(PARTS)})
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.60, .70, .90, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .30

    def area(x, y, z, s, p, rot=(0, 0, 0), c=(1, .95, .86)):
        l = bpy.data.lights.new('a', 'AREA'); l.size = s; l.energy = p; l.color = c; ob = bpy.data.objects.new('a', l); ob.location = (x, y, z); ob.rotation_euler = rot; sc.collection.objects.link(ob)
    for i, n in enumerate(PARTS):
        X = i * STEP
        if n == 'ceil':
            for x in (1, 3): area(X + x, -1.5, 2.9, .4, 6, (math.pi, 0, 0)); area(X + x, -1.5, 1.2, 3, 22, (math.pi, 0, 0), (.7, .8, 1))
        elif n == 'gate':
            for x in (1.5, 5, 8.5): area(X + x, -2.4, 3.2, 1.4, 60, (-.75, 0, 0))
        elif n in ('tank', 'cont1', 'cont2', 'clamp'): area(X + 1, -1, 4.0, 2.0, 95); area(X + 1, -4.5, 2.5, 2, 30, (-1.0, 0, 0)); area(X + 1, 2.5, 2.5, 2, 30, (1.0, 0, 0))
        else: area(X + .5, -1.7, 3.15, 1.2, 42, (-.65, 0, 0)); area(X + .5, -2.5, .3, 2, 9, (-1.9, 0, 0), (.6, .7, 1))
        if n == 'wC': area(X + .5, -.25, 1.98, .2, 2.2)
        if n == 'wG': area(X + .5, 2.0, .9, 1, 8, (1.4, 0, 0))
    back_gate = (part == list(PARTS).index('gate')) & (Nn[:, :, 1].mean(1) > .5)
    P, Nn, I, ok = mb.prune(P, Nn, I, names, ~back_gate); part = part[ok]
    o, uv, k = mb.unwrap(P, I, names, size); print({n: int((part == i).sum()) for i, n in enumerate(PARTS)})
    for ob in sc.objects: ob.select_set(ob == o)
    bpy.context.view_layer.objects.active = o
    li = cv2.resize(mb.light(o, size // 2, a.samples), (size, size), interpolation=cv2.INTER_LINEAR)
    pos, nor, mid = mb.raster(P, Nn, I, uv, size); prt = np.floor((pos[..., 0] + 2.0) / STEP).astype(int); pos[..., 0] -= prt * STEP
    li = mb.clean_light(li, mid >= 0)
    for var in 'ab':
        col, emi = paint(P, pos, nor, mid, names, prt, var); rgb = mb.tone(col * li); e = np.clip(emi, 0, 1.4) ** (1 / 2.2) * .95
        mb.save_png('mesh_hangar_' + var, mb.fill_edges(np.clip(rgb + e * (1 - .3 * rgb), 0, 1), mid >= 0))
    P[:, :, 0] -= part[:, None] * STEP
    os.makedirs(mb.DATA, exist_ok=True); np.savez_compressed(os.path.join(mb.DATA, 'hangar.npz'), **{q + n: v[part == i] for i, n in enumerate(PARTS) for q, v in (('P_', P), ('uv_', uv))})
    print('PEZZI HANGAR OK')


if __name__ == '__main__':
    main()
