"""Grafica per le ricariche: sprite <arma>_nomag, <arma>_mag e gfx/reload.txt (posizioni)."""
import math
import os
import sys

import numpy as np

import gen_guns2 as g
from gen_guns2 import S, cyl, box
from sdf2 import render_view, quantize, save_bsm
from sdf_render import rot_x, rot_z

SS = g.SS
W, H = g.FRAME_W, g.FRAME_H


def place(shapes):
    for sh in shapes:
        sh.pos = sh.pos + np.array([0.0, g.CAM_DY, g.CAM_DZ])
    return shapes


def crop_save(rgb, a, base, name):
    cols = np.nonzero((a >= 0.45).any(axis=0))[0]
    rows = np.nonzero((a >= 0.45).any(axis=1))[0]
    c = W // 2
    half = max(c - cols.min(), cols.max() + 1 - c) + 1
    x0, x1 = max(0, c - half), min(W, c + half)
    y0 = max(0, rows.min() - 1)
    save_bsm(quantize(rgb[y0:, x0:x1], a[y0:, x0:x1], base=base[y0:, x0:x1]), os.path.join(g.OUT_DIR, name))


def shell_shapes():
    """Cartuccia del fucile a pompa davanti alla finestra di caricamento."""
    s = []
    y = g.Y0
    s.append(S(lambda p: __import__('sdf_render').sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.7, -1.2, 2.6), (200, 40, 36), 0.4, 20, pos=(0, y - 4.4, 30.0)))
    s.append(S(lambda p: __import__('sdf_render').sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.74, -2.0, -1.1), (210, 170, 70), 0.8, 40, pos=(0, y - 4.4, 30.0)))
    for sh in s:
        sh.mag = True
    return s


ROLL = float(os.environ.get('ROLL', 0.75))
TILT = float(os.environ.get('TILT', 0.12))
LOWER = float(os.environ.get('LOWER', -3.0))
SHIFT = float(os.environ.get('SHIFT', 1.5))


POSE = {  # rollio, inclinazione, abbassamento, spostamento a destra, avanti
    'sfp': (0.55, 0.05, -8.0, 1.0, 4.0),
    'pdu': (0.6, 0.10, -6.0, 1.5, 0.0),
    'ion': (0.75, 0.12, -4.0, 1.5, 0.0),
    'rail': (0.75, 0.12, -4.0, 1.5, 0.0),
    'shotgun': (0.75, 0.12, -4.0, 1.5, 0.0),
}
CUR = None


def tilt_pose(shapes):
    """Arma inclinata di lato e un po' abbassata: si vede il pozzetto del caricatore."""
    roll, tilt, lower, shift, fwd = POSE.get(CUR, (ROLL, TILT, LOWER, SHIFT, 0.0))
    R = rot_x(-tilt) @ rot_z(-roll)
    piv = np.array([0.0, g.Y0 - 2.0, 30.0])
    for sh in shapes:
        sh.pos = (sh.pos - piv) @ R.T + piv + np.array([shift, -lower, fwd])
        sh.rot = R @ sh.rot
    return shapes


