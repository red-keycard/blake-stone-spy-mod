"""Grafica del Piano 0: facciate, cielo notturno, asfalto e oggetti di strada.

Output in <out>/bstone_mod:
  walls/page_<n>.raw      pagine 64x64 (indici palette, colonne) che sostituiscono
                          muri/texture mai usati dai livelli originali
  sprites/sprite_<id>.vsp sprite nel formato compresso del gioco (id 900+)
  preview/*.png           anteprime
"""
import math
import os
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = [sys.argv[0], "/tmp/unused", sys.argv[2], sys.argv[1]] if len(sys.argv) == 3 else sys.argv
OUT = sys.argv[3]
import gen_weapons as gw  # noqa: E402  (palette)
from sdf_render import Shape, render, rot_y, sd_capsule, sd_cyl_z, sd_round_box  # noqa: E402

PAL = gw.PAL
rng = np.random.default_rng(7)


def quantize(rgb, alpha=None):
    """rgb: HxWx3 in 0..255 -> indici palette (0 = trasparente)."""
    h, w, _ = rgb.shape
    flat = rgb.reshape(-1, 3).astype(float)
    d = ((flat[:, None, :] - PAL[None, 1:, :]) ** 2 * np.array([3, 4, 2])).sum(axis=2)
    idx = (np.argmin(d, axis=1) + 1).astype(np.uint8).reshape(h, w)
    if alpha is not None:
        idx[alpha < 0.5] = 0
    return idx


def save_preview(name, idx, scale=4):
    rgb = PAL[idx].astype(np.uint8)
    a = (idx > 0).astype(np.uint8) * 255
    img = Image.fromarray(np.dstack([rgb, a]), "RGBA").resize((idx.shape[1] * scale, idx.shape[0] * scale), Image.NEAREST)
    os.makedirs(os.path.join(OUT, "preview"), exist_ok=True)
    img.save(os.path.join(OUT, "preview", name + ".png"))


def save_page(page, idx):
    os.makedirs(os.path.join(OUT, "walls"), exist_ok=True)
    # le pagine dei muri sono memorizzate per colonne (x esterno)
    with open(os.path.join(OUT, "walls", f"page_{page}.raw"), "wb") as f:
        f.write(idx.T.astype(np.uint8).tobytes())


def save_sprite(sprite_id, idx):
    """Codifica uno sprite 64x64 nel formato compresso di Wolf3D/Blake Stone."""
    assert idx.shape == (64, 64)
    cols = [x for x in range(64) if (idx[:, x] > 0).any()]
    left, right = cols[0], cols[-1]
    ncols = right - left + 1
    header_size = 4 + 2 * ncols
    commands = []
    pixels = bytearray()
    runs_per_col = []
    for x in range(left, right + 1):
        runs = []
        y = 0
        while y < 64:
            if idx[y, x] > 0:
                s = y
                while y < 64 and idx[y, x] > 0:
                    y += 1
                runs.append((s, y))
            else:
                y += 1
        runs_per_col.append(runs)
    # dimensione comandi: per colonna 6 byte per run + 2 di terminatore
    cmd_size = sum(len(r) * 6 + 2 for r in runs_per_col)
    pixel_base = header_size + cmd_size
    offsets = []
    cmd_bytes = bytearray()
    for x, runs in zip(range(left, right + 1), runs_per_col):
        offsets.append(header_size + len(cmd_bytes))
        for s, e in runs:
            pos = pixel_base + len(pixels)
            pixels += bytes(idx[s:e, x].tolist())
            cmd_bytes += struct.pack("<HHH", e * 2, (pos - s) & 0xFFFF, s * 2)
        cmd_bytes += struct.pack("<H", 0)
    data = struct.pack("<HH", left, right) + b"".join(struct.pack("<H", o) for o in offsets) + cmd_bytes + pixels
    os.makedirs(os.path.join(OUT, "sprites"), exist_ok=True)
    with open(os.path.join(OUT, "sprites", f"sprite_{sprite_id}.vsp"), "wb") as f:
        f.write(data)


# =============================================================================
# Texture dei muri (64x64, pixel art disegnata a mano con un po' di rumore)
# =============================================================================

def noise_tex(base, amount, size=64):
    n = rng.normal(0, amount, (size, size, 1))
    return np.clip(np.array(base, float)[None, None, :] + n, 0, 255)


