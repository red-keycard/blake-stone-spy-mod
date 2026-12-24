"""Pixel art delle armi del mod, nello stile degli sprite originali di Blake Stone.

Ogni pixel qui e' un "pixel sprite": in gioco viene disegnato come blocco 2x2,
come le armi originali (sprite 64x64 scalati a 128).
Output:
  - <nome>.bsm  : formato del mod (indici della palette del gioco, 0 = trasparente)
  - <nome>.png  : anteprima modificabile
"""
import math
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

OUT = sys.argv[1]
PAL_SRC = sys.argv[2]

# --- palette del gioco -------------------------------------------------------
vals = [int(v, 16) for v in re.findall(r"0x([0-9A-Fa-f]{2})", open(PAL_SRC).read().split("vgapal[768] =")[1])][:768]
PAL = np.array([(vals[i * 3] * 4, vals[i * 3 + 1] * 4, vals[i * 3 + 2] * 4) for i in range(256)], dtype=float)


def nearest(rgb):
    d = ((PAL[1:] - np.array(rgb)) ** 2 * np.array([3, 4, 2])).sum(axis=1)
    return int(np.argmin(d)) + 1


# --- colori ----------------------------------------------------------------------
C = {
    "K": (14, 12, 12),      # contorno
    # metallo brunito (pistola)
    "m0": (28, 29, 34), "m1": (44, 46, 54), "m2": (64, 66, 76), "m3": (90, 93, 104),
    "m4": (124, 127, 138), "m5": (170, 173, 182),
    # acciaio lucido (lama)
    "s1": (96, 104, 116), "s2": (140, 148, 160), "s3": (186, 194, 204), "s4": (230, 236, 240),
    # guanto (campionato dallo sprite originale)
    "ga": (80, 36, 0), "gb": (101, 48, 0), "gc": (137, 68, 4), "gd": (153, 76, 8),
    "ge": (174, 89, 12), "gf": (194, 101, 16), "gg": (206, 129, 56), "gh": (222, 174, 125),
    # legno (balestra)
    "w1": (70, 40, 20), "w2": (100, 60, 30), "w3": (134, 86, 44), "w4": (170, 116, 64),
    # polimero nero
    "p1": (30, 30, 34), "p2": (48, 48, 54), "p3": (70, 70, 78),
    # corda / piume / fiamma
    "st": (200, 196, 170), "fl": (190, 40, 30), "fy": (250, 230, 140), "fw": (255, 250, 220),
    "sm": (150, 150, 150),
}


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[None] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h and c is not None:
            self.px[y][x] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[y][x]
        return None

    def hspan(self, y, x0, x1, colors):
        """Riempie una riga da x0 a x1 con una rampa di colori (sinistra scuro -> destra chiaro)."""
        x0, x1 = int(round(x0)), int(round(x1))
        n = x1 - x0 + 1
        for i, x in enumerate(range(x0, x1 + 1)):
            t = i / max(n - 1, 1)
            self.set(x, y, colors[min(int(t * len(colors)), len(colors) - 1)])

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.set(x, y, c)

    def outline(self, color="K"):
        out = [row[:] for row in self.px]
        for y in range(self.h):
            for x in range(self.w):
                if self.px[y][x] is None:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        n = self.get(x + dx, y + dy)
                        if n is not None and n != color:
                            out[y][x] = color
                            break
        self.px = out

    def paste(self, other, ox, oy):
        for y in range(other.h):
            for x in range(other.w):
                c = other.px[y][x]
                if c is not None:
                    self.set(x + ox, y + oy, c)

    def thick_line(self, x0, y0, x1, y1, w0, w1, ramp, steps=None):
        """Segmento spesso con ombreggiatura trasversale (ramp: da un bordo all'altro)."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = steps or int(length * 3) + 2
        nx, ny = -(y1 - y0) / length, (x1 - x0) / length
        for i in range(steps + 1):
            t = i / steps
            cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            w = w0 + (w1 - w0) * t
            k = max(int(w * 2), 1)
            for j in range(-k, k + 1):
                s = j / (2.0)
                if abs(s) > w / 2 + 0.01:
                    continue
                u = (s + w / 2) / max(w, 0.01)
                c = ramp[min(int(u * len(ramp)), len(ramp) - 1)]
                self.set(cx + nx * s, cy + ny * s, c)

    def poly(self, pts, color_fn):
        """Riempie un poligono; color_fn(x, y) -> chiave colore (o un colore fisso)."""
        from PIL import ImageDraw
        m = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(m).polygon([(float(x), float(y)) for x, y in pts], fill=255)
        a = np.array(m)
        for y in range(self.h):
            for x in range(self.w):
                if a[y, x]:
                    self.set(x, y, color_fn(x, y) if callable(color_fn) else color_fn)

    def save(self, name):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        idx = np.zeros((self.h, self.w), dtype=np.uint8)
        cache = {}
        for y in range(self.h):
            for x in range(self.w):
                c = self.px[y][x]
                if c is None:
                    continue
                rgb = C[c]
                if c not in cache:
                    cache[c] = nearest(rgb)
                idx[y, x] = cache[c]
                p = PAL[cache[c]]
                img.putpixel((x, y), (int(p[0]), int(p[1]), int(p[2]), 255))
        img.resize((self.w * 4, self.h * 4), Image.NEAREST).save(os.path.join(OUT, name + ".png"))
        with open(os.path.join(OUT, name + ".bsm"), "wb") as f:
            f.write(b"BSM1" + struct.pack("<HH", self.w, self.h) + idx.tobytes())


GLOVE = ["ga", "gb", "gc", "gd", "ge", "gf", "gg", "gh"]

# =============================================================================
# Pistola silenziata (vista da dietro, impugnata a due mani)
# =============================================================================
PW, PH = 46, 46


def grip_hand(cv, x0, y0):
    """Mano guantata che stringe l'impugnatura (pugno con dita a fasce)."""
    # palmo/dita: quattro fasce arrotondate una sotto l'altra
    for i in range(4):
        y = y0 + 3 + i * 3.2
        w = 12 + i * 0.8
        cv.poly([(x0 - 2 + i * 0.6, y), (x0 + w, y - 1), (x0 + w + 1.5, y + 2.6), (x0 - 1 + i * 0.6, y + 3.4)],
                lambda x, yy, xs=x0: GLOVE[min(7, 2 + int((x - xs) / 2.2))])
        cv.hspan(int(y + 3), x0 - 1 + i * 0.6, x0 + w, ["gb", "gc"])          # piega tra le dita
    # pollice che corre lungo il fianco del carrello
    cv.thick_line(x0 + 1, y0 + 2, x0 - 6, y0 - 4, 3.2, 2.6, ["gc", "ge", "gg", "gh"])
    # dorso della mano e polso verso il bordo
    cv.poly([(x0 + 10, y0), (x0 + 22, y0 + 4), (x0 + 24, PH), (x0 + 6, PH), (x0 + 10, y0 + 12)],
            lambda x, y: GLOVE[min(7, 2 + int((x - x0 - 6) / 3))])


