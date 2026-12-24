from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
F = '/usr/share/fonts/truetype/dejavu/'
def f(n, s): return ImageFont.truetype(F + n, s)
B, BC, R = 'DejaVuSans-Bold.ttf', 'DejaVuSansCondensed-Bold.ttf', 'DejaVuSansCondensed.ttf'
src = Image.open('/tmp/hd_b.png').convert('RGBA').crop((0, 102, 1920, 806))
w = round(1920 * 1080 / 704)
bg = src.resize((w, 1080), Image.NEAREST).crop(((w - 1920) // 2, 0, (w - 1920) // 2 + 1920, 1080))
bg.alpha_composite(Image.open('/tmp/pvFull.png'))
# light vignette to make the HUD readable
vig = Image.new('L', (1920, 1080), 0); vd = ImageDraw.Draw(vig)
for i in range(60):
    vd.rectangle([i * 6, i * 4, 1920 - i * 6, 1080 - i * 4], outline=int(110 * (1 - i / 60) ** 2), width=6)
bg.alpha_composite(Image.composite(Image.new('RGBA', bg.size, (0, 0, 0, 255)), Image.new('RGBA', bg.size, (0, 0, 0, 0)), vig.filter(ImageFilter.GaussianBlur(30))))
hud = Image.new('RGBA', bg.size, (0, 0, 0, 0)); d = ImageDraw.Draw(hud)
W1 = (235, 238, 242, 235); DIM = (235, 238, 242, 120); GOLD = (222, 184, 92, 240); RED = (225, 70, 60, 240); CY = (120, 220, 235, 230)
def shadow_text(xy, t, font, fill, anchor='la'):
    d.text((xy[0] + 2, xy[1] + 2), t, font=font, fill=(0, 0, 0, 160), anchor=anchor); d.text(xy, t, font=font, fill=fill, anchor=anchor)

# --- top left: mission and floor (disappears after a few seconds in game)
shadow_text((60, 52), 'FLOOR 0  ·  STREET LEVEL', f(BC, 26), W1)
shadow_text((60, 88), 'Objective: reach the STAR Institute', f(R, 24), DIM)
d.line([(60, 82), (360, 82)], fill=GOLD, width=2)

# --- top centre: stealth indicator (eye + suspicion bar)
cx = 960
d.ellipse([cx - 22, 40, cx + 22, 66], outline=W1, width=3); d.ellipse([cx - 8, 45, cx + 8, 61], fill=GOLD)
for i in range(10):
    x0 = cx - 150 + i * 30
    col = GOLD if i < 3 else (255, 255, 255, 50)
    d.rectangle([x0, 82, x0 + 24, 88], fill=col)
shadow_text((cx, 100), 'SUSPICIOUS', f(BC, 20), GOLD, 'ma')

# --- top right: credits and cards
shadow_text((1860, 52), '0 CR', f(BC, 28), W1, 'ra')
for i, c in enumerate([(200, 60, 50), (210, 190, 60), (60, 160, 80), (60, 110, 220), (180, 120, 60)]):
    x0 = 1860 - 5 * 34 + i * 34
    owned = i == 3
    d.rounded_rectangle([x0, 96, x0 + 26, 114], 3, fill=c + ((230,) if owned else (55,)), outline=(255, 255, 255, 90 if owned else 40))

# --- bottom left: health
x, y = 60, 960
d.text((x, y - 42), '+', font=f(B, 40), fill=RED)
shadow_text((x + 40, y - 52), '100', f(B, 64), W1)
d.rectangle([x, y + 30, x + 340, y + 38], fill=(255, 255, 255, 45)); d.rectangle([x, y + 30, x + 340, y + 38], fill=W1)
# small heartbeat trace (a memory of the original HUD, in a minimal version)
pts = []
for i in range(0, 150):
    t = i / 150
    v = 0
    for c in (0.30, 0.78):
        dt = t - c
        v += -18 * math.exp(-(dt * 90) ** 2) + 10 * math.exp(-((dt - 0.02) * 90) ** 2)
    pts.append((x + 190 + i, y - 18 + v))
d.line(pts, fill=(120, 230, 140, 200), width=2)


# --- bottom right: shots in the magazine + reserve, weapon name
x, y = 1860, 960
shadow_text((x, y - 56), '9', f(B, 72), W1, 'ra')
shadow_text((x - 62, y - 24), '/ ∞', f(BC, 30), DIM, 'ra') if False else None
d.text((x - 60, y - 24), '/ ∞', font=f(BC, 30), fill=DIM, anchor='ra')
# bullets of the magazine as marks
for i in range(12):
    xx = x - 12 * 14 + i * 14
    d.rounded_rectangle([xx, y + 26, xx + 8, y + 44], 2, fill=W1 if i < 9 else (255, 255, 255, 45))
shadow_text((x, y + 54), 'PPK-S  ·  SILENCED', f(BC, 20), GOLD, 'ra')

# --- discreet sight
d.ellipse([957, 537, 963, 543], fill=(255, 255, 255, 170))

# --- pickup notice (replaces the message box)
shadow_text((60, 640), '+1 FOOD TOKEN', f(BC, 24), W1)
shadow_text((60, 672), 'Guard alerted', f(R, 22), GOLD)

bg.alpha_composite(hud)
bg.convert('RGB').save('/tmp/mockup_hud.png')
