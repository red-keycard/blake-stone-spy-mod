"""Monta i modelli 3D (tools/blender/meshes/*.npz) in un livello: la navetta e la sala alta dell'hangar.

    m = Mesh('a')                       # a = STAR Institute, b = Floating Fortress
    ship(lv, m, 31, 23, area)           # colonna centrale e riga della porta di coda + 1
    hall(lv, m, 14, 6, 49, 29, gate=(27, 36), windows=[(50, 14), ...], signs=[...])
    m.save(13)

Scrive maps/map_<n>.mesh e maps/map_<n>_cells.txt (formato in engine/src/bstone/src/bstone_mod_mesh.cpp).
"""
import os
import struct

import numpy as np

import levelkit
from levelkit import AREA, SPACE_H

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'blender', 'meshes')
TALL = 3.2


class Mesh:
    def __init__(self, variant):
        self.var = variant
        self.groups = {}
        self.cells = []
        self.kit = np.load(os.path.join(DATA, 'hangar.npz'))
        self.mark = set()
        self.pieces = {}                # nome -> (texture, vertici)
        self.inst = []                  # (etichetta, nome, r, w, origine)

    def add(self, P, uv, tex, tag=''):
        """P (T,3,3) in coordinate della mappa: x est, y sud, z su"""
        self.groups.setdefault((tag, tex), []).append(np.concatenate([P, uv], axis=2).astype(np.float32).reshape(-1, 5))

    def piece(self, name, origin, r, w, tag='', z=0.0):
        """un pezzo del kit: r = verso della X del pezzo, w = verso della sua Y (dentro la parete), in mappa"""
        if name not in self.pieces:
            self.pieces[name] = ('mesh_hangar_' + self.var, np.concatenate([self.kit['P_' + name], self.kit['uv_' + name]], axis=2).reshape(-1, 5))
        self.inst.append((tag, name, r, w, (origin[0], origin[1], z)))

    def quad(self, pts, tex, uv=((0, 0), (1, 0), (1, 1), (0, 1)), tag=''):
        """rettangolo visto di fronte: in basso a sinistra, in basso a destra, in alto a destra, in alto a sinistra"""
        p, t = np.array(pts, np.float32), np.array(uv, np.float32)
        k = [[0, 1, 2], [0, 2, 3]]
        self.add(p[k], t[k], tex, tag)

    def cell(self, kind, x0, y0, x1=None, y1=None):
        self.cells.append((kind, x0, y0, x0 if x1 is None else x1, y0 if y1 is None else y1))
        if kind != 'mesh':
            self.mark |= {(x, y) for x in range(x0, (x0 if x1 is None else x1) + 1) for y in range(y0, (y0 if y1 is None else y1) + 1)}

    def save(self, index):
        """pezzi (vertici compressi a 16 bit) + elenco di dove vanno messi"""
        d = os.path.join(levelkit._out(), 'maps')
        pieces, inst = dict(self.pieces), list(self.inst)
        for (tag, tex), v in self.groups.items():        # parti uniche: centrate, cosi' la compressione non perde precisione
            v = np.concatenate(v); c = np.round((v[:, :3].max(0) + v[:, :3].min(0)) / 2); c[2] = 0
            q = v.copy(); q[:, :3] -= c; name = f'u{len(pieces)}'
            pieces[name] = (tex, q); inst.append((tag, name, (1, 0), (0, 1), tuple(c)))
        names = list(pieces); n = 0
        with open(os.path.join(d, f'map_{index}.mesh'), 'wb') as f:
            f.write(b'BSM2' + struct.pack('<iii', 1, len(names), len(inst)))
            for k in names:
                tex, v = pieces[k]
                assert np.abs(v[:, :3]).max() < 32.0, k
                f.write(tex.encode().ljust(48, b'\0') + struct.pack('<i', len(v)))
                f.write(np.round(v[:, :3] * 1000).astype('<i2').tobytes() + np.round(np.clip(v[:, 3:], 0, 1) * 65535).astype('<u2').tobytes())
            for tag, k, r, w, o in inst:
                f.write(tag.encode().ljust(16, b'\0') + struct.pack('<i7f', names.index(k), *map(float, (*r, *w, *o)))); n += len(pieces[k][1]) // 3
        levelkit.write_lines(index, 'cells', [' '.join(map(str, c)) for c in self.cells])
        print(f'map_{index}.mesh: {n} triangoli, {len(names)} pezzi, {len(inst)} copie, {os.path.getsize(os.path.join(d, f"map_{index}.mesh")) // 1024} KB')