def brick_facade(dark=False):
    """Pianterreno di un palazzo: mattoni, vetrina illuminata, insegna."""
    img = noise_tex((112, 58, 44), 6)
    # mattoni
    for y in range(0, 64, 5):
        img[y, :, :] = (70, 40, 32)
        off = 0 if (y // 5) % 2 == 0 else 6
        for x in range(off, 64, 12):
            img[y:y + 5, x, :] = (70, 40, 32)
    # cornicione superiore in pietra
    img[0:6, :, :] = noise_tex((150, 146, 136), 5)[0:6]
    img[6, :, :] = (60, 58, 56)
    # insegna del negozio
    img[10:17, 6:58, :] = (24, 30, 70)
    img[10, 6:58, :] = img[16, 6:58, :] = (200, 200, 210)
    for i, x in enumerate(range(10, 54, 6)):     # lettere luminose stilizzate
        img[12:15, x:x + 4, :] = (250, 210, 90) if i % 3 else (255, 120, 80)
    # vetrina con luce calda e sagome di scaffali
    img[22:56, 6:40, :] = (240, 196, 120)
    img[22:56, 6:40, :] *= np.linspace(1.0, 0.75, 34)[:, None, None]
    for y in (32, 44):
        img[y:y + 2, 8:38, :] = (120, 80, 40)
    for x in range(10, 38, 5):
        img[26:31, x:x + 3, :] = (180, 60, 60) if x % 2 else (60, 120, 170)
        img[36:43, x:x + 3, :] = (90, 150, 80) if x % 3 else (200, 170, 70)
    img[22:56, 6, :] = img[22:56, 39, :] = (40, 40, 44)
    img[22, 6:40, :] = (40, 40, 44)
    img[38:40, 6:40, :] = (40, 40, 44)
    # porta d'ingresso
    img[24:60, 44:58, :] = (40, 44, 52)
    img[26:58, 46:56, :] = (90, 110, 130)
    img[40:42, 53:55, :] = (220, 210, 150)
    # zoccolo
    img[58:64, :, :] = noise_tex((90, 90, 92), 4)[58:64]
    if dark:
        img *= 0.72
    return quantize(img)


def star_facade(dark=False):
    """Facciata dello STAR Institute: vetrata blu con montanti in acciaio."""
    img = noise_tex((30, 50, 90), 4)
    # riflessi sul vetro
    for x in range(64):
        img[:, x, :] += 18 * math.sin(x * 0.21) + 10
    for y in range(64):
        img[y, :, 2] += y * 0.4
    # montanti
    for x in (0, 1, 31, 32, 62, 63):
        img[:, x, :] = (150, 156, 170)
    for y in (0, 1, 21, 22, 42, 43):
        img[y, :, :] = (150, 156, 170)
    # finestre accese (uffici di notte)
    for (x0, y0) in ((4, 4), (36, 25), (8, 46)):
        img[y0:y0 + 14, x0:x0 + 22, :] = (200, 220, 170)
        img[y0 + 10:y0 + 14, x0:x0 + 22, :] = (120, 130, 110)
    # fascia luminosa ciano dello STAR in basso
    img[56:60, :, :] = (60, 230, 255)
    img[60:64, :, :] = (60, 64, 76)
    if dark:
        img *= 0.75
    return quantize(np.clip(img, 0, 255))


def night_sky():
    img = np.zeros((64, 64, 3))
    img[:, :] = (14, 18, 40)
    img += rng.normal(0, 2.5, (64, 64, 1))
    for _ in range(26):
        x, y = rng.integers(0, 64, 2)
        b = rng.integers(150, 255)
        img[y, x] = (b, b, min(255, b + 20))
    # bagliore arancione della citta'
    img[:, :, 0] += 6
    return quantize(np.clip(img, 0, 255))


def asphalt():
    img = noise_tex((54, 54, 58), 7)
    for _ in range(40):
        x, y = rng.integers(0, 64, 2)
        img[y, x] = (80, 80, 84)
    # crepe sottili
    for t in range(30):
        img[int(20 + t * 0.7) % 64, int(10 + t) % 64] = (34, 34, 36)
    return quantize(np.clip(img, 0, 255))


# =============================================================================
# Oggetti di strada (sprite 64x64 renderizzati in 3D)
# =============================================================================

def render_sprite(shapes, cam=(0.0, 1.4, -9.0), look=(0, 0.8, 0), fov=44, max_w=60, max_h=60):
    """Renderizza, ritaglia e appoggia l'oggetto sul fondo dello sprite 64x64."""
    rgb, a = render(shapes, 128, 128, cam, look, fov_deg=fov, light=(-0.4, 0.9, -0.5), ss=2)
    ys, xs = np.nonzero(a > 0.5)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb, a = rgb[y0:y1, x0:x1], a[y0:y1, x0:x1]
    h, w = a.shape
    k = min(max_w / w, max_h / h)
    nw, nh = max(1, int(round(w * k))), max(1, int(round(h * k)))
    img = Image.fromarray((rgb * 255).astype(np.uint8)).resize((nw, nh), Image.BOX)
    al = Image.fromarray((a * 255).astype(np.uint8)).resize((nw, nh), Image.BOX)
    canvas = np.zeros((64, 64, 3)); alpha = np.zeros((64, 64))
    ox, oy = (64 - nw) // 2, 63 - nh
    canvas[oy:oy + nh, ox:ox + nw] = np.array(img, float)
    alpha[oy:oy + nh, ox:ox + nw] = np.array(al, float) / 255
    idx = quantize(canvas, alpha)
    out = idx.copy()
    kc = gw.nearest((14, 12, 12))
    for y in range(64):
        for x in range(64):
            if idx[y, x] == 0 and any(0 <= y + dy < 64 and 0 <= x + dx < 64 and idx[y + dy, x + dx] > 0
                                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y, x] = kc
    return out


def box(b, r):
    return lambda p: sd_round_box(p, b, r)


def cap(a, b, r):
    return lambda p: sd_capsule(p, a, b, r)


def car(body, roof=None, police=False, van=False):
    """Auto vista di tre quarti (il motore mostra gli oggetti sempre di fronte)."""
    roof = roof or body
    s = []
    L, W = (2.6, 1.0) if not van else (2.6, 1.05)
    s.append(Shape(box((W, 0.42, L), 0.18), body, 0.5, 30, pos=(0, 0.62, 0)))
    if van:
        s.append(Shape(box((W * 0.98, 0.62, L * 0.72), 0.15), roof, 0.4, 20, pos=(0, 1.55, -0.6)))
        s.append(Shape(box((W * 0.9, 0.3, 0.05), 0.02), (40, 60, 90), 0.8, 50, pos=(0, 1.62, 1.33)))
    else:
        s.append(Shape(box((W * 0.86, 0.36, L * 0.48), 0.2), roof, 0.4, 20, pos=(0, 1.3, -0.2)))
        s.append(Shape(box((W * 0.8, 0.26, 0.05), 0.02), (40, 60, 90), 0.8, 50, pos=(0, 1.32, 0.88)))
    for x in (-1, 1):
        for z in (-1.7, 1.7):
            s.append(Shape(lambda p: sd_cyl_z(p @ rot_y(math.pi / 2).T, 0.38, -0.16, 0.16), (20, 20, 22), 0.1,
                           pos=(x * (W - 0.02), 0.38, z)))
        s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.14, (255, 245, 200), 0.0, pos=(x * 0.68, 0.72, L + 0.05), emissive=True))
        s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.12, (230, 40, 40), 0.0, pos=(x * 0.7, 0.75, -L - 0.05), emissive=True))
    s.append(Shape(box((W * 0.75, 0.08, 0.05), 0.02), (30, 30, 34), 0.2, pos=(0, 0.5, L + 0.12)))   # griglia
    if police:
        s.append(Shape(box((0.5, 0.08, 0.18), 0.04), (40, 80, 255), 0.0, pos=(-0.25, 1.72, -0.2), emissive=True))
        s.append(Shape(box((0.5, 0.08, 0.18), 0.04), (255, 40, 40), 0.0, pos=(0.25, 1.72, -0.2), emissive=True))
        s.append(Shape(box((W + 0.01, 0.12, 1.2), 0.02), (230, 230, 235), 0.2, pos=(0, 0.75, 0.2)))
    # rotazione di tre quarti
    R = rot_y(0.65)
    for sh in s:
        sh.pos = sh.pos @ R.T
        sh.rot = R @ sh.rot
    return render_sprite(s, cam=(0.0, 2.6, -8.5), look=(0, 0.9, 0), fov=46, max_w=62, max_h=40)