def pistol_base(slide_back=0):
    """Pistola semiautomatica silenziata, vista di tre quarti (canna verso il centro schermo)."""
    cv = Canvas(PW, PH)
    sb = slide_back
    # silenziatore: cilindro che si allontana verso l'alto a sinistra
    cv.thick_line(17 + sb * 0.5, 13 + sb * 0.5, 9, 0, 6.2, 4.4, ["m1", "m2", "m3", "m4", "m5", "m3", "m2"])
    cv.thick_line(16.2 + sb * 0.5, 11.6 + sb * 0.5, 15.2, 10, 6.4, 6.2, ["m0", "m1", "m2", "m1"])   # anello
    cv.set(9, 0, "K"); cv.set(10, 0, "K"); cv.set(9, 1, "m0")
    # carrello: faccia superiore (scura) + fianco (chiaro) in prospettiva
    fx, fy = 16 + sb * 0.6, 12 + sb * 0.6       # davanti (lontano)
    rx, ry = 33 + sb, 25 + sb                   # dietro (vicino)
    cv.poly([(fx - 2, fy - 2), (fx + 3, fy - 3), (rx + 4, ry - 6), (rx - 3, ry - 3)],
            lambda x, y: "m3" if (x + y) % 7 else "m2")                                  # dorso
    cv.poly([(fx - 2, fy - 2), (rx - 3, ry - 3), (rx - 2, ry + 4), (fx - 1, fy + 3)],
            lambda x, y: ["m2", "m3", "m4", "m4", "m3"][min(4, max(0, int((y - (fy + (x - fx) * (ry - fy) / max(rx - fx, 1))) + 3)))])
    # spigolo luminoso tra dorso e fianco
    cv.thick_line(fx - 2, fy - 2, rx - 3, ry - 3, 0.8, 0.8, ["m5"])
    # finestra di espulsione
    cv.poly([(rx - 11, ry - 9), (rx - 6, ry - 6.5), (rx - 6, ry - 4.5), (rx - 11, ry - 7)], "m0")
    # zigrinatura posteriore
    for k in range(3):
        cv.thick_line(rx - 5 + k * 1.3, ry - 3.5 + k * 0.6, rx - 5 + k * 1.3, ry + 2 + k * 0.6, 0.5, 0.5, ["m1"])
    # mire: tacca posteriore e mirino
    cv.rect(rx - 1, ry - 7, rx + 1, ry - 6, "m1")
    cv.set(rx, ry - 7, "fw")
    cv.rect(fx + 1, fy - 4, fx + 1, fy - 3, "m4")
    # fusto sotto il carrello + ponticello del grilletto
    cv.poly([(fx + 6, fy + 5), (rx - 2, ry + 4), (rx - 4, ry + 8), (fx + 9, fy + 9)], "p2")
    cv.thick_line(rx - 14, ry + 4, rx - 13, ry + 10, 1.2, 1.2, ["p1"])
    cv.thick_line(rx - 13, ry + 10, rx - 7, ry + 11, 1.2, 1.2, ["p1"])
    # impugnatura (polimero) che scende verso destra
    cv.poly([(rx - 7, ry + 3), (rx + 2, ry + 2), (rx + 7, PH), (rx - 3, PH)],
            lambda x, y: ["p1", "p2", "p3", "p2"][min(3, max(0, int((x - (rx - 7) - (y - ry) * 0.45) / 3)))])
    grip_hand(cv, rx - 10, ry + 3)
    cv.outline()
    return cv


