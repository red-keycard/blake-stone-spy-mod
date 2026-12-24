"""La navetta "Kestrel" dello STAR Institute: un modello 3D vero, con l'interno in cui si cammina.

Uso: python3 tools/blender/kestrel.py [--samples N] [--size N] [--preview FILE.png]
Scrive tools/blender/meshes/ship.npz (triangoli) e mod/bstone_mod/hd/mesh_ship_out.png, _in.png, _pad.png.
La mette in mappa tools/artgen/meshkit.py (stessa nave nei due hangar).

Assi della nave: x = 0 al centro, y = 0 in coda (il portellone), y cresce verso il muso, z = 0 il pavimento.
Il ponte interno e' alla stessa quota del pavimento dell'hangar: il motore non conosce i dislivelli.
Modello e colori sono originali del progetto.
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
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import fpw  # noqa: E402
import meshbake as mb  # noqa: E402
from meshbake import M, face_to, loft, poly  # noqa: E402

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
IW = 1.47            # mezza larghezza interna


def mats():
    for n, c, e in [('hull', (.62, .64, .67), 0), ('belly', (.10, .12, .16), 0), ('metal', (.34, .36, .40), 0), ('dark', (.06, .065, .075), 0), ('orange', (.72, .26, .04), 0),
                    ('frame', (.16, .17, .20), 0), ('win', (.10, .16, .22), 0), ('thrust', (.15, .55, 1.0), 3.0), ('red', (1, .05, .03), 4.0), ('green', (.05, 1, .15), 4.0), ('lamp', (1, .93, .80), 6.0),
                    ('strip', (.25, .75, 1.0), 3.0), ('rubber', (.05, .05, .055), 0),
                    ('iwall', (.55, .57, .60), 0), ('ilow', (.20, .24, .32), 0), ('iceil', (.42, .44, .47), 0), ('ifloor', (.17, .18, .20), 0), ('seat', (.09, .10, .13), 0), ('leather', (.40, .13, .05), 0),
                    ('screen', (.10, .45, .60), .9), ('screen2', (.65, .35, .08), .9), ('cloth', (.20, .28, .22), 0), ('white', (.75, .75, .74), 0), ('locker', (.30, .36, .42), 0), ('tail', (.40, .42, .46), 0)]:
        M(n, c, e)


BEVEL = 1.0           # hangar.py lo azzera: pezzi ripetuti a decine, devono restare leggeri


def box(sx, sy, sz, x, y, z, m, bev=.012, rot=(0, 0, 0)):
    """z = quota della base"""
    bev *= BEVEL if min(sx, sy, sz) > .035 else 0
    return fpw.box((sx, sy, sz), (x, y, z + sz / 2), M(m), bev, rot)


def cyl(r, a, b, m, x=0., z=0., axis='Y', r2=None, seg=28, bev=.008):
    return fpw.cyl(r, a, b, M(m), x=x, z=z, r2=r2, seg=seg, bev=bev * BEVEL, axis=axis)


def bar(p, q, r, m, seg=10):
    p, q = np.array(p, float), np.array(q, float)
    d = q - p; L = np.linalg.norm(d); d /= L
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u)
    ring = lambda c: [c + r * (math.cos(t) * u + math.sin(t) * w) for t in np.linspace(0, 2 * math.pi, seg, endpoint=False)]
    return loft([ring(p), ring(q)], m, cap0=True, cap1=True)


def section(y, w, h):
    """giro completo dello scafo: mezza sagoma specchiata"""
    k = h / 1.75
    half = [(w * .80, .03), (w * .955, .20), (w, .50), (w * .985, .92 * k), (w * .90, 1.28 * k), (w * .66, 1.60 * k), (w * .30, 1.75 * k)]
    return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in half[::-1]]


BODY = [(0.0, 2.12, 1.52), (.55, 2.34, 1.70), (3.0, 2.42, 1.75), (7.2, 2.42, 1.75), (9.3, 2.30, 1.70), (10.6, 2.10, 1.60)]


def width(y):
    return float(np.interp(y, [b[0] for b in BODY], [b[1] for b in BODY]))


def exterior():
    rings = [section(*b) for b in BODY]
    loft(rings, 'hull')
    # --- coda: parete con il vano del portellone (1 casella x 1)
    t = rings[0]
    n = len(t)
    R = [t[i] for i in range(7)]; Lf = [t[n - 1 - i] for i in range(7)]
    for S, sx in ((R, 1), (Lf, -1)):
        face_to([(sx * .5, 0, .0), (S[0][0], 0, 0.0), S[0], S[1], S[2], S[3], (sx * .5, 0, S[3][2])], 'tail', (0, -1, 0))
        face_to([(sx * .5, 0, S[3][2]), S[3], S[4], S[5], S[6], (sx * .5, 0, S[6][2])], 'tail', (0, -1, 0))
    face_to([(-.5, 0, 1.0), (.5, 0, 1.0), (.5, 0, R[6][2]), (-.5, 0, R[6][2])], 'tail', (0, -1, 0))
    # vano fino alla porta (il motore la disegna a y = 0.5)
    for sx in (1, -1):
        face_to([(sx * .5, 0, 0), (sx * .5, .52, 0), (sx * .5, .52, 1), (sx * .5, 0, 1)], 'frame', (-sx, 0, 0))
    face_to([(-.5, 0, 1), (.5, 0, 1), (.5, .52, 1), (-.5, .52, 1)], 'frame', (0, 0, -1))
    face_to([(-.5, -.04, .036), (.5, -.04, .036), (.5, .50, .036), (-.5, .50, .036)], 'metal', (0, 0, 1))      # soglia, appena sopra la chiglia (.03)
    # cornice del portellone, luci
    for sx in (1, -1):
        box(.10, .10, 1.06, sx * .56, -.04, 0, 'orange')
        box(.05, .05, .30, sx * .68, -.03, .55, 'green', .004)
    box(1.22, .10, .11, 0, -.04, 1.02, 'orange')
    box(.5, .06, .05, 0, -.10, 1.16, 'lamp', .004)
    # motori principali in coda
    for sx in (1, -1):
        x = sx * 1.36
        cyl(.47, -.42, .10, 'metal', x=x, z=1.0, r2=.52, bev=.02)
        cyl(.36, -.60, -.38, 'dark', x=x, z=1.0, r2=.44, bev=.01)
        mouth(x, 1.0, -.605, .33, -1)
        for a in range(8):
            an = a * math.pi / 4
            box(.07, .34, .05, x + .50 * math.cos(an), -.18, 1.0 + .50 * math.sin(an) - .025, 'frame', .006, (0, -an, 0))
    # rampa
    box(1.10, 1.55, .035, 0, -.80, .0, 'metal', .008)
    for sx in (1, -1):
        box(.05, 1.5, .06, sx * .57, -.80, 0, 'frame', .006)
        for i in range(5):
            box(.055, .12, .03, sx * .57, -.22 - i * .28, .055, 'strip', .003)
        bar((sx * .64, -.02, .82), (sx * .62, -.95, .05), .028, 'metal')
        bar((sx * .64, -.02, .82), (sx * .63, -.42, .48), .045, 'dark')
    # --- muso: chiglia, cruscotto coperto e punta
    low = lambda y, w, h: [(w * .78, y, .03), (w * .95, y, .16), (w, y, h * .62), (w * .93, y, h * .93), (w * .7, y, h), (-w * .7, y, h), (-w * .93, y, h * .93), (-w, y, h * .62), (-w * .95, y, .16), (-w * .78, y, .03)]
    # fianchi bassi del posto di pilotaggio (sotto i vetri)
    for sx in (1, -1):
        A = [(sx * 2.10 * .80, 10.6, .03), (sx * 2.10 * .955, 10.6, .20), (sx * 2.10, 10.6, .50), (sx * 1.52, 10.6, .50)]
        B = [(sx * 1.80 * .80, 11.9, .03), (sx * 1.80 * .955, 11.9, .17), (sx * 1.80, 11.9, .36), (sx * 1.52, 11.9, .47)]
        for k in range(3):
            face_to([A[k], A[k + 1], B[k + 1], B[k]], 'hull', (sx * (.8 if k < 2 else .05), .2, .1 if k < 2 else 1))
    nose = [low(11.9, 1.80, .47), low(12.7, 1.45, .44), low(13.5, .98, .36), low(14.1, .55, .27), low(14.42, .26, .18)]
    loft(nose, 'hull', cap1=True)
    box(.9, .55, .03, 0, 12.75, .42, 'dark', .008, (-.09, 0, 0))              # presa d'aria sul muso
    for sx in (1, -1):
        cyl(.09, 13.72, 13.86, 'lamp', x=sx * .52, z=.20, bev=.01)            # fari
        cyl(.12, 13.55, 13.80, 'frame', x=sx * .52, z=.20, bev=.01)
        bar((sx * .1, 14.35, .12), (sx * .1, 15.05, .12), .014, 'metal')
    # --- vetri della cabina: solo i montanti, in mezzo si vede davvero
    Al, Ar = (-1.52, 11.95, .47), (1.52, 11.95, .47)
    C = lambda s: (s * .98, 10.95, 1.44)
    Bk = lambda s: (s * 2.05, 10.62, .50)
    ring = section(10.6, 2.10, 1.60)
    D = lambda s: (s * ring[4][0], 10.6, ring[4][2])
    for s in (1, -1):
        bar((s * 1.52, 11.95, .47), C(s), .045, 'frame'); bar((s * 1.52, 11.95, .47), Bk(s), .04, 'frame'); bar(C(s), D(s), .045, 'frame'); bar(Bk(s), D(s), .05, 'frame')
        bar((s * .50, 11.97, .47), (s * .34, 10.95, 1.46), .025, 'frame')
    bar(Al, Ar, .045, 'frame'); bar(C(-1), C(1), .05, 'frame')
    top = [D(1), ring[5], ring[6], ring[7], ring[8], D(-1)]
    front = [C(1), (.66, 10.95, 1.50), (.25, 10.95, 1.52), (-.25, 10.95, 1.52), (-.66, 10.95, 1.50), C(-1)]
    for i in range(5):
        face_to([top[i], top[i + 1], front[i + 1], front[i]], 'hull', (0, .2, 1))
    # --- dorso: spina, prese d'aria, antenne, pinne
    loft([[(x, y, z) for x, z in ((.55 * k, 1.60), (.46 * k, 1.60 + .30 * k), (.2 * k, 1.60 + .36 * k), (-.2 * k, 1.60 + .36 * k), (-.46 * k, 1.60 + .30 * k), (-.55 * k, 1.60))] for y, k in ((.3, .75), (1.2, 1), (5.6, 1), (7.4, .55))], 'metal', cap0=True, cap1=True, closed=False)
    for i in range(6):
        box(.62, .10, .05, 0, 1.6 + i * .30, 1.93, 'dark', .006)
    for sx in (1, -1):
        fin = [(.15, 0), (2.7, 0), (1.35, 1.0), (.35, 1.0)]
        a = [(sx * (1.50 + .30 * z) + .045 * sx, y, 1.42 + z) for y, z in fin]; b = [(sx * (1.50 + .30 * z) - .045 * sx, y, 1.42 + z) for y, z in fin]
        face_to(a, 'hull', (sx, 0, 0)); face_to(b, 'hull', (-sx, 0, 0))
        for i in range(4):
            j = (i + 1) % 4
            face_to([a[i], a[j], b[j], b[i]], 'orange' if i == 2 else 'hull', [(0, 0, -1), (0, 1, .6), (0, 0, 1), (0, -1, 0)][i])
        box(.06, .06, .08, sx * 1.80, .45, 2.42, 'red', .01)
    bar((.5, 6.4, 1.7), (.5, 6.1, 2.5), .012, 'metal'); bar((-.4, 7.6, 1.7), (-.4, 7.5, 2.15), .016, 'metal')
    cyl(.17, 1.72, 1.80, 'metal', x=-.55, z=8.3, axis='Z', bev=.01); mb.fpw.ball(.14, (-.55, 8.3, 1.80), M('dark'), (1, 1, .6))
    # --- fiancate: finestrini, pannelli in rilievo, presa di carico
    for sx in (1, -1):
        for y in (3.0, 4.2, 5.4, 6.6):
            w = width(y) * .99
            fpw.box((.07, .56, .30), (sx * w, y, .98), M('frame'), .02, (0, -sx * .16, 0))
            fpw.box((.075, .44, .19), (sx * w, y, .98), M('win'), .02, (0, -sx * .16, 0))
        box(.09, 1.5, .10, sx * (width(8.6) + .0), 8.6, .55, 'frame')
        box(.10, .9, .34, sx * (width(1.3) - .0), 1.35, .30, 'metal'); box(.12, .7, .05, sx * width(1.3), 1.35, .44, 'dark', .006)
        for i in range(4):
            box(.11, .05, .22, sx * width(1.3), 1.08 + i * .18, .36, 'dark', .006)
        box(.10, .34, .34, sx * (width(9.6) - .01), 9.7, .72, 'metal')
        for k in ((.08, .1), (-.08, .1), (.08, -.08), (-.08, -.08)):
            cyl(.04, .0, .07, 'dark', x=9.7 + k[0], z=.89 + k[1], axis='X', bev=.004).location.x = sx * width(9.6) + (0.03 if sx > 0 else -.10)
        # pattini d'atterraggio lungo la chiglia
        box(.22, 5.6, .09, sx * 2.18, 5.0, 0, 'dark', .02)
    # --- ali e gondole
    for sx in (1, -1):
        up = [(sx * 2.25, 8.2, 1.16), (sx * 5.0, 5.2, 1.12), (sx * 5.0, 1.6, 1.12), (sx * 2.25, .9, 1.18)]
        dn = [(sx * 2.25, 8.0, 1.03), (sx * 5.0, 5.0, 1.04), (sx * 5.0, 1.8, 1.04), (sx * 2.25, 1.1, 1.03)]
        face_to(up, 'hull', (0, 0, 1)); face_to(dn, 'belly', (0, 0, -1))
        face_to([up[0], up[1], dn[1], dn[0]], 'orange', (sx, 1, 0)); face_to([up[3], up[2], dn[2], dn[3]], 'metal', (0, -1, 0))
        box(1.5, .10, .05, sx * 3.7, 1.42, 1.06, 'dark', .008, (0, 0, sx * .17))      # alettone
        x = sx * 5.0
        gon = [(.55, .40), (.9, .52), (2.0, .58), (5.6, .58), (6.7, .55), (7.05, .50)]
        loft([[(x + r * math.cos(t), y, .74 + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for y, r in gon], 'hull')
        for y in (1.3, 2.9, 5.6, 6.5):
            cyl(.60 if y < 6 else .575, y, y + .09, 'metal', x=x, z=.74, bev=.01)
        loft([[(x + r * math.cos(t), y, .74 + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for y, r in ((7.05, .50), (7.09, .47))], 'dark')
        o = loft([[(x + r * math.cos(t), y, .74 + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for y, r in ((7.08, .47), (6.5, .40))], 'dark', inward=True)
        face_to([(x + .40 * math.cos(t), 6.5, .74 + .40 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)], 'dark', (0, 1, 0))
        for a in range(9):
            an = a * 2 * math.pi / 9
            box(.05, .05, .33, x + .20 * math.cos(an), 6.62, .74 + .20 * math.sin(an) - .165, 'metal', .004, (.5, math.pi / 2 - an, 0))
        mb.fpw.ball(.11, (x, 6.62, .74), M('metal'))
        cyl(.36, .30, .60, 'dark', x=x, z=.74, r2=.42, bev=.01); mouth(x, .74, .295, .32, -1)
        # gambe
        for y in (1.9, 5.9):
            box(.20, .42, .30, x, y, .0, 'metal', .02); box(.46, .74, .07, x, y, 0, 'dark', .02); bar((x - sx * .1, y, .25), (x - sx * .55, y, .95), .05, 'metal')
        box(.05, .12, .06, sx * 5.60, 4.2, .72, 'red' if sx < 0 else 'green', .01)
        box(.6, .8, .07, x, 3.8, 1.30, 'metal'); [box(.5, .05, .05, x, 3.5 + i * .15, 1.355, 'dark', .005) for i in range(5)]


def mouth(x, z, y, r, d):
    """ugello acceso: dischi concentrici"""
    c = lambda q, yy: [(x + q * math.cos(t), yy, z + q * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    face_to(c(r * .8, y + .012 * d), 'thrust', (0, d, 0))
    mb.fpw.ring(r * .92, .03, (x, y + .01 * d, z), M('metal'), rot=(math.pi / 2, 0, 0))


def interior():
    H, CH = 1.22, .92                                  # soffitto, inizio dello smusso
    # --- pavimento
    face_to([(-IW, 1, .02), (IW, 1, .02), (IW, 8, .02), (-IW, 8, .02)], 'ifloor', (0, 0, 1))
    face_to([(-.5, .48, .02), (.5, .48, .02), (.5, 1, .02), (-.5, 1, .02)], 'ifloor', (0, 0, 1))
    face_to([(-.5, 8, .02), (.5, 8, .02), (.5, 9, .02), (-.5, 9, .02)], 'ifloor', (0, 0, 1))
    face_to([(-1.52, 9, .02), (1.52, 9, .02), (1.52, 11.2, .02), (-1.52, 11.2, .02)], 'ifloor', (0, 0, 1))
    for sx in (1, -1):
        for i in range(9):
            box(.03, .55, .012, sx * .47, 1.45 + i * .78, .012, 'strip', .002)
    # --- pareti e soffitto, un modulo per casella
    for sx in (1, -1):
        for i in range(7):
            y0, y1 = 1 + i, 2 + i
            face_to([(sx * IW, y0, 0), (sx * IW, y1, 0), (sx * IW, y1, CH), (sx * IW, y0, CH)], 'iwall', (-sx, 0, 0))
            face_to([(sx * IW, y0, CH), (sx * IW, y1, CH), (sx * 1.05, y1, H), (sx * 1.05, y0, H)], 'iceil', (-sx, 0, -1))
            box(.05, .86, .34, sx * (IW - .02), y0 + .5, .07, 'ilow', .02)
            if i % 2 == 0:
                box(.04, .70, .30, sx * (IW - .02), y0 + .5, .52, 'white', .02)
        for i in range(8):
            y = 1 + i
            box(.09, .10, .95, sx * (IW - .03), min(max(y, 1.05), 7.95), 0, 'frame', .015)
            bar((sx * (IW - .02), min(max(y, 1.05), 7.95), CH), (sx * 1.02, min(max(y, 1.05), 7.95), H - .01), .045, 'frame', 6)
        for z, r, m in ((.47, .022, 'orange'), (.90, .03, 'metal')):
            bar((sx * (IW - .05), 1.0, z), (sx * (IW - .05), 8.0, z), r, m)
    face_to([(-1.05, 1, H), (1.05, 1, H), (1.05, 8, H), (-1.05, 8, H)], 'iceil', (0, 0, -1))
    box(.34, 6.6, .05, 0, 4.5, H - .05, 'frame', .01)
    for i in range(5):
        box(.20, .86, .02, 0, 1.9 + i * 1.3, H - .065, 'lamp', .004)
    for x, r in ((.55, .035), (.66, .025), (-.58, .04)):
        bar((x, 1, H - .05), (x, 8, H - .05), r, 'metal')
    # --- paratie: coda (con la porta) e cabina (con l'arco)
    for y, d in ((1.0, 1), (8.0, -1)):
        for sx in (1, -1):
            face_to([(sx * .5, y, 0), (sx * IW, y, 0), (sx * IW, y, CH), (sx * 1.05, y, H), (sx * .5, y, H)], 'iwall', (0, d, 0))
            box(.09, .07, 1.05, sx * .54, y + .02 * d, 0, 'orange' if d > 0 else 'frame', .012)
        face_to([(-.5, y, 1.0), (.5, y, 1.0), (.5, y, H), (-.5, y, H)], 'iwall', (0, d, 0))
        box(1.17, .07, .09, 0, y + .02 * d, 1.0, 'orange' if d > 0 else 'frame', .012)
    for sx in (1, -1):
        for y0, y1, m in ((.52, 1, 'frame'), (8, 9, 'iwall')):
            face_to([(sx * .5, y0, 0), (sx * .5, y1, 0), (sx * .5, y1, 1), (sx * .5, y0, 1)], m, (-sx, 0, 0))
    face_to([(-.5, .52, 1), (.5, .52, 1), (.5, 1, 1), (-.5, 1, 1)], 'frame', (0, 0, -1)); face_to([(-.5, 8, 1), (.5, 8, 1), (.5, 9, 1), (-.5, 9, 1)], 'iceil', (0, 0, -1))
    box(.3, .3, .02, 0, 8.5, .98, 'lamp', .003)
    box(.26, .03, .16, .86, 1.03, .55, 'screen', .006); box(.10, .04, .16, .86, 1.03, .34, 'red', .006)
    # --- arredi: cuccetta (sinistra), rastrelliera e postazione medica (destra)
    box(.62, 1.9, .10, -1.16, 5.0, .26, 'frame'); box(.58, 1.84, .10, -1.17, 5.0, .34, 'cloth', .04); box(.40, .34, .09, -1.18, 5.72, .43, 'white', .04)
    box(.62, 1.9, .05, -1.16, 5.0, .82, 'frame'); box(.58, 1.84, .09, -1.17, 5.0, .86, 'cloth', .04)
    for y in (4.08, 5.92):
        box(.60, .05, .95, -1.16, y, 0, 'frame', .01)
    box(.5, 1.7, .22, -1.2, 5.0, .02, 'locker'); [box(.03, .10, .03, -.95, 4.5 + i * .5, .14, 'metal', .006) for i in range(3)]
    for i in range(4):
        box(.46, .46, .90, 1.22, 2.30 + i * .48, .02, 'locker', .015)
        box(.02, .05, .12, .985, 2.42 + i * .48, .48, 'metal', .004); [box(.012, .22, .015, .988, 2.26 + i * .48, .72 + j * .035, 'dark', .002) for j in range(3)]
    box(.40, 1.5, .06, 1.26, 5.9, .42, 'metal'); box(.36, .5, .10, 1.27, 5.45, .48, 'white', .015); box(.05, .16, .05, 1.10, 5.45, .50, 'red', .004)
    box(.06, .5, .30, 1.42, 6.2, .55, 'screen', .01); box(.30, .30, .03, 1.24, 6.25, .48, 'dark', .008)
    for y in (5.2, 6.6):
        box(.36, .05, .42, 1.27, y, 0, 'frame', .01)
    # --- cabina di pilotaggio
    for sx in (1, -1):
        face_to([(sx * 1.5, 9, 0), (sx * 1.5, 10.6, 0), (sx * 1.5, 10.6, .5), (sx * 1.5, 9, .5)], 'ilow', (-sx, 0, 0))
        face_to([(sx * 1.5, 9, .5), (sx * 1.5, 9.95, .5), (sx * 1.5, 9.95, 1.0), (sx * 1.5, 9, 1.0)], 'iwall', (-sx, 0, 0))
        face_to([(sx * 1.5, 9, 1.0), (sx * 1.5, 9.95, 1.0), (sx * .95, 9.95, 1.36), (sx * .95, 9, 1.36)], 'iceil', (-sx, 0, -1))
        # dietro al finestrino laterale: davanzale, spalletta e tetto fino allo scafo
        face_to([(sx * 1.5, 9.95, .5), (sx * 1.5, 10.62, .5), (sx * 2.07, 10.62, .5), (sx * 2.12, 9.95, .5)], 'frame', (0, 0, 1))
        face_to([(sx * 1.5, 9.95, .5), (sx * 2.12, 9.95, .5), (sx * 2.0, 9.95, 1.05), (sx * 1.5, 9.95, 1.0)], 'frame', (0, 1, 0))
        face_to([(sx * 1.5, 10.6, 0), (sx * 1.5, 11.95, 0), (sx * 1.5, 11.95, .47), (sx * 1.5, 10.6, .5)], 'ilow', (-sx, 0, 0))
        box(.05, .60, .34, sx * 1.47, 9.45, .56, 'screen2' if sx > 0 else 'screen', .01); box(.05, .7, .10, sx * 1.47, 9.45, .38, 'dark', .008)
        # paratia verso la cabina passeggeri
        face_to([(sx * .5, 9, 0), (sx * 1.5, 9, 0), (sx * 1.5, 9, 1.0), (sx * .95, 9, 1.36), (sx * .5, 9, 1.36)], 'iwall', (0, 1, 0))
        box(.09, .07, 1.05, sx * .54, 9.02, 0, 'frame', .012)
        box(.70, .05, .40, sx * 1.0, 9.04, .30, 'dark', .01); [box(.05, .03, .03, sx * (.75 + k * .1), 9.075, .60 - (k % 2) * .08, 'green' if k % 3 else 'red', .003) for k in range(6)]
        # poltrone
        x = sx * 1.0
        box(.46, .46, .13, x, 10.35, .20, 'leather', .04); box(.46, .13, .50, x, 10.10, .28, 'leather', .045, (.16, 0, 0)); box(.26, .11, .15, x, 10.02, .78, 'leather', .04, (.16, 0, 0))
        cyl(.05, 0, .22, 'metal', x=x, z=10.32, axis='Z'); cyl(.18, .01, .05, 'dark', x=x, z=10.32, axis='Z')
        [box(.06, .32, .05, x + q * .26, 10.33, .40, 'seat', .012) for q in (1, -1)]
    face_to([(-.5, 9, 1.0), (.5, 9, 1.0), (.5, 9, 1.36), (-.5, 9, 1.36)], 'iwall', (0, 1, 0)); box(1.17, .07, .09, 0, 9.02, 1.0, 'frame', .012)
    face_to([(-.95, 9, 1.36), (.95, 9, 1.36), (.95, 10.95, 1.42), (-.95, 10.95, 1.42)], 'iceil', (0, 0, -1))
    for sx in (1, -1):
        face_to([(sx * .95, 9.95, 1.36), (sx * .95, 10.95, 1.42), (sx * 1.75, 10.6, 1.12), (sx * 1.99, 9.95, 1.05)], 'iceil', (-sx * .5, 0, -1))
        face_to([(sx * 1.5, 9.95, 1.0), (sx * .95, 9.95, 1.36), (sx * 1.99, 9.95, 1.05)], 'iceil', (0, 1, 0))
    box(1.1, .55, .06, 0, 10.35, 1.33, 'dark', .01); [box(.045, .045, .03, -.40 + (k % 9) * .1, 10.18 + (k // 9) * .14, 1.315, ('green', 'red', 'screen2', 'screen')[k * 7 % 4], .003) for k in range(27)]
    # plancia: piano inclinato di schermi, quadro basso, leve
    face_to([(-1.5, 11.0, 0), (1.5, 11.0, 0), (1.5, 11.0, .34), (-1.5, 11.0, .34)], 'dark', (0, -1, 0))
    face_to([(-1.5, 11.0, .34), (1.5, 11.0, .34), (1.5, 11.55, .46), (-1.5, 11.55, .46)], 'dark', (0, -1, 1))
    face_to([(-1.5, 11.55, .46), (1.5, 11.55, .46), (1.5, 11.95, .47), (-1.5, 11.95, .47)], 'frame', (0, 0, 1))
    an = math.atan2(.12, .55)
    for x, w, m in ((-1.0, .62, 'screen'), (0, .70, 'screen'), (1.0, .62, 'screen2')):
        box(w + .06, .40, .02, x, 11.29, .392, 'frame', .006, (an, 0, 0)); box(w, .33, .02, x, 11.29, .402, m, .004, (an, 0, 0))
    for x in (-.52, .52):
        [box(.035, .05, .02, x + (k % 2) * .07 - .035, 11.10 + (k // 2) * .07, .37 + (k // 2) * .015, ('red', 'green', 'screen2')[k % 3], .002) for k in range(8)]
    box(.34, .12, .24, 0, 11.02, .10, 'frame', .02); box(.06, .06, .16, -.08, 10.98, .30, 'metal', .01, (.4, 0, 0)); box(.06, .06, .16, .08, 10.98, .30, 'metal', .01, (.4, 0, 0)); box(.09, .08, .05, -.08, 10.93, .44, 'red', .01); box(.09, .08, .05, .08, 10.93, .44, 'orange', .01)
    for x in (-1.0, 1.0):
        cyl(.03, 10.80, 11.05, 'metal', x=x, z=.36); box(.30, .05, .05, x, 10.80, .36, 'seat', .015); [box(.05, .05, .14, x + q * .14, 10.80, .36, 'seat', .015) for q in (1, -1)]


def pad():
    s = 10.0
    poly([(-9, -4, 0), (9, -4, 0), (9, 17, 0), (-9, 17, 0)], [(0, 1, 2, 3)], 'belly')


def lights(inside, out):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .65, .85, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .10 if inside else .32

    def area(x, y, z, size, power, col=(1, .95, .86), rot=(0, 0, 0)):
        l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = power; l.color = col
        o = bpy.data.objects.new('a', l); o.location = (x, y, z); o.rotation_euler = rot; sc.collection.objects.link(o)
    if inside:
        for i in range(5):
            area(0, 1.9 + i * 1.3, 1.13, .3, 5.0)
        area(0, 10.0, 1.30, .5, 5.5, (.8, .9, 1)); area(0, 8.5, .96, .2, 1.6); area(0, 11.3, .60, .8, 1.6, (.4, .8, 1), (math.pi, 0, 0))
    else:
        for x in (-7, 0, 7):
            for y in (-3, 3.5, 10, 16):
                area(x, y, 3.0, 1.2, 62)
        area(0, -1.2, 1.1, .3, 5, (.9, 1, .9))
        for x, z in ((-1.36, 1.0), (1.36, 1.0), (-5, .74), (5, .74)):
            area(x, -.7 if z == 1.0 else .2, z, .5, 5, (.2, .6, 1), (-math.pi / 2, 0, 0))


# ------------------------------------------------------------------ colore
def mask_text(s, w, h, px):
    im = Image.new('L', (int(w * px), int(h * px)), 0); d = ImageDraw.Draw(im)
    size = int(h * px * .95)
    while True:
        f = ImageFont.truetype(FONT, size); b = d.textbbox((0, 0), s, font=f)
        if b[2] - b[0] <= im.width or size < 6: break
        size -= 2
    d.text(((im.width - b[2] + b[0]) / 2 - b[0], (im.height - b[3] + b[1]) / 2 - b[1]), s, font=f, fill=255)
    return np.asarray(im, np.float32) / 255


def stamp(col, sel, u, v, w, h, img, tint, k=1.0):
    """stampa una maschera sul piano (u, v) con angolo in 0,0; v verso l'alto"""
    H, W = img.shape
    x = (u / w * W); y = ((1 - v / h) * H)
    ok = sel & (u >= 0) & (u < w) & (v >= 0) & (v < h)
    a = np.zeros(sel.shape, np.float32)
    a[ok] = img[np.clip(y[ok].astype(int), 0, H - 1), np.clip(x[ok].astype(int), 0, W - 1)]
    col += (np.array(tint, np.float32) - col) * (a * k)[..., None]


