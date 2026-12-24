"""Grafica del minigioco di volo: caccia nemici, Floating Fortress, pianeta,
sfondo spaziale e cabina della navetta. Output: gfx/fl_*.bsm (+ png di anteprima)."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]
sys.argv = ['x', '/tmp/unused', paths.VGAPAL]
import gen_weapons as gw
from sdf_render import Shape, render, rot_x, rot_y, rot_z, sd_round_box, sd_capsule, sd_cyl_z, sd_tapered_capsule
PAL = gw.PAL
W3 = np.array([3, 4, 2])
os.makedirs(OUT, exist_ok=True)

def quant(rgb, alpha=None, thr=0.5):
    h, w, _ = rgb.shape
    flat = rgb.reshape(-1, 3).astype(float)
    idx = np.zeros(len(flat), np.uint8)
    for i in range(0, len(flat), 4096):
        d = ((flat[i:i+4096, None, :] - PAL[None, 1:, :]) ** 2 * W3).sum(axis=2)
        idx[i:i+4096] = np.argmin(d, axis=1) + 1
    idx = idx.reshape(h, w)
    if alpha is not None:
        idx[alpha < thr] = 0
    return idx

def save(name, idx):
    h, w = idx.shape
    with open(os.path.join(OUT, name + '.bsm'), 'wb') as f:
        f.write(b'BSM1' + struct.pack('<HH', w, h) + idx.astype(np.uint8).tobytes())
    rgb = PAL[idx].astype(np.uint8); a = ((idx > 0) * 255).astype(np.uint8)
    Image.fromarray(np.dstack([rgb, a]), 'RGBA').save(os.path.join(os.path.join(paths.HERE, 'flight'), name + '.png'))

def outline(idx):
    k = gw.nearest((12, 10, 14)); out = idx.copy()
    m = idx > 0
    nb = np.zeros_like(m)
    nb[1:] |= m[:-1]; nb[:-1] |= m[1:]; nb[:, 1:] |= m[:, :-1]; nb[:, :-1] |= m[:, 1:]
    out[(~m) & nb] = k
    return out

def box(b, r): return lambda p: sd_round_box(p, b, r)
def cap(a, b, r): return lambda p: sd_capsule(p, a, b, r)

# --------------------------------------------------------------------------
# Caccia di Goldfire (visto da dietro/di fronte mentre ci attacca)
# --------------------------------------------------------------------------
HULL, HULL2, GOLD, RED, CYAN = (92, 96, 108), (60, 62, 72), (196, 150, 52), (255, 50, 40), (90, 230, 255)
def fighter(bank):
    s = []
    # fusoliera a freccia, muso verso la telecamera (z negativo)
    s.append(Shape(lambda p: sd_tapered_capsule(p, (0, 0, 2.6), (0, 0, -2.8), 0.85, 0.25), HULL, 0.5, 30))
    s.append(Shape(box((0.55, 0.35, 0.9), 0.3), (40, 20, 18), 0.9, 60, pos=(0, 0.55, -0.6)))          # cabina
    s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.32, RED, emissive=True, pos=(0, 0.62, -1.2)))
    # ali a delta con estremita' dorate
    for sx in (-1, 1):
        s.append(Shape(box((2.0, 0.12, 1.1), 0.08), HULL2, 0.4, 20, pos=(sx * 2.0, -0.1, 1.0), rot=rot_y(sx * 0.35)))
        s.append(Shape(box((0.25, 0.9, 0.9), 0.1), GOLD, 0.7, 40, pos=(sx * 3.9, 0.35, 1.35)))
        s.append(Shape(lambda p: sd_cyl_z(p, 0.42, -0.6, 0.6), HULL2, 0.5, 30, pos=(sx * 1.1, -0.25, 2.4)))
        s.append(Shape(lambda p: sd_cyl_z(p, 0.3, -0.1, 0.1), CYAN, emissive=True, pos=(sx * 1.1, -0.25, 3.02)))
        s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.18, RED, emissive=True, pos=(sx * 3.9, 0.9, 0.6)))
    R = rot_z(bank)
    for sh in s:
        sh.pos = sh.pos @ R.T; sh.rot = R @ sh.rot
    rgb, a = render(s, 84, 48, (0, 6.5, -9.5), (0, 0, 0.3), fov_deg=36, light=(-0.4, 0.8, -0.6), ss=3)
    return outline(quant(rgb * 255, a))

for i, b in enumerate((0.0, 0.45, -0.45)):
    save(f'fl_fighter_{i}', fighter(b))

# --------------------------------------------------------------------------
# Floating Fortress: grande stazione a disco con torri e luci
# --------------------------------------------------------------------------
def fortress():
    s = []
    MET, MET2, GLOW = (120, 124, 136), (78, 80, 92), (255, 210, 120)
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 7.0, -0.7, 0.7), MET, 0.4, 20))      # disco
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 4.2, -1.6, 1.6), MET2, 0.4, 20))     # nucleo
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.6, -4.5, 4.5), MET, 0.5, 30))      # asse
    s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 1.4, MET2, 0.6, 40, pos=(0, 5.0, 0)))   # cupola
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 7.4, -0.12, 0.12), GLOW, emissive=True))  # anello luci
    for k in range(8):
        a = k * math.pi / 4
        s.append(Shape(box((0.5, 1.6, 0.5), 0.15), MET2, 0.4, 20, pos=(math.cos(a) * 5.6, 1.2, math.sin(a) * 5.6)))
        s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.25, (255, 60, 40), emissive=True,
                       pos=(math.cos(a) * 5.6, 2.9, math.sin(a) * 5.6)))
    for k in range(16):
        a = k * math.pi / 8 + 0.2
        s.append(Shape(box((0.3, 0.18, 0.05), 0.02), GLOW, emissive=True, pos=(math.cos(a) * 4.25, 0.6 * ((k % 3) - 1), math.sin(a) * 4.25),
                       rot=rot_y(-a)))
    rgb, a = render(s, 220, 120, (0, 6.0, -17), (0, 0.6, 0), fov_deg=40, light=(-0.6, 0.6, -0.5), ss=3)
    return outline(quant(rgb * 255, a))
save('fl_fortress', fortress())

# --------------------------------------------------------------------------
# Pianeta (la Terra che ci lasciamo alle spalle) e sfondo spaziale
# --------------------------------------------------------------------------
rng = np.random.default_rng(4)
def planet(n=170):
    yy, xx = np.mgrid[0:n, 0:n]
    cx = cy = (n - 1) / 2; r = n / 2 - 1
    dx, dy = (xx - cx) / r, (yy - cy) / r
    d2 = dx * dx + dy * dy
    inside = d2 <= 1
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    # continenti: rumore a bassa frequenza
    noise = np.zeros((n, n))
    for oct_, amp in ((6, 1.0), (13, 0.5), (27, 0.25)):
        g = rng.random((oct_, oct_))
        noise += amp * np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)) / 255
    land = noise > 1.05
    clouds = (np.array(Image.fromarray((rng.random((20, 20)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)) / 255) > 0.62
    col = np.where(land[..., None], np.array([60, 120, 50]), np.array([20, 60, 150]))
    col = np.where(clouds[..., None], np.array([220, 225, 235]), col).astype(float)
    light = np.clip(dx * -0.55 + dy * -0.45 + z * 0.7, 0, 1)
    col *= (0.12 + 0.95 * light)[..., None]
    rim = (d2 > 0.86) & inside
    col[rim] = col[rim] * 0.5 + np.array([60, 120, 230]) * 0.5
    idx = quant(col, inside.astype(float))
    return idx
save('fl_planet', planet())

def space(w=640, h=200):
    yy, xx = np.mgrid[0:h, 0:w]
    base = np.zeros((h, w, 3)) + np.array([3, 3, 10])
    # nebulosa viola/blu, periodica in orizzontale
    neb = np.zeros((h, w))
    for k, amp in ((3, 1.0), (7, 0.45), (15, 0.2)):
        g = rng.random((max(2, h * k // w + 2), k))
        g = np.concatenate([g, g[:, :1]], axis=1)
        img = np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((w + w // k, h), Image.BICUBIC))[:, :w] / 255
        neb += amp * img
    idx = quant(base)
    for _ in range(900):
        x, y = rng.integers(0, w), rng.integers(0, h)
        b = rng.random()
        idx[y, x] = gw.nearest((int(120 + 135 * b),) * 3 if b > 0.3 else (90, 90, 120))
    return idx
save('fl_space', space())

# --------------------------------------------------------------------------
# Cabina della navetta (overlay con parti trasparenti)
# --------------------------------------------------------------------------
def cockpit():
    W, H = 320, 200
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    frame, frame2, dark, panel = (54, 58, 68, 255), (34, 36, 44, 255), (18, 18, 24, 255), (40, 44, 54, 255)
    # montanti laterali inclinati e traversa superiore
    d.polygon([(0, 0), (34, 0), (58, 150), (0, 150)], fill=frame)
    d.polygon([(320, 0), (286, 0), (262, 150), (320, 150)], fill=frame)
    d.polygon([(0, 0), (320, 0), (320, 12), (0, 12)], fill=frame)
    d.polygon([(34, 12), (286, 12), (276, 18), (44, 18)], fill=frame2)
    d.line([(34, 0), (58, 150)], fill=(90, 96, 110, 255), width=2)
    d.line([(286, 0), (262, 150)], fill=(90, 96, 110, 255), width=2)
    # cruscotto
    d.polygon([(0, 150), (320, 150), (320, 200), (0, 200)], fill=panel)
    d.polygon([(40, 140), (280, 140), (300, 152), (20, 152)], fill=frame)
    d.line([(20, 152), (300, 152)], fill=(100, 106, 120, 255), width=1)
    # schermi (riempiti dal gioco con i dati)
    for x0, x1 in ((14, 96), (224, 306)):
        d.rectangle([x0, 160, x1, 192], fill=dark, outline=(90, 96, 110, 255))
    d.rectangle([110, 158, 210, 194], fill=dark, outline=(90, 96, 110, 255))   # radar
    # bulloni e spie
    for x in (8, 26, 294, 312):
        d.ellipse([x - 2, 154, x + 2, 158], fill=(110, 114, 126, 255))
    for i, c in enumerate(((255, 60, 40), (255, 200, 60), (60, 230, 90))):
        d.rectangle([100 + i * 7 - 2, 184, 100 + i * 7 + 2, 188], fill=c + (255,))
    # rumore leggero sul metallo
    a = np.array(img).astype(float)
    m = a[..., 3] > 0
    a[..., :3][m] += rng.normal(0, 4, (m.sum(), 3))
    rgb = np.clip(a[..., :3], 0, 255); al = (a[..., 3] > 0).astype(float)
    return quant(rgb, al)
save('fl_cockpit', cockpit())
print('ok')
