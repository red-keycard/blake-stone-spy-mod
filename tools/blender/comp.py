from PIL import Image, ImageDraw, ImageFilter
import numpy as np
shot = Image.open('/tmp/hd_b.png').convert('RGBA')
fg = Image.open('/tmp/pvF.png')
def base():
    im = shot.copy(); im.alpha_composite(fg, (0, 102)); return im
a = base(); a.convert('RGB').save('/tmp/preview_idle.png')
# colpo: proiettile visibile in viaggio verso la guardia di sinistra
b = base()
mx, my = 1012, 494
tx, ty = 838, 462
glow = Image.new('RGBA', b.size, (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
P = lambda t: (mx + (tx - mx) * t, my + (ty - my) * t)
# scia (sottile, si dissolve verso la canna)
n = 40
for i in range(n):
    t0 = 0.08 + 0.52 * i / n; t1 = 0.08 + 0.52 * (i + 1) / n
    al = int(15 + 150 * (i / n) ** 2)
    g.line([P(t0), P(t1)], fill=(255, 220, 150, al), width=4)
glow = glow.filter(ImageFilter.GaussianBlur(3))
b.alpha_composite(glow)
core = Image.new('RGBA', b.size, (0, 0, 0, 0)); c = ImageDraw.Draw(core)
c.line([P(0.40), P(0.60)], fill=(255, 245, 215, 255), width=4)
x, y = P(0.60); c.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 250, 235, 255))
halo = core.filter(ImageFilter.GaussianBlur(6)); b.alpha_composite(halo); b.alpha_composite(halo); b.alpha_composite(core)
# sbuffo del silenziatore
puff = Image.new('RGBA', b.size, (0, 0, 0, 0)); p = ImageDraw.Draw(puff)
for r, al in ((34, 45), (20, 80), (10, 110)):
    p.ellipse([mx - 6 - r, my - 4 - r, mx - 6 + r, my - 4 + r], fill=(200, 200, 205, al))
b.alpha_composite(puff.filter(ImageFilter.GaussianBlur(7)))
b.convert('RGB').save('/tmp/preview_shot.png')
# primo piano dell'arma (dettaglio)
a.crop((640, 300, 1440, 806)).convert('RGB').save('/tmp/preview_zoom.png')