def paint(pos, nor, mid, names, inside):
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    col = np.zeros(pos.shape, np.float32); emi = np.zeros_like(col)
    for i, n in enumerate(names):
        c, e = mb.SRC[n]; s = mid == i
        col[s] = c
        if e: emi[s] = np.array(c) * min(e, .95)
    for nm, k in (('lamp', 1.6), ('red', 1.2), ('green', 1.1)):
        if nm in names: emi[mid == names.index(nm)] = np.array(mb.SRC[nm][0]) * k
    if 'thrust' in names:                     # cuore chiaro e bordo blu
        s = mid == names.index('thrust'); cx = np.where(np.abs(x) > 3, 5.0, 1.36); cz = np.where(np.abs(x) > 3, .74, 1.0)
        q = np.clip(np.hypot(np.abs(x) - cx, z - cz) / .28, 0, 1); emi[s] = (np.stack([.75 - .70 * q, .95 - .50 * q, 1.15 - .15 * q], -1) * (.88 + .12 * np.sin(q * 34))[..., None])[s]
    is_ = lambda *k: np.isin(mid, [names.index(q) for q in k if q in names])
    n1, n2, n3 = mb.noise(pos, 3.1, 1), mb.noise(pos, 11, 2), mb.noise(pos, 37, 3)
    side = np.abs(nor[..., 0]) > .55; topf = nor[..., 2] > .62
    if not inside:
        h = is_('hull')
        lower = h & (z < .30) & side
        col[lower] = (.11, .14, .21)
        band = h & side & (z > .60) & (z < .70) & (np.abs(x) < 3)
        col[band] = (.76, .27, .04)
        band2 = h & side & (z > .72) & (z < .74) & (np.abs(x) < 3); col[band2] = (.11, .14, .21)
        # ali: fascia arancione e zona calpestabile scura
        wing = h & topf & (np.abs(x) > 2.5) & (np.abs(x) < 4.5)
        col[wing & (np.abs(y - (8.2 - (np.abs(x) - 2.25) * 1.09) + .55) < .16)] = (.76, .27, .04)
        fin = h & (z > 1.95) & (np.abs(x) > 1.4); col[fin & (z > 2.12) & (z < 2.24)] = (.76, .27, .04)
        gond = h & (np.abs(x) > 4.3); col[gond & (y > 3.2) & (y < 3.5)] = (.76, .27, .04); col[gond & (y > 6.75)] = (.11, .14, .21)
        noseb = h & (y > 13.3); col[noseb] = (.13, .14, .17)
        # nero opaco davanti ai vetri, contro i riflessi
        col[h & topf & (y > 11.8) & (y < 13.3) & (np.abs(x) < .8)] = (.10, .11, .13)
        # scritte
        T = mask_text('KESTREL', 2.5, .26, 220); T2 = mask_text('STAR 07', 1.3, .20, 220); SM = mask_text('RESCUE', .5, .07, 260)
        for sx in (1, -1):
            sel = h & side & (nor[..., 0] * sx > .3) & (np.abs(x) < 3)
            u = (y - 5.9) if sx > 0 else (8.4 - y)
            stamp(col, sel, u, z - .33, 2.5, .24, T, (.12, .15, .22))
            u2 = (y - 8.05) if sx > 0 else (9.35 - y)
            stamp(col, sel, u2, z - 1.06, 1.3, .17, T2, (.12, .15, .22))
            stamp(col, sel, (y - 4.0) if sx > 0 else (4.5 - y), z - .52, .5, .06, SM, (.70, .1, .05))
        w2 = mask_text('07', 1.5, 1.2, 160)
        for cx in (-3.5, 3.5):
            stamp(col, wing, x - cx + .6, y - 3.4, 1.2, 1.2, w2, (.12, .15, .22))
        # portellone: bande gialle e nere sulla rampa e intorno al vano
        r = is_('metal') & (y < -.03) & (np.abs(x) < .56) & (z < .06)
        chev = ((y * 3 + np.abs(x) * 3) % 1) < .5
        col[r] = (.23, .24, .27); col[r & (np.abs(x) > .40)] = np.where(chev[r & (np.abs(x) > .40)][:, None], (.72, .48, .03), (.05, .05, .05))
        tl = is_('tail'); hz = tl & (np.abs(x) < .80) & (z < 1.26); col[hz] = np.where((((x + z) * 5) % 1 < .5)[hz][:, None], (.72, .48, .03), (.05, .05, .055))
        fr = is_('orange') & (y < .05) & (y > -.2); col[fr] = (.70, .25, .04)
        # fughe tra i pannelli e rivetti
        sh = is_('hull', 'belly', 'tail') & ~(tl & hz)
        a = np.where(topf, x, z)
        ly = mb.lines(y, .92, .2); la = mb.lines(a, .46, .10); L = np.maximum(ly, la)
        cell = mb.hash2(np.floor((y - .2) / .92 + .5), np.floor((a - .1) / .46 + .5) + topf * 9)
        col[sh] *= (.88 + .22 * cell)[sh][:, None]
        # mezze fughe solo in alcuni pannelli
        L = np.maximum(L, mb.lines(y, .92, .66) * (cell > .62))
        col[sh] *= (1 - .55 * L)[sh][:, None]
        edge = np.clip(1 - np.abs(np.abs((y - .2 + .46) % .92 - .46) - .022) / .010, 0, 1); col[sh] += (.05 * edge)[sh][:, None]
        rv = (np.abs((a * 16) % 1 - .5) < .17) & (np.abs(np.abs((y - .2 + .46) % .92 - .46) - .045) < .010)
        col[sh & rv] *= .62
        # sporco: colature in basso, fuliggine vicino agli ugelli
        dirt = np.clip((n1 - .42) * 1.6 + (.55 - z) * .5, 0, .55); col[sh] *= (1 - .55 * dirt)[sh][:, None]
        streak = np.clip(mb.noise(np.stack([x * .2, y * 6, z * .35], -1), 4, 9) - .55, 0, 1) * 1.2; col[sh & side] *= (1 - .5 * streak)[sh & side][:, None]
        soot = np.clip(.9 - y / 1.1, 0, .7) * (np.abs(x) > .85); col[is_('hull', 'tail', 'metal') & (y > -.7) & (y < 1.2)] *= (1 - .7 * soot)[is_('hull', 'tail', 'metal') & (y > -.7) & (y < 1.2)][:, None]
        chips = (n3 > .72) & (n1 > .55); col[sh & chips] = col[sh & chips] * .4 + np.array((.30, .31, .33)) * .6
        win = is_('win'); gl = np.clip(.5 + .5 * np.sin((y + z * 1.3) * 7), 0, 1) ** 6; emi[win] += (gl[win][:, None] * np.array((.10, .16, .20))) + np.array((.10, .085, .05)) * (n1[win] > .5)[:, None]
    else:
        fl = is_('ifloor'); d = np.maximum(mb.lines(x + .5, 1.0, 0, .014), mb.lines(y, 1.0, 0, .014)); gr = (np.sin((x + y) * 58) * np.sin((x - y) * 58) > .55)
        col[fl] *= (.95 + .25 * gr)[fl][:, None]; col[fl] *= (1 - .6 * d)[fl][:, None]; run = fl & (np.abs(x) < .40); col[run] *= 1.25; col[run & (np.abs(np.abs(x) - .38) < .012)] = (.55, .22, .04)
        iw = is_('iwall', 'iceil'); a = np.where(np.abs(nor[..., 2]) > .5, x, z); L = np.maximum(mb.lines(y, 1.0, .5, .008), mb.lines(a, .30, .15, .007)); col[iw] *= (1 - .45 * L)[iw][:, None]
        rv = (np.abs((y * 10) % 1 - .5) < .13) & (np.abs((a - .15 + .15) % .30 - .15 + .115) < .009); col[iw & rv] *= .55
        lw = is_('ilow'); col[lw] *= (1 - .5 * mb.lines(y, .25, 0, .010))[lw][:, None]
        lk = is_('locker'); col[lk & (np.abs(((y - 2.06) % .48) - .24) > .225) & (x > 1)] *= .5; col[lk] *= (.92 + .16 * mb.hash2(np.floor((y - 2.06) / .48), 0 * y))[lk][:, None]
        cl = is_('cloth', 'leather'); col[cl] *= (.85 + .3 * n3)[cl][:, None]; col[is_('leather') & (np.abs((x * 9) % 1 - .5) < .06)] *= .55
        # schermi: griglie, grafici, testo finto
        for nm, tint in (('screen', (.15, .85, 1.0)), ('screen2', (1.0, .60, .12))):
            s = is_(nm)
            u = np.where(np.abs(nor[..., 0]) > .7, y, x); v = np.where(np.abs(nor[..., 2]) > .7, y, z)
            g = np.maximum(mb.lines(u, .055, 0, .003), mb.lines(v, .055, 0, .003)) * .30
            wave = np.exp(-((v * 1.0 - np.round(v / .30) * .30 - .05 * np.sin(u * 37) * np.sin(u * 11)) / .007) ** 2)
            row = ((v * 48) % 1 < .5) & (mb.hash2(np.floor(u * 70), np.floor(v * 48)) > .45) & (((u + 5) % .62) < .16)
            val = .08 + g + .9 * wave + .75 * row
            emi[s] = (val[..., None] * np.array(tint, np.float32) * 1.1)[s]; col[s] = .02
        # numeri di servizio
        T = mask_text('EXIT', .4, .12, 260); stamp(col, is_('iwall') & (nor[..., 1] > .7) & (y < 1.1), x + .22, z - 1.065, .44, .10, T, (.60, .05, .03))
        T = mask_text('KESTREL 07', .8, .10, 260); stamp(col, is_('iwall') & (nor[..., 1] < -.7) & (y > 7.9), x + .42, z - 1.065, .84, .11, T, (.12, .15, .22))
        dirt = np.clip((n1 - .45) * 1.2 + (.25 - z) * .5, 0, .4); k = mid >= 0; col[k] *= (1 - .5 * dirt)[k][:, None]
    k = mid >= 0
    col[k] *= (.93 + .14 * n2)[k][:, None]
    return col, emi


