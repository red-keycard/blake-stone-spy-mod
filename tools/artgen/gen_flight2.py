"""Grafica per i viaggi tra le missioni 3-6."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]
sys.argv = ['x', OUT]
import gen_flight as gf     # riusa quant/save/outline (rigenera anche la grafica del primo volo, uguale)
from sdf_render import Shape, render, rot_x, rot_y, rot_z, sd_round_box, sd_capsule, sd_cyl_z
rng = np.random.default_rng(12)

def box(b, r): return lambda p: sd_round_box(p, b, r)

def dither(img, amp=14):
    b = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]) / 16 - 0.5
    h, w, _ = img.shape
    return img + np.tile(b, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * amp

def sky(w=640, h=200):
    yy = np.arange(h)[:, None] / h
    top = np.array([12, 14, 40]); mid = np.array([70, 40, 80]); hor = np.array([210, 110, 60])
    c = np.where(yy < 0.6, top + (mid - top) * (yy / 0.6), mid + (hor - mid) * ((yy - 0.6) / 0.25))
    img = np.repeat(c[:, None, :], w, axis=1).astype(float)
    # nuvole stratificate, allungate in orizzontale e tileable
    for k, amp in ((6, 1.0), (14, 0.5)):
        g = rng.random((6, k)); g = np.concatenate([g, g[:, :1]], axis=1)
        n = np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((w + w // k, h), Image.BICUBIC))[:, :w] / 255
        m = np.clip(n - 0.6, 0, 1) * amp * np.clip(1 - np.abs(yy - 0.45) * 2.2, 0, 1)
        img = img * (1 - m[..., None] * 0.9) + m[..., None] * 0.9 * np.array([40, 30, 60])
    # skyline con finestre accese
    x = 0
    while x < w:
        bw = int(rng.integers(10, 34)); bh = int(rng.integers(12, 46))
        y0 = h - bh
        img[y0:, x:x + bw] = (14, 14, 24)
        for wy in range(y0 + 3, h - 2, 4):
            for wx in range(x + 2, min(x + bw - 2, w), 4):
                if rng.random() < 0.35:
                    img[wy, wx] = (255, 210, 120) if rng.random() < 0.8 else (170, 220, 255)
        x += bw + int(rng.integers(0, 4))
    for _ in range(140):                           # stelle in alto
        sx, sy = rng.integers(0, w), rng.integers(0, int(h * 0.3))
        img[sy, sx] = (220, 220, 240)
    return gf.quant(np.clip(dither(img), 0, 255))

def tunnel(w=640, h=200):
    img = np.zeros((h, w, 3)) + np.array([8, 8, 12])
    yy = np.arange(h)[:, None]
    shade = 1 - np.abs(yy - h * 0.42) / (h * 0.6)
    img *= np.clip(shade, 0.3, 1)[..., None] * 2
    for x0 in range(0, w, 40):                       # costoloni del tunnel
        img[:, x0:x0 + 4] = np.array([30, 30, 36])
        img[int(h * 0.15):int(h * 0.18), x0 + 8:x0 + 30] = np.array([255, 190, 80])    # luci
        img[int(h * 0.8):int(h * 0.82), x0 + 12:x0 + 26] = np.array([120, 60, 30])
    img[int(h * 0.62):int(h * 0.64), :] = np.array([90, 90, 100])                         # binario
    return gf.quant(np.clip(dither(img, 8), 0, 255))

def render_obj(shapes, w, h, cam, look, fov):
    rgb, a = render(shapes, w, h, cam, look, fov_deg=fov, light=(-0.6, 0.6, -0.5), ss=3)
    return gf.outline(gf.quant(rgb * 255, a))

MET, MET2, GLOW, RED = (130, 134, 146), (80, 82, 94), (255, 210, 120), (255, 60, 40)

def shaft():
    s = []
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 6.0, -0.5, 0.5), (70, 64, 60), 0.2, 10))       # piazzale
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 3.0, -0.6, 0.7), (10, 10, 14), 0.1, pos=(0, 0.1, 0)))
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 3.4, -0.2, 0.9), MET, 0.5, 20, pos=(0, 0, 0)))
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 3.0, -0.3, 1.2), (10, 10, 14), 0.1, pos=(0, 0, 0)))
    for k in range(10):
        a = k * math.pi / 5
        s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.22, GLOW if k % 2 else RED, emissive=True,
                       pos=(math.cos(a) * 3.7, 0.9, math.sin(a) * 3.7)))
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        s.append(Shape(box((0.4, 1.6, 0.4), 0.1), MET2, 0.4, 20, pos=(math.cos(a) * 5.0, 1.4, math.sin(a) * 5.0)))
    return render_obj(s, 220, 120, (0, 12, -10), (0, 0, 0), 44)

def station():
    s = []
    s.append(Shape(box((6.0, 3.6, 1.0), 0.2), MET2, 0.4, 20))
    s.append(Shape(box((3.0, 2.4, 1.2), 0.3), (250, 230, 180), emissive=True, pos=(0, -0.8, -0.1)))     # bocca illuminata
    s.append(Shape(box((6.2, 0.3, 1.2), 0.05), (255, 190, 80), emissive=True, pos=(0, 3.3, -0.1)))
    for x in (-4.5, 4.5):
        s.append(Shape(box((0.8, 3.0, 1.3), 0.1), MET, 0.5, 30, pos=(x, -0.4, -0.2)))
        s.append(Shape(box((0.3, 0.3, 0.2), 0.05), RED, emissive=True, pos=(x, 2.2, -1.3)))
    s.append(Shape(box((2.6, 0.5, 0.2), 0.05), (40, 140, 200), emissive=True, pos=(0, 2.4, -1.1)))           # insegna
    return render_obj(s, 220, 120, (0, 0, -20), (0, 0, 0), 40)

def habitat():
    s = []
    torus = lambda p: np.sqrt((np.sqrt(p[..., 0] ** 2 + p[..., 2] ** 2) - 5.5) ** 2 + p[..., 1] ** 2) - 0.9
    s.append(Shape(torus, MET, 0.5, 20))
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.4, -2.5, 2.5), MET2, 0.5, 30))
    for k in range(4):
        a = k * math.pi / 2
        s.append(Shape(box((2.4, 0.2, 0.2), 0.05), MET2, 0.4, pos=(math.cos(a) * 2.8, 0, math.sin(a) * 2.8), rot=rot_y(-a)))
    for k in range(18):
        a = k * math.pi / 9
        s.append(Shape(box((0.35, 0.2, 0.1), 0.02), GLOW, emissive=True, pos=(math.cos(a) * 5.5, 0.55, math.sin(a) * 5.5)))
    return render_obj(s, 220, 120, (0, 7, -16), (0, 0, 0), 44)

def satellite():
    s = []
    s.append(Shape(box((1.5, 1.5, 2.5), 0.2), (190, 160, 70), 0.6, 30))
    s.append(Shape(lambda p: sd_cyl_z(p, 1.9, -0.4, 0.0), MET, 0.5, 20, pos=(0, 0, -2.6)))                     # parabola
    s.append(Shape(lambda p: sd_cyl_z(p, 1.6, -0.5, 0.05), (20, 22, 30), 0.3, pos=(0, 0, -2.75)))
    for side in (-1, 1):
        s.append(Shape(box((3.5, 0.08, 1.3), 0.02), (40, 60, 140), 0.9, 60, pos=(side * 5.2, 0, 0)))
        s.append(Shape(box((0.6, 0.15, 0.15), 0.02), MET2, 0.4, pos=(side * 1.9, 0, 0)))
        for k in range(5):
            s.append(Shape(box((0.03, 0.1, 1.3), 0.01), MET, 0.4, pos=(side * (2.4 + k * 1.4), 0, 0)))
    s.append(Shape(lambda p: np.linalg.norm(p, axis=-1) - 0.2, RED, emissive=True, pos=(0, 1.7, 0)))
    return render_obj(s, 220, 120, (2, 4, -15), (0, 0, 0), 44)

gf.save('fl_sky', sky())
gf.save('fl_tunnel', tunnel())
gf.save('fl_shaft', shaft())
gf.save('fl_station', station())
gf.save('fl_habitat', habitat())
gf.save('fl_satellite', satellite())
print('ok')
