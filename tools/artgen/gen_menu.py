"""Caratteri e icone del menu moderno.

Uso: python3 tools/artgen/gen_menu.py CARTELLA_FONT [CARTELLA_FOTO]     (r500.ttf r600.ttf r700.ttf: Rajdhani, licenza OFL)
Scrive in mod/bstone_mod/hd: menu_f_title, menu_f_item, menu_f_text (.png e .txt) e le sfumature menu_grad, menu_glow, menu_ring.
Formato .txt: dimensione ascendente interlinea larghezza altezza, poi "codice x y w h xoff yoff avanzamento".
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

HD = os.path.join(paths.MOD, 'hd')


def font(name, ttf, size, w, h):
    f = ImageFont.truetype(ttf, size); asc, desc = f.getmetrics(); im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im); x = y = 4; row = 0; out = []
    for c in range(32, 127):
        ch = chr(c); b = d.textbbox((0, 0), ch, font=f); gw, gh = max(1, b[2] - b[0]), max(1, b[3] - b[1])
        if x + gw + 6 > w: x = 4; y += row + 6; row = 0
        assert y + gh < h, name
        d.text((x - b[0], y - b[1]), ch, font=f, fill=255); out.append(f'{c} {x} {y} {gw} {gh} {b[0]} {b[1]} {f.getlength(ch):.2f}'); x += gw + 6; row = max(row, gh)
    a = np.asarray(im); rgba = np.dstack([np.full_like(a, 255)] * 3 + [a]); Image.fromarray(rgba, 'RGBA').save(os.path.join(HD, name + '.png'), optimize=True)
    open(os.path.join(HD, name + '.txt'), 'w').write(f'{size} {asc} {asc + desc} {w} {h}\n' + '\n'.join(out) + '\n')


def alpha(name, a):
    a = (np.clip(a, 0, 1) * 255).astype(np.uint8); Image.fromarray(np.dstack([np.full_like(a, 255)] * 3 + [a]), 'RGBA').save(os.path.join(HD, name + '.png'), optimize=True)


def photos(d):
    """schede delle missioni 1, 3, 5 e 6: foto dei livelli della mod, fatte con BSTONE_MOD_PHOTO=1 (niente arma e scritte)
    e senza nemici, dove si vedono solo muri e arredi disegnati dal progetto."""
    import cv2
    def grade(a, gain, tint, con=1.15):
        a = a.astype(np.float32) / 255 * gain; l = a.mean(2, keepdims=True); a = (l + (a - l) * .85) ** con * np.array(tint, np.float32)
        yy, xx = np.mgrid[-1:1:a.shape[0] * 1j, -1:1:a.shape[1] * 1j]; b = np.clip(a - .55, 0, 1); a = a + cv2.GaussianBlur(b, (0, 0), a.shape[1] / 60) * .8
        return np.clip(a * (1 - .35 * (xx ** 2 + yy ** 2) / 2)[..., None], 0, 1)
    def put(n, a): cv2.imwrite(os.path.join(HD, n + '.png'), (cv2.resize(a, (640, 400), interpolation=cv2.INTER_AREA)[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    im = lambda n: cv2.imread(os.path.join(d, n + '.png'))[..., ::-1]
    put('menu_m1', grade(im('strada')[40:720, 60:1148], 1.9, (.92, .98, 1.18)))
    put('menu_m3', grade(im('metro')[180:642, 540:1280], 2.6, (1.08, 1.0, .86)))
    put('menu_m5', grade(im('plancia')[60:660, 160:1120], 1.25, (.82, .98, 1.16)))
    a = im('scafo').copy(); sky = cv2.imread(os.path.join(HD, 'mesh_sky_b.png'))[..., ::-1]; h, w = a.shape[:2]
    pl = cv2.resize(sky[0:768, 0:1365], (w, h), interpolation=cv2.INTER_AREA); dark = (a.max(2) < 34).astype(np.uint8); dark[330:] = 0
    m = cv2.GaussianBlur(cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((9, 9))).astype(np.float32), (0, 0), 1.2)[..., None]; yy, xx = np.mgrid[0:h, 0:w]; m[(xx < 590) & (yy > (xx - 345) * .60)] = 0
    put('menu_m6', grade(np.clip(a * (1 - m) + np.maximum(a, np.roll(pl, 330, 1)) * m, 0, 255)[0:720, 128:1280], 1.15, (.94, .99, 1.10)))


if __name__ == '__main__':
    D = sys.argv[1]
    font('menu_f_title', os.path.join(D, 'r700.ttf'), 150, 2048, 1024)
    font('menu_f_item', os.path.join(D, 'r600.ttf'), 54, 1024, 512)
    font('menu_f_text', os.path.join(D, 'r500.ttf'), 34, 1024, 256)
    x = np.linspace(1, 0, 256)[None].repeat(8, 0); alpha('menu_grad', x * x * (3 - 2 * x))
    yy, xx = np.mgrid[-1:1:256j, -1:1:256j]; r = np.hypot(xx, yy); alpha('menu_glow', np.clip(1 - r, 0, 1) ** 2)
    if len(sys.argv) > 2: photos(sys.argv[2])
    print('MENU OK')