def paint_pad(size_x, size_y, li):
    """piazzola: cemento lucidato con segni a terra (18 x 21 caselle); restituisce rgb"""
    H, W = size_y, size_x; px = W / 18.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); x = (xx + .5) / px - 9; y = 17 - (yy + .5) / px
    pos = np.stack([x, y, x * 0], -1)
    n1, n2, n3 = mb.noise(pos, .8, 4), mb.noise(pos, 5, 5), mb.noise(pos, 28, 6)
    col = np.full((H, W, 3), (.155, .165, .185), np.float32)
    col *= (.82 + .30 * n1 + .10 * n3)[..., None]
    L = np.maximum(mb.lines(x, 1.0, 0, .018), mb.lines(y, 1.0, 0, .018)); col *= (1 - .5 * L)[..., None]
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); X = lambda v: (v + 9) * px; Y = lambda v: (17 - v) * px
    r = lambda a, b, c, e, f=255: d.rectangle([X(min(a, c)), Y(max(b, e)), X(max(a, c)), Y(min(b, e))], fill=f)
    # contorno della piazzola con angoli tagliati, asse centrale verso il portellone dell'hangar
    pts = [(-7.6, -1.6), (-6.2, -3.0), (6.2, -3.0), (7.6, -1.6), (7.6, 12.6), (4.0, 16.0), (-4.0, 16.0), (-7.6, 12.6)]
    d.line([(X(a), Y(b)) for a, b in pts + pts[:2]], fill=255, width=int(.10 * px), joint='curve')
    pts2 = [(a * .965, 6.5 + (b - 6.5) * .97) for a, b in pts]; d.line([(X(a), Y(b)) for a, b in pts2 + pts2[:2]], fill=170, width=int(.03 * px), joint='curve')
    for i in range(6): r(-.06, 14.7 + i * .42, .06, 14.95 + i * .42)
    for sx in (1, -1):
        for i in range(4): d.line([(X(sx * .7), Y(-1.8 - i * .30)), (X(sx * .25), Y(-2.05 - i * .30))], fill=230, width=int(.08 * px))
        r(sx * .72, -.1, sx * .76, -1.65)
    yel = np.asarray(im, np.float32) / 255
    f = ImageFont.truetype(FONT, int(1.15 * px)); im2 = Image.new('L', (W, H), 0); d2 = ImageDraw.Draw(im2); d2.text((X(-7.1), Y(-.2)), '07', font=f, fill=255); d2.text((X(5.3), Y(-.2)), '07', font=f, fill=255)
    f = ImageFont.truetype(FONT, int(.30 * px)); d2.text((X(-7.0), Y(12.2)), 'KEEP CLEAR', font=f, fill=235); d2.text((X(4.9), Y(12.2)), 'JET BLAST', font=f, fill=235)
    wh = np.asarray(im2, np.float32) / 255
    wear = np.clip(1.25 - 1.3 * np.clip(n2 - .35, 0, 1) - .8 * (n3 > .68), 0, 1)
    col += (np.array((.70, .46, .04)) - col) * (yel * wear * .9)[..., None]; col += (np.array((.62, .63, .62)) - col) * (wh * wear * .8)[..., None]
    oil = sum(np.clip(1 - np.hypot(x - a, (y - b) * 1.2) / (c * (.8 + .5 * n2)), 0, 1) for a, b, c in ((-5, 1.2, 1.0), (5.2, 2.1, .8), (1.4, -1.3, .9), (-1.6, -1.6, .7), (3.2, 10.5, .5))); col *= (1 - .55 * np.clip(oil * 1.6, 0, 1))[..., None]
    # il ponte interno copre la piazzola; sotto la nave resta l'ombra calcolata
    return mb.tone(col * li * 1.0)


