"""Mani di Stone sulla cloche del minigioco di volo (sprite nuovo).

Disegna la cloche della navetta con le due mani guantate che la impugnano,
vista dal posto di pilotaggio. Il gioco muove lo sprite seguendo il mirino.

Output:
  - mod/bstone_mod/gfx/fl_yoke.bsm : sprite per il minigioco (0 = trasparente)
  - tools/artgen/flight/fl_yoke.png : anteprima

Uso: python3 tools/artgen/gen_flight_hands.py
"""
import math
import os
import struct
import sys

import numpy as np
from PIL import Image

import paths

# gen_weapons legge la palette da argv: gli si passano argomenti finti
sys.argv = ["x", "/tmp/unused", paths.VGAPAL]
import gen_weapons as gw  # noqa: E402
from sdf_render import Shape, render, rot_x, rot_z, sd_round_box, sd_capsule, sd_cyl_z, sd_tapered_capsule  # noqa: E402

OUT = paths.GFX
PREVIEW = os.path.join(paths.HERE, "flight")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREVIEW, exist_ok=True)

PAL = gw.PAL
W3 = np.array([3, 4, 2])


# --- conversione in palette e salvataggio (come gen_flight.py) ----------------

def quant(rgb, alpha=None, thr=0.5):
	h, w, _ = rgb.shape
	flat = rgb.reshape(-1, 3).astype(float)
	idx = np.zeros(len(flat), np.uint8)
	for i in range(0, len(flat), 4096):
		d = ((flat[i:i + 4096, None, :] - PAL[None, 1:, :]) ** 2 * W3).sum(axis=2)
		idx[i:i + 4096] = np.argmin(d, axis=1) + 1
	idx = idx.reshape(h, w)
	if alpha is not None:
		idx[alpha < thr] = 0
	return idx


def save(name, idx):
	h, w = idx.shape
	with open(os.path.join(OUT, name + ".bsm"), "wb") as f:
		f.write(b"BSM1" + struct.pack("<HH", w, h) + idx.astype(np.uint8).tobytes())
	rgb = PAL[idx].astype(np.uint8)
	a = ((idx > 0) * 255).astype(np.uint8)
	Image.fromarray(np.dstack([rgb, a]), "RGBA").save(os.path.join(PREVIEW, name + ".png"))


def outline(idx):
	k = gw.nearest((12, 10, 14))
	out = idx.copy()
	m = idx > 0
	nb = np.zeros_like(m)
	nb[1:] |= m[:-1]
	nb[:-1] |= m[1:]
	nb[:, 1:] |= m[:, :-1]
	nb[:, :-1] |= m[:, 1:]
	out[(~m) & nb] = k
	return out


def box(b, r):
	return lambda p: sd_round_box(p, b, r)


def cap(a, b, r):
	return lambda p: sd_capsule(p, a, b, r)


def sph(r):
	return lambda p: np.linalg.norm(p, axis=-1) - r


# --- colori -------------------------------------------------------------------
FRAME = (58, 62, 72)        # lamiera del cruscotto
FRAME2 = (34, 36, 44)
METAL = (150, 154, 166)     # metallo della cloche
METAL2 = (104, 108, 120)
RUBBER = (30, 30, 34)       # impugnature
GLOVE = (196, 104, 34)      # guanto di Stone (come le armi a piedi)
GLOVE2 = (224, 132, 52)
GLOVE3 = (255, 176, 96)
SLEEVE = (62, 68, 94)       # manica della tuta
SLEEVE2 = (44, 48, 68)
LAMP = (255, 160, 40)
LAMP2 = (90, 230, 255)


def ring(R, t):
	"""anello sottile nel piano xy, con spessore t in z."""
	return lambda p: np.maximum(np.abs(np.linalg.norm(p[:, :2], axis=-1) - R) - t, np.abs(p[:, 2]) - t)


def yoke_and_hands():
	s = []
	# piantone che sale dal cruscotto fino al mozzo della cloche
	s.append(Shape(cap((0.0, -2.6, 0.30), (0.0, -0.15, 0.05), 0.55), METAL, 0.35, 20))
	s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.9, -0.16, 0.16), (110, 116, 130), 0.25, 14, pos=(0.0, -1.9, 0.2)))
	for k in range(3):                                                                        # soffietto di gomma
		s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.62 - k * 0.04, -0.05, 0.05), RUBBER, 0.2, 10,
			pos=(0.0, -1.45 + k * 0.24, 0.14)))
	# mozzo e razze
	s.append(Shape(box((0.42, 0.34, 0.22), 0.16), METAL, 0.7, 40, pos=(0.0, -0.05, 0.0)))
	for a in (0.0, 0.55, -0.55):                                                             # razza bassa e due laterali
		s.append(Shape(box((1.05, 0.13, 0.13), 0.06), METAL2, 0.5, 24, pos=(math.sin(a) * 0.55, -0.05 - math.cos(a) * 0.55, 0.0),
			rot=rot_z(a - math.pi / 2)))
	# corona (volante) con impugnature ispessite a destra e a sinistra
	s.append(Shape(ring(1.18, 0.12), METAL, 0.75, 40))
	for sx in (-1, 1):                                                                         # impugnature in gomma
		s.append(Shape(cap((sx * 1.18, -0.34, -0.10), (sx * 1.18, 0.34, 0.10), 0.18), RUBBER, 0.3, 14))
	# pulsanti sul mozzo
	s.append(Shape(sph(0.08), LAMP, emissive=True, pos=(0.0, 0.06, -0.22)))
	s.append(Shape(sph(0.06), LAMP2, emissive=True, pos=(0.0, -0.16, -0.22)))

	# mani guantate che stringono la corona ai due lati
	for sx in (-1, 1):
		ax = sx * 1.18
		# dorso della mano, davanti alla corona (verso il pilota)
		s.append(Shape(box((0.34, 0.52, 0.30), 0.13), GLOVE, 0.3, 16, pos=(ax, -0.02, -0.14)))
		s.append(Shape(box((0.30, 0.11, 0.24), 0.05), GLOVE3, 0.35, 18, pos=(ax, 0.31, -0.36)))   # nocche in alto
		# quattro dita affacciate una sopra l'altra, con il solco in mezzo
		for k in range(4):
			const_y = 0.22 - (k * 0.16)
			s.append(Shape(box((0.28, 0.12, 0.22), 0.05), GLOVE2 if (k % 2) else GLOVE, 0.3, 16,
				pos=(ax, const_y, -0.36)))
		# pollice sotto, verso l'interno
		s.append(Shape(cap((ax - sx * 0.15, -0.28, -0.32), (ax - sx * 0.05, -0.36, -0.16), 0.09), GLOVE3, 0.3, 16))
		# polsino e polso della tuta
		s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.22, -0.07, 0.07), GLOVE3, 0.3, 14,
			pos=(ax + sx * 0.02, -0.30, -0.42)))
		s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 0.27, -0.22, 0.22), SLEEVE, 0.2, 10,
			pos=(ax + sx * 0.06, -0.42, -0.62)))

	rgb, a = render(s, 118, 72, (0.0, 1.15, -3.95), (0.0, -0.05, 0.3), fov_deg=42,
		light=(-0.45, 0.75, -0.55), ss=3)
	return outline(quant(rgb * 255, a))


save("fl_yoke", yoke_and_hands())
print("ok: gfx/fl_yoke.bsm")
