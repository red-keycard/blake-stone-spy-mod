"""Renderer SDF v2 per le armi in prima persona.

Differenze rispetto a sdf_render:
  * gruppi con unione morbida (smooth-min): mani, dita e polsi diventano un'unica
    superficie organica invece di blocchi accostati;
  * luce principale + controluce + occlusione ambientale approssimata;
  * telecamera "da tiratore": occhio nell'origine, sguardo lungo +z, si renderizza
    solo una finestra (in basso al centro) dello schermo virtuale 320x130 del gioco,
    con i pixel VGA alti 1.2 volte la larghezza.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import math

import numpy as np

from sdf_render import Shape, normalize, rot_x, rot_y, rot_z, sd_round_box, sd_capsule, sd_cyl_z, sd_tapered_capsule

VIEW_W, VIEW_H = 320, 130
PIXEL_ASPECT = 1.2
HFOV = 96.0


class G(Shape):
    """Shape con gruppo di unione morbida (k = raggio di raccordo)."""

    def __init__(self, fn, color, spec=0.2, shine=12, pos=(0, 0, 0), rot=None, group=None, k=0.0, **kw):
        super().__init__(fn, color, spec, shine, pos, rot, **kw)
        self.group = group
        self.k = k


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def scene_dist(shapes, p):
    d = np.full(len(p), 1e9)
    mat = np.full(len(p), -1)
    groups = {}
    for i, s in enumerate(shapes):
        if s.subtract:
            continue
        di = s.dist(p)
        g = getattr(s, 'group', None)
        if g is not None:
            if g in groups:
                gd, gm, k = groups[g]
                better = di < gd
                gm = np.where(better, i, gm)
                groups[g] = (smin(gd, di, max(k, s.k)), gm, max(k, s.k))
            else:
                groups[g] = (di, np.full(len(p), i), s.k)
            continue
        better = di < d
        d = np.where(better, di, d)
        mat = np.where(better, i, mat)
    for gd, gm, _ in groups.values():
        better = gd < d
        d = np.where(better, gd, d)
        mat = np.where(better, gm, mat)
    for s in shapes:
        if s.subtract:
            d = np.maximum(d, -s.dist(p))
    return d, mat


def render_view(shapes, x0, y0, w, h, ss=3, steps=110, pitch=0.0,
                light=(-0.45, 0.75, -0.55), rim=(0.8, 0.3, 0.6), vw=None, vh=None, hfov=None, raw=False):
    """Renderizza la finestra [x0, x0+w) x [y0, y0+h) dello schermo virtuale vw x vh."""
    vw = vw or VIEW_W
    vh = vh or VIEW_H
    f = (vw / 2) / math.tan(math.radians(hfov or HFOV) / 2)
    xs = x0 + (np.arange(w * ss) + 0.5) / ss - vw / 2
    ys = (vh / 2 - (y0 + (np.arange(h * ss) + 0.5) / ss)) * PIXEL_ASPECT
    xx, yy = np.meshgrid(xs, ys)
    dirs = np.stack([xx, yy, np.full_like(xx, f)], axis=-1).reshape(-1, 3)
    dirs = normalize(dirs @ rot_x(pitch).T)
    cam = np.zeros(3)
    n = len(dirs)
    t = np.full(n, 1.0)
    hit = np.zeros(n, bool)
    alive = np.ones(n, bool)
    for _ in range(steps):
        idx = np.nonzero(alive)[0]
        if len(idx) == 0:
            break
        p = cam + dirs[idx] * t[idx, None]
        d, _ = scene_dist(shapes, p)
        t[idx] += d * 0.9
        hh = d < 0.004
        hit[idx[hh]] = True
        alive[idx[hh]] = False
        alive[idx[t[idx] > 400]] = False
    color = np.zeros((n, 3))
    hidx = np.nonzero(hit)[0]
    if len(hidx):
        p = cam + dirs[hidx] * t[hidx, None]
        e = 0.01
        nrm = np.zeros_like(p)
        for k in range(3):
            o = np.zeros(3); o[k] = e
            nrm[:, k] = scene_dist(shapes, p + o)[0] - scene_dist(shapes, p - o)[0]
        nrm = normalize(nrm)
        _, mat = scene_dist(shapes, p)
        # occlusione ambientale: quanto spazio libero c'e' lungo la normale
        ao = np.ones(len(p))
        for i, step in enumerate((0.25, 0.6, 1.2)):
            dd = scene_dist(shapes, p + nrm * step)[0]
            ao -= (step - np.clip(dd, 0, step)) / step * (0.35 / (i + 1))
        ao = np.clip(ao, 0.35, 1)
        L = normalize(np.array(light, float))
        R = normalize(np.array(rim, float))
        diff = np.clip(nrm @ L, 0, 1)
        wrap = np.clip((nrm @ L + 0.35) / 1.35, 0, 1)
        rim_l = np.clip(nrm @ R, 0, 1) ** 2 * 0.35
        sky = 0.5 + 0.5 * nrm[:, 1]
        view = -dirs[hidx]
        half = normalize(L + view)
        base = np.array([shapes[m].color for m in mat])
        spec_k = np.array([shapes[m].spec for m in mat])
        shine = np.array([shapes[m].shine for m in mat])
        spec = spec_k * np.clip(np.sum(nrm * half, axis=-1), 0, 1) ** shine * (diff > 0)
        fres = (1 - np.clip(np.sum(nrm * view, axis=-1), 0, 1)) ** 3 * 0.15
        light_k = (0.22 + 0.12 * sky) * ao + 0.55 * diff * (0.5 + 0.5 * ao) + 0.2 * wrap + rim_l
        col = base * light_k[:, None] + (spec + fres * spec_k)[:, None]
        emis = np.array([shapes[m].emissive for m in mat])
        col[emis] = base[emis]
        color[hidx] = col
        basec = np.zeros((n, 3))
        basec[hidx] = base
        basec[hidx[emis]] = -1.0
        render_view.last_base = basec
    else:
        render_view.last_base = np.zeros((n, 3))
    H, W = h * ss, w * ss
    if raw:
        tt = np.where(hit, t, np.inf).reshape(H, W)
        return color.reshape(H, W, 3), hit.reshape(H, W), tt, render_view.last_base.reshape(H, W, 3)
    img = color.reshape(H, W, 3)
    alpha = hit.reshape(H, W).astype(float)
    img = img.reshape(h, ss, w, ss, 3)
    alpha = alpha.reshape(h, ss, w, ss)
    a = alpha.mean(axis=(1, 3))
    rgb = (img * alpha[..., None]).sum(axis=(1, 3)) / np.maximum(alpha.sum(axis=(1, 3)), 1e-9)[..., None]
    bc = render_view.last_base.reshape(h, ss, w, ss, 3)[:, ss // 2, :, ss // 2]
    render_view.base_img = bc
    return np.clip(rgb, 0, 1), a


def project(pt, pitch=0.0):
    """Punto 3D (spazio occhio) -> coordinate dello schermo virtuale."""
    p = np.array(pt, float) @ rot_x(pitch)
    f = (VIEW_W / 2) / math.tan(math.radians(HFOV) / 2)
    return VIEW_W / 2 + p[0] * f / p[2], VIEW_H / 2 - p[1] * f / p[2] / PIXEL_ASPECT


# ----------------------------------------------------------------------------------
# Mani e braccia
# ----------------------------------------------------------------------------------
GLOVE = (176, 134, 92)       # guanto tattico color sabbia
GLOVE_PAD = (90, 60, 28)     # rinforzi sulle nocche
GLOVE_D = (150, 110, 70)
SLEEVE = (34, 62, 96)        # manica della tuta di Blake
CUFF = (24, 28, 34)


def _chain(start, direction, bend_axis, lengths, angles, radii):
    """Segmenti di un dito: ogni falange ruota di angles[i] attorno a bend_axis."""
    segs = []
    p = np.array(start, float)
    d = normalize(np.array(direction, float))
    ax = normalize(np.array(bend_axis, float))
    for L, a, (r0, r1) in zip(lengths, angles, radii):
        # rotazione di Rodrigues
        c, s = math.cos(a), math.sin(a)
        d = d * c + np.cross(ax, d) * s + ax * (ax @ d) * (1 - c)
        q = p + d * L
        segs.append((p.copy(), q.copy(), r0, r1))
        p = q
    return segs


def hand(s, group, M, origin, curl=1.0, thumb='wrap', left=False, fist=0.0, spread=1.0,
         forearm=(0.0, -0.35, -1.0), forearm_len=40.0, glove=GLOVE, forearm_world=None):
    """Mano guantata con polso e avambraccio.

    Spazio locale della mano: origine al centro del palmo; +z verso le dita,
    +y dorso della mano, +x verso il mignolo per la destra (verso il pollice per la sinistra
    e' -x specchiato). M: matrice 3x3 che orienta la mano nello spazio occhio.
    curl: piegatura delle dita (1 = pugno attorno a un'impugnatura di ~3 cm).
    """
    M = np.array(M, float)
    o = np.array(origin, float)
    sx = -1.0 if left else 1.0

    def W(v):
        return o + M @ np.array(v, float)

    def cap_world(a, b, r0, r1, color, spec=0.12, shine=8):
        a, b = W(a), W(b)
        s.append(G(lambda p, a=a, b=b, r0=r0, r1=r1: sd_tapered_capsule(p, a, b, r0, r1), color, spec, shine,
                   group=group, k=0.9))

    # palmo: box arrotondato orientato
    s.append(G(lambda p: sd_round_box(p, (4.1, 1.5, 4.4), 1.4), glove, 0.12, 8, pos=o, rot=M, group=group, k=1.1))
    # rinforzo sulle nocche (dorso)
    s.append(G(lambda p: sd_round_box(p, (3.6, 0.5, 1.0), 0.45), GLOVE_PAD, 0.18, 10,
               pos=W((0, 1.45, 3.6)), rot=M, group=group, k=0.4))
    # quattro dita (indice verso il pollice)
    fingers = [(-2.9, 4.6, 0.97), (-0.95, 4.9, 1.0), (0.95, 4.7, 0.95), (2.8, 4.1, 0.85)]
    for i, (fx, fz, scale) in enumerate(fingers):
        fx *= sx
        lens = [3.9 * scale, 2.5 * scale, 2.0 * scale]
        c = curl * (1.0 + 0.08 * i)
        ang = [math.radians(a) for a in (20 + 55 * c + 30 * fist, 75 * c + 15 * fist, 55 * c)]
        dir_ = (fx * 0.03 * spread, 0, 1)
        segs = _chain((fx, 0.2, fz), dir_, (1, 0, 0), lens, ang,
                      [(1.0, 0.92), (0.92, 0.85), (0.85, 0.78)])
        for (a, b, r0, r1) in segs:
            cap_world(a, b, r0 * scale, r1 * scale, glove)
    # pollice: parte dal lato indice, alla base del palmo
    tx = -4.0 * sx
    if thumb == 'wrap':
        segs = _chain((tx, -0.6, -1.5), (-0.5 * sx, -0.25, 1.0), (0, 1, 0), [3.6, 2.8, 2.2],
                      [math.radians(a) * sx for a in (25, 30, 25)], [(1.3, 1.15), (1.15, 1.0), (1.0, 0.9)])
    else:  # pollice disteso lungo l'arma
        segs = _chain((tx, 0.3, -1.0), (-0.15 * sx, 0.25, 1.0), (0, 1, 0), [3.8, 3.0, 2.4],
                      [math.radians(a) * sx for a in (8, 6, 4)], [(1.3, 1.15), (1.15, 1.0), (1.0, 0.9)])
    for (a, b, r0, r1) in segs:
        cap_world(a, b, r0, r1, glove)
    # polso
    cap_world((0, 0, -3.5), (0, 0, -8.0), 3.1, 2.9, GLOVE_D)
    # manica: polsino + avambraccio (gruppo a parte, bordo netto)
    fa = normalize(np.array(forearm, float))
    w0 = W((0, 0, -8.5))
    dirw = M @ fa if forearm_world is None else normalize(np.array(forearm_world, float))
    c0, c1 = w0, w0 + dirw * 1.6
    s.append(G(lambda p, a=c0, b=c1: sd_tapered_capsule(p, a, b, 3.3, 3.6), CUFF, 0.1, 6))
    a0, a1 = c1, c1 + dirw * forearm_len
    s.append(G(lambda p, a=a0, b=a1: sd_tapered_capsule(p, a, b, 3.9, 5.2), SLEEVE, 0.08, 6,
               group=group + '_sleeve', k=0.6))
    # pieghe della manica
    for k in range(3):
        q = a0 + dirw * (6 + k * 7)
        s.append(G(lambda p, q=q: np.linalg.norm(p - q, axis=-1) - 4.3 - 0.3 * k, SLEEVE, 0.08, 6,
                   group=group + '_sleeve', k=2.5))


def look_at_matrix(fwd, up_hint):
    """Matrice le cui colonne sono gli assi locali x, y, z nello spazio occhio."""
    z = normalize(np.array(fwd, float))
    x = normalize(np.cross(np.array(up_hint, float), z))
    y = np.cross(z, x)
    return np.stack([x, y, z], axis=1)


# ----------------------------------------------------------------------------------
# Conversione alla palette del gioco in spazio Lab (percettivo) + contorno + salvataggio
# ----------------------------------------------------------------------------------
def _lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


_PAL = None


def palette():
    global _PAL
    if _PAL is None:
        import re
        src = open(paths.VGAPAL).read()
        vals = [int(v, 0) for v in re.findall(r'0x[0-9A-Fa-f]+|\b\d+\b', src[src.index('{'):])][:768]
        _PAL = np.array(vals, float).reshape(256, 3) * 4
    return _PAL


RAMPS = {'skin': list(range(208, 224)), 'slate': list(range(224, 240)), 'grey': list(range(1, 16)) + list(range(160, 176)),
         'teal': list(range(112, 128)), 'orange': list(range(32, 48)), 'red': list(range(16, 32))}


def _ramp_for(base):
    """Sceglie la scala di colori della palette adatta al materiale (colore base 0..1)."""
    if base[0] < 0:
        return None                      # emissivo: palette libera
    r, g, b = base * 255
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < 22:
        return 'grey'
    if b > r and b > g * 0.9 and r < g:
        return 'teal' if g > b * 0.85 else 'slate'
    if r > g > b and (r - b) > 60 and g > r * 0.62:
        return 'skin'
    if r > g > b and g > r * 0.35:
        return 'orange'
    if r > g and r > b:
        return 'red'
    return None


def quantize(rgb01, alpha, thr=0.45, dither=3.0, exclude=(), base=None):
    pal = palette()
    usable = [i for i in range(1, 256) if i not in exclude and i < 240]
    plab = _lab(pal[usable])
    h, w, _ = rgb01.shape
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.5) * dither
    img = rgb01 * 255 + np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    lab = _lab(np.clip(img, 0, 255)).reshape(-1, 3)
    d = ((lab[:, None, :] - plab[None]) ** 2 * np.array([1.0, 1.4, 1.4])).sum(-1)
    if base is not None:
        ramps = [_ramp_for(c) for c in base.reshape(-1, 3)]
        pos = {v: i for i, v in enumerate(usable)}
        for name, members in RAMPS.items():
            sel = np.array([rm == name for rm in ramps])
            if not sel.any():
                continue
            mask = np.full(len(usable), 1e9)
            for m in members:
                if m in pos:
                    mask[pos[m]] = 0.0
            d[sel] += mask[None]
    idx = np.array(usable)[np.argmin(d, axis=1)].reshape(h, w)
    idx[alpha < thr] = 0
    # contorno scuro sui bordi esterni
    black = usable[int(np.argmin(np.abs(plab[:, 0] - 4)))]
    opaque = idx != 0
    edge = np.zeros_like(opaque)
    edge[1:] |= opaque[:-1]; edge[:-1] |= opaque[1:]; edge[:, 1:] |= opaque[:, :-1]; edge[:, :-1] |= opaque[:, 1:]
    out = idx.copy()
    out[edge & ~opaque] = black
    return out


def save_bsm(idx, path_noext):
    import struct
    from PIL import Image
    h, w = idx.shape
    with open(path_noext + '.bsm', 'wb') as f:
        f.write(b'BSM1' + struct.pack('<HH', w, h) + idx.astype(np.uint8).tobytes())
    pal = palette().astype(np.uint8)
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = pal[idx]
    rgba[..., 3] = (idx != 0) * 255
    Image.fromarray(rgba).save(path_noext + '.png')