def street_lamp():
    s = [Shape(cap((0, 0, 0), (0, 4.6, 0), 0.09), (60, 64, 70), 0.6, 30),
         Shape(cap((0, 4.6, 0), (0.7, 4.85, 0), 0.07), (60, 64, 70), 0.6, 30),
         Shape(box((0.32, 0.1, 0.18), 0.04), (50, 52, 58), 0.4, pos=(0.85, 4.85, 0)),
         Shape(box((0.26, 0.04, 0.13), 0.02), (255, 230, 160), 0.0, pos=(0.85, 4.74, 0), emissive=True),
         Shape(lambda p: sd_cyl_z(p @ np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]), 0.2, 0.0, 0.35), (50, 54, 60), 0.4)]
    return render_sprite(s, cam=(0, 2.6, -11.0), look=(0, 2.5, 0), fov=30, max_w=40, max_h=63)


def barrier():
    s = [Shape(box((1.25, 0.16, 0.05), 0.02), (235, 235, 235), 0.3, pos=(0, 0.9, 0))]
    for i in range(5):
        s.append(Shape(box((0.12, 0.17, 0.06), 0.0), (220, 40, 40), 0.2, pos=(-1.0 + i * 0.5, 0.9, -0.01)))
    for x in (-1.0, 1.0):
        s.append(Shape(cap((x, 0, -0.3), (x, 1.0, 0), 0.05), (200, 200, 200), 0.3))
        s.append(Shape(cap((x, 0, 0.3), (x, 1.0, 0), 0.05), (200, 200, 200), 0.3))
    s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.1, (255, 160, 40), 0.0, pos=(-1.0, 1.12, 0), emissive=True))
    return render_sprite(s, cam=(0, 1.4, -6.5), look=(0, 0.75, 0), max_w=58, max_h=30)