def ship(lv, m, cx, tail, area, lock=0, wall=1):
    """navetta con il muso a nord. cx = colonna centrale, tail = prima riga dietro la coda (dove c'e' la rampa)"""
    d = np.load(os.path.join(DATA, 'ship.npz'))
    for part, tex in (('out', 'mesh_ship_out'), ('in', 'mesh_ship_in'), ('pad', 'mesh_ship_pad')):
        P = d['P_' + part].copy()
        P[..., 0] += cx + .5
        P[..., 1] = tail - P[..., 1]
        m.add(P, d['uv_' + part], tex)
    t = tail
    lv.wall(cx - 2, t - 10, cx + 2, t - 1, wall)                 # scafo
    lv.area(cx - 1, t - 8, cx + 1, t - 2, area)                  # cabina
    lv.area(cx, t - 9, cx, t - 9, area)                          # arco
    lv.area(cx - 1, t - 11, cx + 1, t - 10, area)                # posto di pilotaggio
    lv.wall(cx - 2, t - 10, cx - 2, t - 10, wall); lv.wall(cx + 2, t - 10, cx + 2, t - 10, wall)
    lv.door(cx, t - 1, SPACE_H, lock)
    for q in (-2, 2):
        lv.area(cx + q, t - 11, cx + q, t - 11, area)            # finestrini laterali
        m.cell('glass', cx + q, t - 11)
    m.cell('glass', cx - 2, t - 12, cx + 2, t - 12)              # cruscotto e parabrezza
    m.cell('glass', cx - 1, t - 14, cx + 1, t - 13)              # muso
    m.cell('glass', cx, t - 15)
    for q in (-5, 5):
        m.cell('glass', cx + q, t - 7, cx + q, t - 1)            # gondole
    m.cell('glass', cx - 2, t, cx - 1, t); m.cell('glass', cx + 1, t, cx + 2, t)       # ugelli
    m.cell('block', cx - 1, t - 11); m.cell('block', cx + 1, t - 11)                   # poltrone
    m.cell('block', cx - 1, t - 6, cx - 1, t - 5)                # cuccetta
    m.cell('block', cx + 1, t - 4, cx + 1, t - 3)                # armadietti
    m.cell('block', cx + 1, t - 7, cx + 1, t - 6)                # postazione medica
    return dict(helm=(cx, t - 11), cabin=(cx, t - 5), ramp=(cx, t))


def clamps(m, cx, tail):
    """morse ai lati delle gondole: spariscono nel pavimento quando si sbloccano"""
    y = tail - 4
    m.piece('clamp', (cx + 6, y), (1, 0), (0, -1), 'clampE'); m.cell('glass', cx + 6, y)
    m.piece('clamp', (cx - 5, y + 1), (-1, 0), (0, 1), 'clampW'); m.cell('glass', cx - 6, y + 1)


def hall(lv, m, x0, y0, x1, y1, area, gate=None, windows=(), signs=()):
    """sala alta 3.2 caselle: le pareti, il soffitto e il portellone (a nord) sono modelli"""
    m.cell('mesh', x0, y0, x1, y1)
    side = {(0, -1): ((1, 0), lambda x, y: (x, y + 1)), (0, 1): ((-1, 0), lambda x, y: (x + 1, y)), (1, 0): ((0, 1), lambda x, y: (x, y)), (-1, 0): ((0, -1), lambda x, y: (x + 1, y + 1))}
    ring = [(x, y0 - 1, (0, -1), i) for i, x in enumerate(range(x0, x1 + 1))] + [(x, y1 + 1, (0, 1), i) for i, x in enumerate(range(x0, x1 + 1))]
    ring += [(x1 + 1, y, (1, 0), i) for i, y in enumerate(range(y0, y1 + 1))] + [(x0 - 1, y, (-1, 0), i) for i, y in enumerate(range(y0, y1 + 1))]
    for x, y, w, i in ring:
        r, org = side[w]
        v = int(lv.w[y, x])
        if gate and y == y0 - 1 and gate[0] <= x <= gate[1]:
            name = 'lintel'
        elif (x, y) in windows:
            name = 'wG'
            lv.w[y, x] = AREA + area
            m.cell('glass', x, y)
        elif 88 <= v <= 105:
            name = 'wD'
        else:
            assert v < 88, f'parete della sala aperta in {x},{y}'
            name = 'wN' if (x, y) in signs else 'wC' if i % 4 == 0 else ('wA', 'wB', 'wA')[(i + x) % 3]
        m.piece(name, org(x, y), r, w)
        if name in ('wA', 'wB', 'wC', 'wN', 'wD'):           # fondo scuro un filo piu' largo: niente fessure tra un pezzo e l'altro
            o, z0 = org(x, y), 1.0 if name == 'wD' else 0.0
            p = lambda u, z: (o[0] + u * r[0] + .012 * w[0], o[1] + u * r[1] + .012 * w[1], z)
            m.quad([p(-.02, z0), p(1.02, z0), p(1.02, TALL), p(-.02, TALL)], 'fl_grating')
    for y in range(y0, y1 + 1, 4):
        for x in range(x0, x1 + 1, 4):
            m.piece('ceil', (x, y), (1, 0), (0, -1))
    if gate:
        a, b = gate
        m.piece('gate', (a, y0), (1, 0), (0, -1), 'gate')
        # fuori: orlo della pista, spallette e panorama
        f = 'fl_deck'
        for x in range(a, b + 1):
            for y in (y0 - 1, y0 - 2):
                m.quad([(x, y + 1, .003), (x + 1, y + 1, .003), (x + 1, y, .003), (x, y, .003)], f)
        s = 'mesh_sky_' + m.var
        far = y0 - 3.0
        m.quad([(a - 5, far, -.75), (b + 6, far, -.75), (b + 6, far, 5.4), (a - 5, far, 5.4)], s)
        for x, p in ((a, 1), (b + 1, -1)):               # spessore del muro
            q = [(x, y0, 0), (x, y0 - 1, 0), (x, y0 - 1, 3.0), (x, y0, 3.0)]
            m.quad(q if p > 0 else [q[1], q[0], q[3], q[2]], 'fl_deckceil')


def stack(lv, m, x, y, kind=1, high=1, wall=1):
    """container 2 x 1; high = 2 per una pila"""
    lv.wall(x, y, x + 1, y, wall)
    for k in range(high):
        m.piece(f'cont{(kind + k - 1) % 2 + 1}', (x, y + 1), (1, 0), (0, -1), z=k * .96)


def tank(lv, m, x, y, wall=1):
    """serbatoio 2 x 2"""
    lv.wall(x, y, x + 1, y + 1, wall)
    m.piece('tank', (x, y), (1, 0), (0, -1))