def reload_assets(prefix, scene_fn, extra=None):
    global CUR
    CUR = prefix
    shapes = scene_fn(0.0)
    if extra is not None:
        shapes = shapes + extra()
    # solo la mano destra: la sinistra e' fuori campo a prendere il caricatore nuovo
    shapes = [sh for sh in shapes if getattr(sh, 'marker', None) != 'left']
    for sh in shapes:
        if getattr(sh, 'marker', None) == 'right':
            sh.info = dict(sh.info, left_hidden=True)
    shapes = place(tilt_pose(shapes))
    mags = [sh for sh in shapes if getattr(sh, 'mag', False)]
    nomag = [sh for sh in shapes if not getattr(sh, 'mag', False)]
    # arma senza caricatore (con le braccia)
    rgb, a, base = g.render_with_arms(nomag, prefix + '_nomag')
    crop_save(rgb, a, base, prefix + '_nomag')
    rgb2, a2, base2 = g.render_with_arms(shapes, prefix + '_tilt')
    crop_save(rgb2, a2, base2, prefix + '_tilt')
    # profondita' di arma + braccia per sapere quale parte del caricatore si vede
    geo = [sh for sh in nomag if not hasattr(sh, 'marker')]
    _, _, t_geo, _ = render_view(geo, 0, 0, W, H, ss=SS, pitch=g.CAM_PITCH, vw=W, vh=H, hfov=g.CAM_FOV, raw=True)
    dpath = f'/tmp/arms_{prefix}_nomag_depth.npy'
    t_arms = np.load(dpath) if os.path.exists(dpath) else np.full_like(t_geo, np.inf)
    col, hit, t_mag, bm = render_view(mags, 0, 0, W, H, ss=SS, pitch=g.CAM_PITCH, vw=W, vh=H, hfov=g.CAM_FOV, raw=True)
    vis = hit & (t_mag < np.minimum(t_geo, t_arms))
    # riduzione
    c4 = col.reshape(H, SS, W, SS, 3)
    a4 = hit.astype(float).reshape(H, SS, W, SS)
    am = a4.mean(axis=(1, 3))
    rgbm = (c4 * a4[..., None]).sum(axis=(1, 3)) / np.maximum(a4.sum(axis=(1, 3)), 1e-9)[..., None]
    bmm = bm.reshape(H, SS, W, SS, 3)[:, SS // 2, :, SS // 2]
    rows = np.nonzero((am >= 0.45).any(axis=1))[0]
    cols = np.nonzero((am >= 0.45).any(axis=0))[0]
    r0, r1 = rows.min(), rows.max() + 1
    c0, c1 = cols.min(), cols.max() + 1
    idx = quantize(np.clip(rgbm[r0:r1, c0:c1], 0, 1), am[r0:r1, c0:c1], base=bmm[r0:r1, c0:c1])
    save_bsm(idx, os.path.join(g.OUT_DIR, prefix + '_mag'))
    vis_rows = np.nonzero(vis.any(axis=1))[0]
    top_vis = (vis_rows.min() // SS) if len(vis_rows) else r1
    # direzione di inserimento: asse lungo del caricatore proiettato sullo schermo (verso il basso)
    from sdf2 import project
    m0 = mags[0]
    ax = m0.rot @ np.array([0.0, -1.0, 0.0])
    p0 = project(m0.pos, g.CAM_PITCH)
    p1 = project(m0.pos + ax * 4.0, g.CAM_PITCH)
    # project() usa la telecamera del gioco: riscala alla telecamera delle armi
    d = np.array([p1[0] - p0[0], p1[1] - p0[1]])
    d = d / max(1e-6, np.linalg.norm(d))
    if d[1] < 0:
        d = -d
    w = c1 - c0
    dx = c0 + w // 2 - W // 2
    dyb = H - r1
    clip = H - top_vis
    print(prefix, 'mag', w, r1 - r0, 'dx', dx, 'dyb', dyb, 'clip', clip, 'dir', d, flush=True)
    return f'{prefix} {dx} {dyb} {clip} {int(round(d[0] * 100))} {int(round(d[1] * 100))}\n'


if __name__ == '__main__':
    which = os.environ.get('WHICH', 'rifle,sfp,ion,pdu,rail,shotgun').split(',')
    path = os.path.join(g.OUT_DIR, 'reload.txt')
    lines = {}
    if os.path.exists(path):
        for ln in open(path):
            if ln.strip():
                lines[ln.split()[0]] = ln
    for nm in which:
        try:
            if nm == 'shotgun':
                lines[nm] = reload_assets('shotgun', g.shotgun, extra=shell_shapes)
            else:
                lines[nm] = reload_assets(nm, getattr(g, nm))
        except Exception as e:
            print('ERRORE', nm, e, flush=True)
        with open(path, 'w') as f:
            f.writelines(lines.values())
    with open(path, 'w') as f:
        f.writelines(lines.values())