def bench():
    s = [Shape(box((1.2, 0.05, 0.25), 0.02), (130, 86, 44), 0.2, pos=(0, 0.55, 0)),
         Shape(box((1.2, 0.2, 0.04), 0.02), (130, 86, 44), 0.2, pos=(0, 0.95, 0.25))]
    for x in (-1.0, 1.0):
        s.append(Shape(box((0.05, 0.28, 0.25), 0.02), (40, 42, 48), 0.5, pos=(x, 0.28, 0)))
    return render_sprite(s, cam=(0, 1.6, -6.5), look=(0, 0.6, 0), max_w=52, max_h=26)


def trash_bin():
    s = [Shape(lambda p: sd_cyl_z(p @ np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]), 0.32, 0.0, 0.95), (50, 90, 60), 0.3),
         Shape(lambda p: sd_cyl_z(p @ np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]), 0.35, 0.95, 1.02), (40, 42, 48), 0.5)]
    return render_sprite(s, cam=(0, 1.3, -6.0), look=(0, 0.6, 0), max_w=20, max_h=26)


def tree():
    s = [Shape(cap((0, 0, 0), (0, 2.0, 0), 0.14), (90, 60, 34), 0.1)]
    for (x, y, z, r) in ((0, 2.8, 0, 1.0), (-0.6, 2.4, 0.2, 0.7), (0.6, 2.5, -0.1, 0.75), (0.1, 3.4, 0.1, 0.7)):
        s.append(Shape(lambda p, c=(x, y, z), r=r: np.linalg.norm(p - np.array(c), axis=-1) - r,
                       (50 + int(r * 30), 150, 60), 0.05))
    s.append(Shape(box((0.5, 0.05, 0.5), 0.02), (90, 88, 84), 0.2, pos=(0, 0.03, 0)))
    return render_sprite(s, cam=(0, 2.2, -9.5), look=(0, 1.9, 0), fov=40, max_w=56, max_h=63)


def hydrant():
    s = [Shape(lambda p: sd_cyl_z(p @ np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]), 0.17, 0.0, 0.6), (200, 40, 36), 0.5),
         Shape(lambda p: np.linalg.norm(p - np.array([0, 0.62, 0]), axis=-1) - 0.18, (200, 40, 36), 0.5),
         Shape(cap((-0.28, 0.42, 0), (0.28, 0.42, 0), 0.07), (210, 200, 190), 0.6)]
    return render_sprite(s, cam=(0, 0.9, -4.5), look=(0, 0.4, 0), max_w=18, max_h=22)


