"""Texture del livello 0 (strada davanti allo STAR Institute): facciate 64x64 e pavimenti HD 256x256.

Uso: python3 tools/artgen/gen_street_textures.py [--sheet FILE.png]
Scrive solo in maps/map_11_walls (le pagine dell'insegna, 64-75, restano di gen_entrance.py) e hd/fl_st_*.png. Tutto originale.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_level_textures as T  # noqa: E402
from gen_level_textures import El, Q, R, blank, grain, text, tile_noise, vshade  # noqa: E402

rng = T.rng = np.random.default_rng(1100)
from gen_street_textures_codes import CODES  # noqa: E402


def bricks(c=(108, 50, 34), mortar=(58, 48, 44), var=14):
    im, d = blank(mortar)
    for j in range(13):
        for i in range(-1, 6):
            v = int(rng.integers(-var, var)); k = tuple(max(0, min(255, q + v)) for q in c); x = i * 12 + (6 if j % 2 else 0)
            R(d, x + .5, j * 5 + .5, x + 11.6, j * 5 + 4.6, k, tuple(min(255, q + 26) for q in k), tuple(int(q * .6) for q in k), .5)
    return im, d


def window(d, x, y, w, h, lit, curtain=False):
    R(d, x - 2, y - 2, x + w + 2, y + h + 3, (128, 120, 108), (170, 162, 148), (70, 64, 58))
    c = (250, 206, 112) if lit else (18, 26, 42); R(d, x, y, x + w, y + h, c)
    if lit:
        R(d, x, y + h * .62, x + w, y + h, (226, 158, 66)); El(d, x + w * .66, y + h * .72, 2.2, (70, 40, 22)); R(d, x + w * .66 - 2, y + h * .8, x + w * .66 + 2, y + h, (70, 40, 22))
        if curtain: R(d, x, y, x + w * .24, y + h, (164, 60, 40)); R(d, x + w * .76, y, x + w, y + h, (164, 60, 40))
    else:
        d.polygon([(x * Q, (y + h) * Q), ((x + w * .5) * Q, y * Q), ((x + w * .8) * Q, y * Q), ((x + w * .3) * Q, (y + h) * Q)], fill=(34, 48, 72))
    R(d, x + w / 2 - .6, y, x + w / 2 + .6, y + h, (92, 86, 78)); R(d, x, y + h * .45, x + w, y + h * .45 + 1.2, (92, 86, 78)); R(d, x - 3, y + h + 2, x + w + 3, y + h + 4, (150, 142, 128), (196, 188, 172), (80, 74, 66))


def brick(kind):
    im, d = bricks((92, 42, 30) if kind != 'dark' else (62, 40, 36))
    if kind == 'win': window(d, 8, 12, 19, 32, True, True); window(d, 38, 12, 19, 32, False)
    if kind == 'dark': window(d, 21, 12, 22, 30, False); R(d, 44, 34, 60, 46, (120, 124, 130), (170, 174, 180), (60, 62, 68)); [R(d, 46, 36 + k * 2.4, 58, 37 + k * 2.4, (60, 62, 68)) for k in range(4)]
    if kind == 'fire':
        window(d, 12, 8, 16, 26, True); [R(d, x, 0, x + 1.4, 64, (30, 30, 34)) for x in (6, 34, 58)]; R(d, 4, 38, 60, 41, (44, 44, 50), (96, 98, 106)); [R(d, x, 26, x + 1, 38, (38, 38, 44)) for x in range(6, 60, 5)]; R(d, 4, 25, 60, 26.5, (52, 52, 58), (100, 102, 110)); [R(d, 40 + k * 2, 64 - k * 3.4, 48 + k * 2, 65.2 - k * 3.4, (60, 60, 66)) for k in range(7)]
    if kind == 'pipe':
        R(d, 10, 0, 15, 64, (86, 92, 90), (140, 148, 144), (40, 44, 44)); [R(d, 8.5, y, 16.5, y + 3, (70, 74, 74), (120, 126, 124)) for y in (12, 40)]; R(d, 34, 26, 54, 40, (70, 74, 78), (120, 124, 130), (34, 36, 40), 1.4); [R(d, 36, 29 + k * 2.6, 52, 30.4 + k * 2.6, (24, 26, 28)) for k in range(4)]; R(d, 28, 0, 29.4, 26, (30, 30, 32)); R(d, 28, 25, 40, 26.4, (30, 30, 32))
    if kind == 'poster':
        for x, y, c, t in ((6, 14, (214, 196, 150), 'JAZZ'), (24, 10, (40, 74, 108), 'STAR'), (43, 16, (170, 40, 34), 'VOTE')):
            R(d, x, y, x + 15, y + 24, c, tuple(min(255, k + 30) for k in c), tuple(int(k * .6) for k in c)); text(d, t, x + 7.5, y + 5, 5, (240, 232, 210) if sum(c) < 400 else (50, 30, 24)); El(d, x + 7.5, y + 14, 4, tuple(int(k * .5) for k in c)); R(d, x + 3, y + 20, x + 12, y + 21.4, (230, 224, 206) if sum(c) < 400 else (80, 60, 44))
    if kind == 'graffiti':
        for k, c in enumerate(((60, 190, 210), (230, 90, 150), (240, 200, 60))):
            pts = [((6 + i * 7.4) * Q, (30 + k * 4 + 9 * np.sin(i * 1.5 + k)) * Q) for i in range(8)]; d.line(pts, fill=c, width=int(3.2 * Q), joint='curve')
        d.line([((6 + i * 7.4) * Q, (30 + 9 * np.sin(i * 1.5)) * Q) for i in range(8)], fill=(16, 16, 20), width=3)
    return vshade(grain(im, 6), 1.0, .72)


def shop(kind):
    im, d = bricks((84, 40, 30)); cfg = {'bar': ((60, 20, 40), (255, 70, 130), 'BAR'), 'cafe': ((30, 62, 46), (255, 206, 90), 'CAFE'), 'books': ((36, 44, 78), (236, 226, 190), 'BOOKS'), 'pharm': ((226, 230, 226), (40, 200, 90), 'PHARMACY'), 'hotel': ((74, 50, 26), (255, 176, 60), 'HOTEL')}[kind]
    base, neon, name = cfg; R(d, 0, 6, 64, 19, base, tuple(min(255, c + 40) for c in base), tuple(int(c * .5) for c in base), 1.2); text(d, name, 32, 12.5, 9 if len(name) < 7 else 7.5, neon)
    R(d, 2, 21, 62, 62, (34, 32, 36), (90, 86, 84), (14, 14, 16), 1); R(d, 4, 23, 42, 54, (246, 196, 104)); R(d, 4, 42, 42, 54, (212, 142, 64)); R(d, 46, 23, 60, 62, (196, 146, 76), (120, 84, 40), (120, 84, 40), 1.4); R(d, 48, 26, 58, 44, (252, 214, 130)); El(d, 48, 50, 1, (240, 230, 200)); R(d, 2, 55, 44, 62, base, tuple(min(255, c + 30) for c in base))
    if kind == 'bar': [R(d, 7 + k * 5, 33 - k % 2, 9 + k * 5, 41, [(60, 130, 70), (150, 60, 40), (90, 140, 180)][k % 3]) for k in range(7)]; R(d, 4, 41, 42, 43, (90, 50, 26)); R(d, 12, 44, 14, 54, (60, 34, 20)); R(d, 28, 44, 30, 54, (60, 34, 20)); El(d, 13, 43.5, 4, (100, 40, 34), 1.6); El(d, 29, 43.5, 4, (100, 40, 34), 1.6)
    if kind == 'cafe': [R(d, 4 + k * 5.4, 21, 9.4 + k * 5.4, 28, (190, 50, 40) if k % 2 else (236, 228, 210)) for k in range(7)]; El(d, 15, 45, 6, (110, 66, 34), 1.8); R(d, 14, 46, 16, 54, (70, 40, 22)); El(d, 32, 41, 4, (60, 36, 28)); R(d, 28, 43, 36, 54, (50, 60, 90))
    if kind == 'books': [R(d, 6 + k * 3.4, 28 + j * 12 - (k * 7 % 3), 8.8 + k * 3.4, 36 + j * 12, [(150, 40, 34), (40, 80, 120), (50, 110, 60), (190, 150, 60), (90, 50, 100)][(k + j) % 5]) for k in range(10) for j in range(2)]; [R(d, 4, 36 + j * 12, 42, 37.4 + j * 12, (90, 54, 28)) for j in range(2)]
    if kind == 'pharm': R(d, 18, 28, 26, 48, (40, 200, 90)); R(d, 12, 34, 32, 42, (40, 200, 90)); [R(d, 6 + k * 6, 48, 10 + k * 6, 54, (236, 240, 240)) for k in range(6)]
    if kind == 'hotel': R(d, 6, 25, 14, 54, (150, 34, 38)); R(d, 32, 25, 40, 54, (150, 34, 38)); El(d, 23, 30, 5, (255, 244, 206), 3); R(d, 17, 44, 30, 54, (96, 54, 26), (150, 94, 50))
    return vshade(grain(im, 4), 1.06, .82)


def shutter():
    im, d = bricks((84, 40, 30)); R(d, 0, 6, 64, 18, (70, 72, 78), (120, 122, 128), (30, 32, 36), 1.2); text(d, 'CLOSED', 32, 12, 7, (170, 170, 164)); R(d, 3, 20, 61, 62, (96, 102, 110)); [R(d, 3, y, 61, y + 2.4, (112, 118, 126), (156, 162, 170), (54, 58, 64), .6) for y in np.arange(20, 61, 3)]
    d.line([((10 + i * 6) * Q, (42 + 8 * np.sin(i * 1.9)) * Q) for i in range(8)], fill=(200, 60, 120), width=10, joint='curve'); R(d, 28, 58, 36, 61, (40, 42, 48)); return vshade(grain(im, 5), 1.0, .72)


def glass(lit=False):
    im, d = blank((22, 34, 52)); yy = np.linspace(1.5, .7, 256)[:, None, None]; a = np.asarray(im, float) * yy; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for j in range(4):
        for i in range(4):
            x, y = i * 16, j * 15; on = rng.random() < (.62 if lit else .16)
            if on: R(d, x + 1, y + 1, x + 15, y + 14, (236, 214, 150)); R(d, x + 1, y + 10, x + 15, y + 14, (176, 140, 86)); (R(d, x + 4, y + 6, x + 9, y + 10, (60, 70, 86)) if rng.random() < .6 else El(d, x + 8, y + 7, 2, (50, 40, 40)))
            else: d.polygon([((x + 2) * Q, (y + 14) * Q), ((x + 9) * Q, (y + 1) * Q), ((x + 13) * Q, (y + 1) * Q), ((x + 6) * Q, (y + 14) * Q)], fill=(52, 78, 106))
    [R(d, x - .8, 0, x + .8, 60, (120, 130, 144), (176, 186, 200)) for x in range(0, 65, 16)]; [R(d, 0, y - .7, 64, y + .7, (120, 130, 144), (176, 186, 200)) for y in range(0, 61, 15)]; R(d, 0, 59, 64, 64, (84, 88, 96), (140, 146, 156), (40, 42, 48)); return grain(im, 3)


def concrete(kind='plain'):
    a = tile_noise((112, 112, 110), 9, 7) + rng.normal(0, 5, (256, 256, 1)); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); R(d, 0, 0, 64, 1, (70, 70, 70)); R(d, 0, 0, 1, 64, (76, 76, 76)); [El(d, x, y, 1.3, (70, 70, 70)) for x in (10, 54) for y in (12, 44)]
    if kind == 'hazard': [d.polygon([((x) * Q, 40 * Q), ((x + 6) * Q, 40 * Q), ((x + 0) * Q, 50 * Q), ((x - 6) * Q, 50 * Q)], fill=(214, 168, 30)) for x in range(0, 76, 12)]; R(d, 0, 39, 64, 40, (30, 30, 30)); R(d, 0, 50, 64, 51, (30, 30, 30))
    if kind == 'garage': R(d, 0, 26, 64, 33, (190, 150, 40)); text(d, 'P', 32, 14, 14, (236, 236, 230)); [R(d, x, 33, x + .8, 33 + int(rng.integers(4, 18)), (74, 70, 64)) for x in (8, 21, 47)]
    if kind == 'gate': [R(d, x, 6, x + 9, 58, (70, 80, 92), (120, 132, 146), (34, 40, 48)) for x in (4, 18, 32, 46)]
    return vshade(im, 1.02, .74)


def hoarding(sign=False):
    im, d = blank((60, 44, 26))
    for i in range(4):
        v = int(rng.integers(-10, 10)); R(d, i * 16, 4, i * 16 + 15.4, 64, (156 + v, 112 + v, 62 + v), (190 + v, 144 + v, 88 + v), (90, 60, 30), .8); [El(d, i * 16 + x, y, .7, (70, 50, 30)) for x in (3, 12) for y in (10, 34, 58)]
    R(d, 0, 0, 64, 5, (120, 82, 44), (170, 124, 72)); [d.polygon([(x * Q, 44 * Q), ((x + 5) * Q, 44 * Q), ((x - 1) * Q, 52 * Q), ((x - 6) * Q, 52 * Q)], fill=(200, 50, 36)) for x in range(0, 76, 10)]
    if sign: R(d, 10, 10, 54, 40, (240, 196, 40), (255, 228, 120), (120, 90, 10), 1.4); text(d, 'DANGER', 32, 18, 9, (24, 20, 16)); text(d, 'KEEP OUT', 32, 31, 7, (24, 20, 16))
    return vshade(grain(im, 6), 1.0, .72)


def corrugated():
    xx = np.arange(256); k = .72 + .28 * np.sin(xx * 2 * np.pi / 16); a = np.array([112., 118., 122.])[None, None] * k[None, :, None] * np.ones((256, 1, 1)); a += tile_noise((0, 0, 0), 5, 9)[..., :1] * 0; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); R(d, 0, 0, 64, 3, (90, 96, 100), (150, 156, 160)); [El(d, x, y, 5, (110, 66, 38), 2) for x, y in ((14, 58), (50, 61))]; return vshade(grain(im, 7), 1.0, .7)


def lobby(kind='plain'):
    im = T.wood(); d = ImageDraw.Draw(im); R(d, 0, 0, 64, 5, (150, 156, 166), (206, 212, 220), (80, 84, 92)); R(d, 0, 58, 64, 64, (40, 42, 48), (96, 100, 108))
    if kind == 'star':
        El(d, 32, 27, 17, (20, 46, 84)); El(d, 32, 27, 15.4, (34, 74, 128)); pts = [((32 + (13 if k % 2 == 0 else 5.4) * np.sin(k * np.pi / 5)) * Q, (27 - (13 if k % 2 == 0 else 5.4) * np.cos(k * np.pi / 5)) * Q) for k in range(10)]; d.polygon(pts, fill=(240, 202, 96)); R(d, 8, 47, 56, 55, (190, 150, 60), (244, 214, 128), (100, 74, 22)); text(d, 'INSTITUTE', 32, 51, 6, (50, 30, 12))
    if kind == 'plaque': R(d, 14, 12, 50, 40, (30, 34, 42), (150, 156, 166), (150, 156, 166), 1.4); [R(d, 18, 16 + k * 5, 46 - (k * 7) % 12, 18 + k * 5, (120, 220, 200)) for k in range(4)]
    if kind == 'glass': R(d, 4, 8, 60, 54, (24, 40, 62), (150, 156, 166), (150, 156, 166), 1.6); [R(d, 7 + k * 9, 30 - (k * 5) % 13, 13 + k * 9, 52, (14, 20, 34)) for k in range(6)]; [R(d, 8 + k * 9 + (j % 2) * 2, 34 + j * 4, 9.4 + k * 9 + (j % 2) * 2, 35.6 + j * 4, (240, 206, 110)) for k in range(6) for j in range(4)]
    return im


def walls():
    C = CODES
    return {C['BRICK']: brick('plain'), C['BRICK_WIN']: brick('win'), C['BRICK_DARK']: brick('dark'), C['FIRE_ESC']: brick('fire'), C['ALLEY_PIPE']: brick('pipe'), C['ALLEY_POSTER']: brick('poster'), C['GRAFFITI']: brick('graffiti'),
            C['SHOP_BAR']: shop('bar'), C['SHOP_CAFE']: shop('cafe'), C['SHOP_BOOKS']: shop('books'), C['SHOP_PHARM']: shop('pharm'), C['SHOP_HOTEL']: shop('hotel'), C['SHUTTER']: shutter(),
            C['GLASS']: glass(), C['GLASS_LIT']: glass(True), C['STONE']: concrete(), C['STONE2']: concrete('hazard'), C['GARAGE']: concrete('garage'), C['CONC']: concrete('gate'), C['HOARD']: hoarding(), C['HOARD_SIGN']: hoarding(True), C['CORR']: corrugated(),
            C['LOBBY']: lobby(), C['LOBBY_STAR']: lobby('star'), C['LOBBY_PLAQUE']: lobby('plaque'), C['LOBBY_GLASS']: lobby('glass')}


def floors():
    F = {}; yy, xx = np.mgrid[0:256, 0:256]
    def asphalt():
        a = tile_noise((44, 45, 50), 4, 9) + rng.normal(0, 5, (256, 256, 1)); wet = tile_noise((0, 0, 0), 1, 22)
        n = rng.normal(0, 1, (256, 256)); k = np.fft.fftfreq(256); n = np.real(np.fft.ifft2(np.fft.fft2(n) * np.exp(-(k[:, None] ** 2 + k[None] ** 2) * 9000))); n /= n.std(); a = a + np.clip(n - .8, 0, 1.4)[..., None] * np.array([14, 18, 28]); return a
    base = asphalt(); F['asphalt'] = base
    a = asphalt(); a[242:250, 40:216] = (206, 200, 178) + rng.normal(0, 8, (8, 176, 1)); F['line_ew'] = a                    # mezzeria tratteggiata, bordo sud
    a = asphalt(); a[40:216, 124:132] = (206, 200, 178) + rng.normal(0, 8, (176, 8, 1)); F['line_ns'] = a
    a = asphalt(); a[:, 4:11] = (206, 200, 178); F['bay'] = a                                                               # stallo: riga a ovest
    a = asphalt(); [a.__setitem__((slice(16, 240), slice(x, x + 34)), (200, 196, 178) + rng.normal(0, 9, (224, 34, 1))) for x in range(14, 256, 64)]; F['zebra'] = a
    s = tile_noise((104, 102, 98), 5, 4) + rng.normal(0, 4, (256, 256, 1)); s[(yy % 64 < 2) | (xx % 64 < 2)] *= .6; F['sidewalk'] = s
    a = s.copy(); a[222:246] = (142, 140, 134); a[222:225] = (178, 176, 168); a[246:] = (30, 30, 34); F['curb_s'] = a
    a = s.copy(); a[10:34] = (142, 140, 134); a[31:34] = (178, 176, 168); a[:10] = (30, 30, 34); F['curb_n'] = a
    a = tile_noise((92, 94, 100), 4, 5); m = ((xx // 128 + yy // 128) % 2 == 0); a[m] = a[m] * 1.32; a[(yy % 128 < 3) | (xx % 128 < 3)] = (58, 58, 62); F['granite'] = a + rng.normal(0, 4, (256, 256, 1))
    a = np.full((256, 256, 3), (26., 26., 30.))
    for j in range(8):
        for i in range(-1, 8):
            x0 = i * 32 + (16 if j % 2 else 0); v = rng.uniform(.75, 1.2); q = ((xx - x0 - 16) / 14.5) ** 4 + ((yy - j * 32 - 16) / 14) ** 4 < 1; sh = np.clip(1.25 - ((yy - j * 32) / 40), .5, 1.3); a[q] = (np.array([70, 70, 78]) * v * sh[..., None])[q]
    F['cobble'] = a + rng.normal(0, 3, (256, 256, 1))
    a = tile_noise((96, 95, 92), 6, 8) + rng.normal(0, 5, (256, 256, 1)); a[(yy < 3) | (xx < 3)] *= .55
    for _ in range(4):
        x, y = rng.integers(20, 236, 2)
        for _ in range(60): a[max(0, y - 1):y + 1, max(0, x - 1):x + 1] *= .6; x, y = np.clip(x + rng.integers(-2, 3), 1, 254), np.clip(y + rng.integers(-1, 4), 1, 254)
    F['concrete'] = a
    a = tile_noise((78, 56, 36), 10, 9) + rng.normal(0, 9, (256, 256, 1)); F['mud'] = a
    b = a.copy()
    for x0 in (52, 178):
        b[:, x0:x0 + 36] *= .66; g = ((yy + abs(xx - x0 - 18) * .8) % 18 < 7) & (xx >= x0) & (xx < x0 + 36); b[g] *= .62
    F['tracks_ns'] = b; F['tracks_ew'] = b.transpose(1, 0, 2).copy()
    a = tile_noise((112, 88, 56), 6, 4)
    for y in range(0, 256, 52): a[y:y + 4] = (40, 28, 18); a[y + 4:y + 52] *= rng.uniform(.85, 1.12)
    F['planks'] = a
    a = tile_noise((58, 74, 92), 3, 6); a[(yy % 128 < 4) | (xx % 128 < 4)] = (150, 156, 166); q = np.abs(xx % 128 - 64) + np.abs(yy % 128 - 64); a[q < 26] = (186, 182, 172); a[q < 15] = (24, 34, 50); F['lobby'] = a
    a = tile_noise((176, 180, 186), 2, 5); a[(yy % 128 < 4) | (xx % 128 < 4)] = (110, 114, 122); a[(yy % 128 > 44) & (yy % 128 < 84) & (xx % 128 > 16) & (xx % 128 < 112)] = (250, 246, 226); F['lobbyceil'] = a
    a = tile_noise((84, 86, 92), 4, 5); a[(yy % 64 < 3) | (xx % 64 < 3)] = (52, 52, 58); F['roomfloor'] = a
    # emblema dello STAR sulla piazza: 4 tessere
    big = np.concatenate([np.concatenate([F['granite']] * 2, 1)] * 2, 0).copy(); Y, X = np.mgrid[0:512, 0:512]; r = np.hypot(X - 256, Y - 256); big[(r < 236) & (r > 214)] = (196, 156, 66); big[r <= 214] = (26, 52, 88) + rng.normal(0, 4, (512, 512, 1))[r <= 214]
    im = Image.fromarray(np.clip(big, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); d.polygon([(256 + (196 if k % 2 == 0 else 80) * np.sin(k * np.pi / 5), 256 - (196 if k % 2 == 0 else 80) * np.cos(k * np.pi / 5)) for k in range(10)], fill=(214, 176, 84)); big = np.asarray(im, float)
    for j in range(2):
        for i in range(2): F[f'emblem{j}{i}'] = big[j * 256:j * 256 + 256, i * 256:i * 256 + 256]
    return F


def save_all(sheet=None):
    pal = np.array(T.palette()); pal = (pal * 255 if pal.max() <= 1 else pal).astype(np.uint8); prev = []
    dst = os.path.join(T.OUT, 'maps', 'map_11_walls'); os.makedirs(dst, exist_ok=True)
    for code, im in walls().items():
        s = np.asarray(im.resize((64, 64), Image.LANCZOS), float) / 255
        for k, dim in ((0, 1.0), (1, .80)):
            idx = T.quantize(np.clip(s * dim, 0, 1), np.ones((64, 64)), dither=2.2)
            with open(os.path.join(dst, f'page_{(code - 1) * 2 + k}.raw'), 'wb') as fh: fh.write(idx.T.astype(np.uint8).tobytes())
            if k == 0: prev.append((str(code), Image.fromarray(pal[idx])))
    for n, a in floors().items():
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA'); im.save(os.path.join(T.OUT, 'hd', f'fl_st_{n}.png'), optimize=True); prev.append((n, im.convert('RGB')))
    if sheet:
        n = 13; sh = Image.new('RGB', (n * 134, (len(prev) + n - 1) // n * 148), (30, 30, 30)); d = ImageDraw.Draw(sh)
        for i, (nm, im) in enumerate(prev): sh.paste(im.resize((130, 130), Image.NEAREST if im.width < 100 else Image.LANCZOS), (i % n * 134, i // n * 148)); d.text((i % n * 134, i // n * 148 + 132), nm, fill=(255, 255, 0))
        sh.save(sheet)
    print('TEXTURE STRADA OK')


if __name__ == '__main__':
    save_all(sys.argv[sys.argv.index('--sheet') + 1] if '--sheet' in sys.argv else None)
