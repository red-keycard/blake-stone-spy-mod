"""Piccolo renderer a campi di distanza (SDF) per creare sprite "pre-renderizzati"
nello stile anni '90: si modella l'arma con forme semplici, si illumina,
poi si riduce alla risoluzione dello sprite e si converte alla palette del gioco."""
import math

import numpy as np


def normalize(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True).clip(1e-9)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


# --- primitive (p: array N x 3, coordinate locali) -------------------------------

def sd_round_box(p, b, r):
    q = np.abs(p) - (np.array(b) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(np.max(q, axis=-1), 0) - r


def sd_capsule(p, a, b, r):
    a, b = np.array(a, float), np.array(b, float)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[:, None] * ba, axis=-1) - r


def sd_cyl_z(p, r, z0, z1):
    d = np.stack([np.linalg.norm(p[:, :2], axis=-1) - r, np.maximum(z0 - p[:, 2], p[:, 2] - z1)], axis=-1)
    return np.minimum(np.max(d, axis=-1), 0) + np.linalg.norm(np.maximum(d, 0), axis=-1)


def sd_tapered_capsule(p, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[:, None] * ba, axis=-1) - (ra + (rb - ra) * h)


class Shape:
    def __init__(self, fn, color, spec=0.2, shine=12, pos=(0, 0, 0), rot=None, subtract=False, emissive=False):
        self.emissive = emissive
        self.fn, self.color, self.spec, self.shine = fn, np.array(color, float) / 255, spec, shine
        self.pos = np.array(pos, float)
        self.rot = rot if rot is not None else np.eye(3)
        self.subtract = subtract

    def dist(self, p):
        local = (p - self.pos) @ self.rot  # rot ortonormale: trasposta = inversa
        return self.fn(local)


def scene_dist(shapes, p):
    d = np.full(len(p), 1e9)
    mat = np.full(len(p), -1)
    for i, s in enumerate(shapes):
        if s.subtract:
            continue
        di = s.dist(p)
        better = di < d
        d = np.where(better, di, d)
        mat = np.where(better, i, mat)
    for s in shapes:
        if s.subtract:
            d = np.maximum(d, -s.dist(p))
    return d, mat


def render(shapes, width, height, cam_pos, look_at, fov_deg=40, light=(-0.5, 0.8, -0.6), ss=4, steps=96):
    W, H = width * ss, height * ss
    cam_pos = np.array(cam_pos, float)
    fwd = normalize(np.array(look_at, float) - cam_pos)
    right = normalize(np.cross(np.array([0, 1.0, 0]), fwd))
    up = np.cross(fwd, right)
    f = 1 / math.tan(math.radians(fov_deg) / 2)
    xs = (np.arange(W) + 0.5) / W * 2 - 1
    ys = 1 - (np.arange(H) + 0.5) / H * 2
    xx, yy = np.meshgrid(xs * (W / H), ys)
    dirs = normalize(xx[..., None] * right + yy[..., None] * up + f * fwd).reshape(-1, 3)
    n = len(dirs)
    t = np.zeros(n)
    hit = np.zeros(n, bool)
    alive = np.ones(n, bool)
    for _ in range(steps):
        idx = np.nonzero(alive)[0]
        if len(idx) == 0:
            break
        p = cam_pos + dirs[idx] * t[idx, None]
        d, _ = scene_dist(shapes, p)
        t[idx] += d
        h = d < 0.002
        hit[idx[h]] = True
        alive[idx[h]] = False
        alive[idx[t[idx] > 200]] = False
    color = np.zeros((n, 3))
    hidx = np.nonzero(hit)[0]
    if len(hidx):
        p = cam_pos + dirs[hidx] * t[hidx, None]
        e = 0.01
        nrm = np.zeros_like(p)
        for k in range(3):
            o = np.zeros(3); o[k] = e
            nrm[:, k] = scene_dist(shapes, p + o)[0] - scene_dist(shapes, p - o)[0]
        nrm = normalize(nrm)
        _, mat = scene_dist(shapes, p)
        L = normalize(np.array(light, float))
        diff = np.clip(nrm @ L, 0, 1)
        fill = np.clip(nrm @ normalize(np.array([0.7, 0.2, -0.4])), 0, 1) * 0.25
        view = -dirs[hidx]
        half = normalize(L + view)
        base = np.array([shapes[m].color for m in mat])
        spec_k = np.array([shapes[m].spec for m in mat])
        shine = np.array([shapes[m].shine for m in mat])
        spec = spec_k * np.clip(np.sum(nrm * half, axis=-1), 0, 1) ** shine
        col = base * (0.28 + 0.8 * diff[:, None] + fill[:, None]) + spec[:, None]
        emis = np.array([shapes[m].emissive for m in mat])
        col[emis] = base[emis]
        color[hidx] = col
    img = color.reshape(H, W, 3)
    alpha = hit.reshape(H, W).astype(float)
    # riduzione (supersampling) alla risoluzione dello sprite
    img = img.reshape(height, ss, width, ss, 3)
    alpha = alpha.reshape(height, ss, width, ss)
    a = alpha.mean(axis=(1, 3))
    rgb = (img * alpha[..., None]).sum(axis=(1, 3)) / np.maximum(alpha.sum(axis=(1, 3)), 1e-9)[..., None]
    return np.clip(rgb, 0, 1), a