def cone():
    s = [Shape(lambda p: np.maximum(np.linalg.norm(p[:, [0, 2]], axis=-1) - (0.22 - p[:, 1] * 0.25), np.maximum(-p[:, 1], p[:, 1] - 0.75)),
               (255, 120, 20), 0.3),
         Shape(lambda p: sd_cyl_z(p @ np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]), 0.15, 0.4, 0.5), (240, 240, 240), 0.3),
         Shape(box((0.3, 0.03, 0.3), 0.02), (40, 40, 40), 0.2, pos=(0, 0.02, 0))]
    return render_sprite(s, cam=(0, 0.9, -4.5), look=(0, 0.35, 0), max_w=14, max_h=17)


def dumpster():
    s = [Shape(box((1.0, 0.55, 0.6), 0.06), (40, 96, 60), 0.3, pos=(0, 0.75, 0)),
         Shape(box((1.04, 0.05, 0.64), 0.02), (30, 70, 44), 0.3, pos=(0, 1.32, -0.05)),
         Shape(box((0.9, 0.05, 0.05), 0.02), (200, 200, 60), 0.2, pos=(0, 0.95, -0.62))]
    for x in (-0.8, 0.8):
        s.append(Shape(lambda p: sd_cyl_z(p @ rot_y(math.pi / 2).T, 0.12, -0.06, 0.06), (20, 20, 20), 0.1, pos=(x, 0.12, -0.4)))
    R = rot_y(0.4)
    for sh in s:
        sh.pos = sh.pos @ R.T
        sh.rot = R @ sh.rot
    return render_sprite(s, cam=(0, 1.6, -6.5), look=(0, 0.75, 0), max_w=56, max_h=32)


def manhole():
    s = [Shape(lambda p: sd_cyl_z(p @ np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]), 0.5, 0.0, 0.03), (60, 60, 64), 0.6)]
    return render_sprite(s, cam=(0, 2.2, -4.5), look=(0, 0, 0), max_w=30, max_h=6)


def traffic_light():
    s = [Shape(cap((0, 0, 0), (0, 2.8, 0), 0.07), (50, 52, 58), 0.5),
         Shape(box((0.2, 0.5, 0.15), 0.05), (30, 30, 34), 0.4, pos=(0, 3.1, 0))]
    for i, c in enumerate(((255, 40, 30), (80, 60, 20), (40, 70, 40))):
        s.append(Shape(lambda p, y=3.42 - i * 0.32: np.linalg.norm(p - np.array([0, y, -0.15]), axis=-1) - 0.1, c, 0.0,
                       emissive=(i == 0)))
    return render_sprite(s, cam=(0, 1.9, -8.0), look=(0, 1.8, 0), fov=34, max_w=20, max_h=63)


def guard_booth():
    s = [Shape(box((0.8, 1.2, 0.8), 0.05), (190, 190, 196), 0.3, pos=(0, 1.2, 0)),
         Shape(box((0.82, 0.08, 0.82), 0.03), (60, 64, 76), 0.4, pos=(0, 2.45, 0)),
         Shape(box((0.6, 0.35, 0.05), 0.02), (240, 230, 170), 0.0, pos=(0, 1.55, -0.81), emissive=True),
         Shape(box((0.82, 0.06, 0.05), 0.01), (60, 230, 255), 0.0, pos=(0, 0.6, -0.82), emissive=True)]
    R = rot_y(0.5)
    for sh in s:
        sh.pos = sh.pos @ R.T
        sh.rot = R @ sh.rot
    return render_sprite(s, cam=(0, 1.6, -8.5), look=(0, 1.25, 0), fov=40, max_w=46, max_h=60)


def main():
    # muri 27 e 47 -> pagine 52/53 e 92/93; texture 19 (cielo) e 20 (asfalto) -> 144, 145
    for page, idx, name in ((52, star_facade(), "star_facade"), (53, star_facade(True), "star_facade_dark"),
                            (92, brick_facade(), "brick_facade"), (93, brick_facade(True), "brick_facade_dark"),
                            (144, night_sky(), "night_sky"), (145, asphalt(), "asphalt")):
        save_page(page, idx)
        save_preview(name, idx)

    sprites = [
        car((170, 30, 30)), car((40, 70, 160)), car((235, 235, 240), (30, 30, 34), police=True),
        car((215, 215, 210), van=True), street_lamp(), barrier(), bench(), trash_bin(), tree(), hydrant(),
        cone(), dumpster(), car((110, 112, 118)), manhole(), traffic_light(), guard_booth(),
    ]
    for i, idx in enumerate(sprites):
        save_sprite(900 + i, idx)
        save_preview(f"sprite_{900 + i}", idx)


if __name__ == "__main__":
    main()