def preview(files, out):
    """giro di viste con la texture finita, senza altre luci"""
    mb.reset(); sc = bpy.context.scene
    w = bpy.data.worlds.new('w'); sc.world = w
    d = np.load(os.path.join(mb.DATA, 'ship.npz'))
    for part, tex in files:
        P, uv = d['P_' + part], d['uv_' + part]
        me = bpy.data.meshes.new(part); me.from_pydata(P.reshape(-1, 3).tolist(), [], np.arange(len(P) * 3).reshape(-1, 3).tolist())
        me.uv_layers.new().data.foreach_set('uv', uv.reshape(-1)); o = bpy.data.objects.new(part, me); sc.collection.objects.link(o)
        m = bpy.data.materials.new(part); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); m.use_backface_culling = True
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(mb.MOD, 'hd', tex + '.png')); e = nt.nodes.new('ShaderNodeEmission'); u = nt.nodes.new('ShaderNodeOutputMaterial')
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); g = nt.nodes.new('ShaderNodeNewGeometry')
        nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(e.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], u.inputs[0]); me.materials.append(m)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = 800, 450; sc.cycles.transparent_max_bounces = 32
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .03; cam.angle = math.radians(85)
    from mathutils import Vector as V
    views = [((7.5, -3.5, .9), (0, 5, .9)), ((-6.5, 14, 1.3), (0, 6, .7)), ((0, -5, .5), (0, 3, .9)), ((9, 8, .5), (0, 6, .9)), ((0, 1.3, .5), (0, 9, .6)), ((0, 7.7, .5), (0, 1, .55)), ((0, 9.25, .5), (0, 13, .5)), ((.0, 10.5, .5), (-1.2, 13, .45))]
    ims = []
    for i, (a, b) in enumerate(views):
        co.location = a; co.rotation_euler = (V(b) - V(a)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'/tmp/s/v{i}.png'; bpy.ops.render.render(write_still=True); ims.append(cv2.imread(f'/tmp/s/v{i}.png'))
    cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + 2]) for i in range(0, 8, 2)]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--samples', type=int, default=48); ap.add_argument('--size', type=int, default=2048); ap.add_argument('--preview'); ap.add_argument('--only-preview', action='store_true')
    a = ap.parse_args()
    files = [('out', 'mesh_ship_out'), ('in', 'mesh_ship_in'), ('pad', 'mesh_ship_pad')]
    if not a.only_preview:
        out = {}
        for part, build, inside, size in (('out', exterior, False, a.size), ('in', interior, True, a.size)):
            mb.reset(); mats(); build(); P, Nn, I, names = mb.gather()
            print(part, len(P), 'triangoli')
            if part == 'out':
                nose_keep = P.copy()
            lights(inside, None)
            P, Nn, I, _ = mb.prune(P, Nn, I, names)
            o, uv, k = mb.unwrap(P, I, names, size); print('  uv max', k)
            if not inside:                    # pavimento dell'hangar per i rimbalzi
                pad(); bpy.context.scene.objects[-1].location.z = -.004
           
            for ob in bpy.context.scene.objects: ob.select_set(ob == o)
            bpy.context.view_layer.objects.active = o
            li = mb.light(o, size // 2, a.samples)
            li = cv2.resize(li, (size, size), interpolation=cv2.INTER_LINEAR)
            pos, nor, mid = mb.raster(P, Nn, I, uv, size)
            li = mb.clean_light(li, mid >= 0)
            col, emi = paint(pos, nor, mid, names, inside)
            gain = 1.0
            rgb = mb.tone(col * li * gain) ; e = np.clip(emi, 0, 1.4) ** (1 / 2.2) * .92
            rgb = np.clip(np.maximum(rgb, 0) + e * (1 - .3 * rgb), 0, 1)
            mb.save_png('mesh_ship_' + part, mb.fill_edges(rgb, mid >= 0))
            out['P_' + part] = P; out['uv_' + part] = uv
            if part == 'out':
                # luce sulla piazzola: la nave fa ombra
                for ob in list(bpy.context.scene.objects):
                    if ob.type == 'MESH' and ob != o: bpy.data.objects.remove(ob)
                pp = poly([(-9, -4, 0), (9, -4, 0), (9, 17, 0), (-9, 17, 0)], [(0, 1, 2, 3)], 'belly'); u = pp.data.uv_layers.new(); u.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
                for ob in bpy.context.scene.objects: ob.select_set(ob == pp)
                bpy.context.view_layer.objects.active = pp
                lp = mb.light(pp, 768, a.samples * 2); lp = cv2.bilateralFilter(np.sqrt(np.clip(lp, 0, 9)), 9, .2, 3) ** 2
                W, H = 1755, 2048
                mb.save_png('mesh_ship_pad', paint_pad(W, H, cv2.resize(lp, (W, H), interpolation=cv2.INTER_CUBIC)))
        q = np.array([[-9, -4, .013], [9, -4, .013], [9, 17, .013], [-9, 17, .013]], np.float32); t = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
        out['P_pad'] = q[[[0, 1, 2], [0, 2, 3]]]; out['uv_pad'] = t[[[0, 1, 2], [0, 2, 3]]]
        os.makedirs(mb.DATA, exist_ok=True); np.savez_compressed(os.path.join(mb.DATA, 'ship.npz'), **out)
    if a.preview:
        preview(files, a.preview)
    print('NAVE OK')


if __name__ == '__main__':
    main()