def muzzle_flash(cv, strength):
    # e' silenziata: piccolo lampo e sbuffo di fumo all'uscita
    pts = [(9, 0, "fw"), (8, 0, "fy"), (10, 1, "fy"), (8, 1, "fy"), (9, 2, "fy"),
           (7, 0, "sm"), (11, 0, "sm"), (8, 2, "sm"), (10, 2, "sm")]
    for x, y, c in pts[: 3 + strength * 3]:
        cv.set(x, y, c)


def make_pistol():
    pistol_base(0).save("pistol_0")
    for i, (kick, back, flash) in enumerate([(3, 2, 2), (2, 1, 1), (1, 0, 0), (0, 0, 0)], start=1):
        base = pistol_base(back)
        cv = Canvas(PW, PH)
        cv.paste(base, kick // 2, -kick)
        for y in range(PH - kick - 1, PH):          # prolunga il polso fino al bordo
            for x in range(PW):
                c = base.get(x - kick // 2, PH - 1)
                if c is not None:
                    cv.set(x, y, c)
        if flash:
            muzzle_flash(cv, flash)
        cv.save(f"pistol_{i}")


# =============================================================================
# Coltello da combattimento
# =============================================================================
KW, KH = 60, 46


def fist(cv, x, y, scale=1.0):
    """Pugno guantato visto dal dorso: quattro dita piegate + pollice sopra."""
    w = 13 * scale
    x0 = x - w / 2
    for i in range(4):                                   # dita piegate (fasce orizzontali)
        yy = y + 1 + i * 2.6
        cv.poly([(x0 + i * 0.5, yy), (x0 + w, yy - 0.8), (x0 + w + 0.6, yy + 2.4), (x0 + i * 0.5, yy + 2.8)],
                lambda px, py: GLOVE[min(7, 2 + int((px - x0) / 2.4))])
        cv.hspan(int(yy + 2.8), x0 + i * 0.5, x0 + w, ["gb", "gc"])
    for k in range(4):                                   # nocche illuminate
        cv.set(x0 + 1.5 + k * 3.1, y + 1, "gh")
    cv.thick_line(x0 - 1, y + 2, x0 + w * 0.55, y - 1, 2.8, 2.2, ["gc", "ge", "gg", "gh"])   # pollice
    for yy in range(int(y + 11), KH):                    # polso fino al bordo
        hw = 6.2 * scale + (yy - y - 11) * 0.3
        cv.hspan(yy, x - hw + 1, x + hw + 1, ["gb", "gc", "gd", "ge", "gf", "gg"])


def knife(cv, hx, hy, angle_deg, length=22, flip=False):
    """Lama che parte dal pugno (hx, hy) con un angolo (0 = su, positivo = verso sinistra)."""
    a = math.radians(angle_deg)
    dx, dy = -math.sin(a), -math.cos(a)
    # guardia
    gx, gy = hx + dx * 1.5, hy + dy * 1.5
    px, py = -dy, dx
    cv.thick_line(gx - px * 4, gy - py * 4, gx + px * 4, gy + py * 4, 2.0, 2.0, ["p1", "p2", "p3"])
    # lama: dorso scuro, filo chiaro, punta affusolata
    tx, ty = hx + dx * length, hy + dy * length
    ramp = ["s1", "s2", "s3", "s4", "s3"] if not flip else ["s3", "s4", "s3", "s2", "s1"]
    cv.thick_line(gx + dx, gy + dy, tx, ty, 4.2, 0.6, ramp)
    # scanalatura
    cv.thick_line(gx + dx * 3, gy + dy * 3, gx + dx * (length * 0.55), gy + dy * (length * 0.55), 0.8, 0.8, ["s1"])


def streak(cv, cx, cy, r, a0, a1, color="s3"):
    for i in range(40):
        t = a0 + (a1 - a0) * i / 39
        x, y = cx + math.cos(t) * r, cy + math.sin(t) * r
        if i % 2 == 0:
            cv.set(x, y, color)
        if i % 3 == 0:
            cv.set(x, y + 1, "s2")


def make_knife():
    # riposo: in basso a destra, lama verso l'alto/sinistra
    cv = Canvas(KW, KH)
    knife(cv, 44, 33, 28, 21)
    fist(cv, 44, 32)
    cv.outline(); cv.save("knife_idle")
    # caricamento: mano alzata a destra, lama verso destra
    cv = Canvas(KW, KH)
    knife(cv, 48, 24, -35, 20)
    fist(cv, 48, 23)
    cv.outline(); cv.save("knife_wind")
    # fendente 1: al centro, lama orizzontale verso sinistra + scia
    cv = Canvas(KW, KH)
    streak(cv, 30, 30, 20, math.radians(-150), math.radians(-30))
    knife(cv, 32, 26, 80, 22)
    fist(cv, 32, 25)
    cv.outline(); cv.save("knife_slash1")
    # fendente 2: in basso a sinistra, lama verso il basso/sinistra
    cv = Canvas(KW, KH)
    streak(cv, 28, 24, 22, math.radians(-170), math.radians(-60))
    knife(cv, 16, 34, 110, 20)
    fist(cv, 16, 33)
    cv.outline(); cv.save("knife_slash2")


# =============================================================================
# Balestra (vista da dietro)
# =============================================================================
BW, BH = 76, 46


def crossbow(loaded=True):
    cv = Canvas(BW, BH)
    cx = BW / 2 - 0.5
    prod_y = 12
    span = 34 if loaded else 36
    bend = 4 if loaded else 1.5
    # archi (flettenti): curva che si piega verso il giocatore
    for side in (-1, 1):
        pts = []
        for i in range(30):
            t = i / 29
            x = cx + side * (3 + t * span)
            y = prod_y + bend * t * t * 2
            pts.append((x, y))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            cv.thick_line(x0, y0, x1, y1, 3.4 - abs(x0 - cx) / 30, 3.4 - abs(x1 - cx) / 30, ["p1", "p2", "p3", "p2"])
    tipL = (cx - 3 - span, prod_y + bend * 2)
    tipR = (cx + 3 + span, prod_y + bend * 2)
    # corda
    nut_y = 30
    if loaded:
        for tip in (tipL, tipR):
            n = 40
            for i in range(n + 1):
                t = i / n
                cv.set(tip[0] + (cx - tip[0]) * t, tip[1] + (nut_y - tip[1]) * t, "st")
    else:
        cv.hspan(int(tipL[1]), tipL[0], tipR[0], ["st"])
    # fusto / binario centrale (legno) che si allarga verso il basso
    for y in range(2, BH):
        t = (y - 2) / (BH - 3)
        hw = 2.2 + t * 4.5
        cv.hspan(y, cx - hw, cx + hw, ["w1", "w2", "w3", "w4", "w3", "w2"])
    cv.rect(cx - 0.5, 2, cx + 0.5, nut_y, "w1")         # scanalatura del dardo
    # staffa frontale
    cv.thick_line(cx - 3, 3, cx + 3, 3, 1.4, 1.4, ["p2", "p3"])
    cv.rect(cx - 3, 0, cx - 2, 3, "p2"); cv.rect(cx + 2, 0, cx + 3, 3, "p2")
    # noce (meccanismo di sgancio)
    cv.rect(cx - 2.5, nut_y, cx + 2.5, nut_y + 2, "p2")
    if loaded:
        # dardo nella scanalatura: punta in alto, impennaggio vicino alla noce
        cv.rect(cx - 0.4, 0, cx + 0.4, nut_y - 1, "s2")
        cv.set(cx, 0, "s4"); cv.set(cx - 1, 1, "s3"); cv.set(cx + 1, 1, "s3"); cv.set(cx, 1, "s4")
        for y in range(nut_y - 6, nut_y - 1):
            cv.set(cx - 1.5, y, "fl"); cv.set(cx + 1.5, y, "fl")
    # mano sotto al fusto
    for y in range(36, BH):
        t = (y - 36) / (BH - 37)
        hw = 8 + t * 6
        cv.hspan(y, cx - hw, cx + hw, GLOVE[1:])
    for x in range(int(cx - 7), int(cx + 8), 3):
        cv.set(x, 38, "gc"); cv.set(x + 1, 38, "gh")
    cv.outline()
    return cv


def make_crossbow():
    crossbow(True).save("crossbow_loaded")
    crossbow(False).save("crossbow_fired")


# =============================================================================
# Icone per la barra di stato (vista di lato, stile ciano come le originali)
# =============================================================================

def make_icons():
    ramp = ["p1", "p2", "p3"]
    # coltello
    cv = Canvas(26, 12)
    cv.thick_line(2, 7, 9, 7, 3.0, 3.0, ["p1", "p2", "p3", "p2"])          # manico
    cv.thick_line(9, 5, 9, 9, 1.4, 1.4, ["m3"])                             # guardia
    cv.thick_line(10, 6.5, 24, 5, 3.4, 0.6, ["s1", "s2", "s3", "s4"])      # lama
    cv.outline(); cv.save("icon_knife")
    # balestra a impulsi
    C["cy"] = (60, 230, 255); C["cyd"] = (20, 150, 190)
    cv = Canvas(26, 12)
    cv.thick_line(2, 8, 22, 6, 2.6, 2.2, ["p1", "p2", "p3", "m4"])         # corpo
    cv.thick_line(4, 6.6, 20, 5.2, 0.6, 0.6, ["cy"])                        # luce laterale
    cv.thick_line(18, 1, 20, 11, 1.6, 1.6, ramp)                            # bracci
    cv.thick_line(19, 1, 11, 6, 0.6, 0.6, ["cy"]); cv.thick_line(20, 11, 11, 6.5, 0.6, 0.6, ["cy"])
    cv.thick_line(11, 6, 25, 5.5, 0.7, 0.7, ["s3"])                         # dardo
    cv.set(25, 5, "cy")
    cv.thick_line(6, 9, 7, 11, 1.4, 1.4, ["p2"])                            # grilletto
    cv.outline(); cv.save("icon_crossbow")
    # granata
    cv = Canvas(26, 12)
    for y in range(12):
        for x in range(26):
            if (x - 13) ** 2 + ((y - 6.5) * 1.1) ** 2 <= 22:
                cv.set(x, y, "p2" if x < 13 else "p3")
    cv.hspan(6, 8.5, 17.5, ["cyd", "cy", "cy", "cyd"])
    cv.rect(12, 0, 14, 1, "m4"); cv.set(13, 0, "fl")
    cv.outline(); cv.save("icon_grenade")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    make_pistol()
    make_knife()
    make_crossbow()
    make_icons()
