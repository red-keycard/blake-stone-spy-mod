"""Texture HD dell'interfaccia (font atlas, icone) per lo strato HD della mod."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa
OUT = _os.path.join(paths.MOD, 'hd')
F = '/usr/share/fonts/truetype/dejavu/'

def atlas(name, font_file, size):
    font = ImageFont.truetype(F + font_file, size)
    chars = [chr(c) for c in range(32, 127)] + ['∞']
    pad = 4
    W = 1024; x = y = pad; row = 0; items = []
    asc, desc = font.getmetrics()
    for i, ch in enumerate(chars):
        l, t, r, b = font.getbbox(ch)
        w, h = max(1, r - l), max(1, b - t)
        if x + w + pad > W:
            x = pad; y += row + pad; row = 0
        items.append((32 + i, x, y, w, h, l, t, font.getlength(ch)))
        x += w + pad; row = max(row, h)
    H = 1 << math.ceil(math.log2(y + row + pad))
    im = Image.new('RGBA', (W, H), (255, 255, 255, 0)); a = Image.new('L', (W, H), 0); d = ImageDraw.Draw(a)
    for code, x, y, w, h, l, t, adv in items:
        ch = chr(code) if code < 127 else '∞'
        d.text((x - l, y - t), ch, font=font, fill=255)
    im.putalpha(a)
    im.save(f'{OUT}/{name}.png')
    with open(f'{OUT}/{name}.txt', 'w') as f:
        f.write(f'{size} {asc} {asc + desc} {W} {H}\n')
        for it in items:
            f.write('%d %d %d %d %d %d %d %.2f\n' % it)

atlas('font_big', 'DejaVuSans-Bold.ttf', 96)
atlas('font_mid', 'DejaVuSansCondensed-Bold.ttf', 44)
atlas('font_small', 'DejaVuSansCondensed.ttf', 34)

# rettangolo bianco (per barre e tacche, colorate dal vertice)
Image.new('RGBA', (8, 8), (255, 255, 255, 255)).save(f'{OUT}/white.png')

# traccia del battito (bianca, colorata in gioco)
W, H = 512, 128
im = Image.new('RGBA', (W, H), (255, 255, 255, 0)); a = Image.new('L', (W, H), 0); d = ImageDraw.Draw(a)
pts = []
for i in range(W):
    t = i / W; v = 0
    for c in (0.28, 0.76):
        dt = t - c
        v += -48 * math.exp(-(dt * 95) ** 2) + 24 * math.exp(-((dt - 0.022) * 95) ** 2) + 8 * math.exp(-((dt + 0.06) * 40) ** 2)
    pts.append((i, H / 2 + v))
d.line(pts, fill=255, width=6)
glow = a.filter(ImageFilter.GaussianBlur(6))
a = Image.eval(Image.merge('L', [a]).point(lambda p: p), lambda p: p)
from PIL import ImageChops
a = ImageChops.lighter(a, glow.point(lambda p: int(p * 0.6)))
im.putalpha(a); im.save(f'{OUT}/heartbeat.png')

# vignetta morbida dietro ai numeri (ombra per leggibilita')
W, H = 256, 128
a = Image.new('L', (W, H), 0); d = ImageDraw.Draw(a); d.ellipse([20, 20, W - 20, H - 20], fill=150)
a = a.filter(ImageFilter.GaussianBlur(22)); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); im.putalpha(a); im.save(f'{OUT}/shade.png')

# punto del mirino
W = 64; a = Image.new('L', (W, W), 0); d = ImageDraw.Draw(a); d.ellipse([22, 22, 42, 42], fill=255)
a = a.filter(ImageFilter.GaussianBlur(1.5)); im = Image.new('RGBA', (W, W), (255, 255, 255, 0)); im.putalpha(a); im.save(f'{OUT}/dot.png')

# croce della salute
W = 96; a = Image.new('L', (W, W), 0); d = ImageDraw.Draw(a)
d.rounded_rectangle([34, 8, 62, 88], 6, fill=255); d.rounded_rectangle([8, 34, 88, 62], 6, fill=255)
im = Image.new('RGBA', (W, W), (255, 255, 255, 0)); im.putalpha(a); im.save(f'{OUT}/cross.png')

# tessera d'accesso
W, H = 96, 64; a = Image.new('L', (W, H), 0); d = ImageDraw.Draw(a)
d.rounded_rectangle([2, 2, W - 3, H - 3], 10, fill=255); d.rectangle([2, 16, W - 3, 26], fill=110)
im = Image.new('RGBA', (W, H), (255, 255, 255, 0)); im.putalpha(a); im.save(f'{OUT}/card.png')
print('ok')
