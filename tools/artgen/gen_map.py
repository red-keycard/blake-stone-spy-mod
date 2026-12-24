"""Piano 0 - Esterno dello STAR Institute.

Genera bstone_mod/maps/map_11.flr (slot libero della Missione 1) e un'anteprima.
Coordinate: x 0..63 (ovest -> est), y 0..63 (nord -> sud).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patrols  # noqa: E402
from PIL import Image, ImageDraw

OUT = sys.argv[1]
LV1 = sys.argv[2]          # level_1.flr estratto (per copiare l'ascensore identico)

AREA = 108                 # primo codice di area
AMBUSH = 106
PUSHWALL = 98              # codice oggetto: muro spingibile

# muri
BRICK, BRICK2, STONE, STONE2 = 3, 4, 7, 8
STAR_FACADE = 27           # facciata a vetri (texture del mod)
SHOP = 47                  # pianterreno con vetrina (texture del mod)
METAL = 22
DARKWALL = 59

# porte (pari = in un muro verticale, si attraversa est-ovest)
DOOR_V, DOOR_H = 90, 91
OFFICE_V, OFFICE_H = 102, 103
SECURE_V, SECURE_H = 96, 97
LOCK_RED, LOCK_YELLOW = 55, 56

# nemici: in piedi (direzione 0=N 1=E 2=S 3=O)
RENTACOP, PROGUARD, SWAT = 108, 126, 216
MEDIUM = {RENTACOP: 36, PROGUARD: 36, SWAT: 18}   # solo da difficolta' media
HARD = {RENTACOP: 72, PROGUARD: 72, SWAT: 36}     # solo da difficile
N, E, S, W = 0, 1, 2, 3

# oggetti
CLIP, BIG_CLIP, FIRST_AID, RED_KEY, YELLOW_KEY = 49, 54, 52, 55, 56
CHICKEN, HAM, WATER = 65, 67, 63
MONEY, LOOT, GOLD = 85, 86, 87
BURST_RIFLE = 50
SECURITY_DESK, OFFICE_CHAIR, CRATE1, CRATE2, CRATE3 = 62, 61, 392, 393, 394
CAR_RED, CAR_BLUE, CAR_POLICE, VAN, LAMP, BARRIER, BENCH, BIN, TREE, HYDRANT, CONE, DUMPSTER, CAR_GRAY, \
    MANHOLE, TRAFFIC_LIGHT, BOOTH = range(600, 616)
DOORMAN, STANCHION = 653, 654

w = np.full((64, 64), BRICK, dtype=np.uint16)   # piano 0: muri/aree/porte [y][x]
o = np.zeros((64, 64), dtype=np.uint16)          # piano 1: oggetti


def area(x0, y0, x1, y1, a):
    w[y0:y1 + 1, x0:x1 + 1] = AREA + a


def wall(x0, y0, x1, y1, t):
    w[y0:y1 + 1, x0:x1 + 1] = t


def put(x, y, code):
    assert w[y, x] >= AREA or w[y, x] == AMBUSH, f"oggetto su un muro a {x},{y}"
    assert o[y, x] == 0, f"doppio oggetto a {x},{y}"
    o[y, x] = code


def enemy(x, y, kind, d, level="base", ambush=False):
    if kind in patrols.KIND_BY_CODE:
        code = patrols.stand_code(kind, d, level)
    else:
        code = kind + patrols.ENEMY_DIR[d]      # scienziati: solo direzione
    put(x, y, code)
    if ambush:
        w[y, x] = AMBUSH


def door(x, y, code, lock=0):
    w[y, x] = code
    if lock:
        o[y, x] = lock


# -----------------------------------------------------------------------------
# Edifici di contorno (tutto e' muro di mattoni finche' non scaviamo)
# -----------------------------------------------------------------------------

# Viale principale e piazza
area(1, 54, 62, 59, 2)                 # viale
area(24, 49, 46, 53, 2)                # piazza davanti allo STAR
# facciate a sud del viale: alternanza vetrine/mattoni
for x in range(0, 64):
    w[60, x] = SHOP if (x // 3) % 3 != 2 else BRICK2
# facciate a nord del viale (isolati ovest), vetrine sul viale
for x in range(7, 24):
    w[53, x] = SHOP if x % 4 else BRICK
for x in range(47, 63):
    pass

# Strada del posto di blocco (est), parte sud collegata al viale
area(47, 47, 62, 53, 2)
area(47, 20, 62, 45, 3)                # parte nord, oltre il cancello
wall(47, 46, 62, 46, STONE)            # barriera di cemento
door(54, 46, SECURE_H)                 # varco del posto di blocco

# Garitta del posto di blocco (chiusa con la Yellow card), Red card dentro
area(57, 24, 61, 30, 4)
wall(56, 23, 62, 23, STONE2)
wall(56, 23, 56, 31, STONE2)
wall(56, 31, 62, 31, STONE2)
door(56, 27, DOOR_V, LOCK_YELLOW)

# Vicolo ovest e parcheggio
area(2, 23, 6, 52, 5)                  # vicolo
door(4, 53, DOOR_H)                    # cancello sul viale
area(2, 2, 18, 21, 6)                  # parcheggio
wall(2, 22, 6, 22, BRICK)              # chiude il fondo del parcheggio...
w[22, 4] = DOOR_H                      # ...con un cancello verso il vicolo
for x in range(7, 19):
    w[22, x] = BRICK
# cabina di controllo del parcheggio (Yellow card)
wall(13, 14, 17, 19, STONE)
area(14, 15, 16, 18, 7)
door(13, 17, OFFICE_V)

# Cortile di servizio dietro lo STAR
area(22, 21, 44, 32, 8)
area(19, 21, 19, 21, 6)                # passaggio dal parcheggio
door(20, 21, DOOR_V)
area(21, 21, 21, 21, 8)

# Cantiere a nord-est (grande)
area(22, 2, 62, 17, 9)
door(33, 19, DOOR_H)                   # cancello cortile -> cantiere
area(33, 18, 33, 18, 9)
area(33, 20, 33, 20, 8)
door(54, 19, DOOR_H)                   # cancello posto di blocco -> cantiere
area(54, 18, 54, 18, 9)
# recinzioni interne del cantiere (muri bassi di cemento come divisori)
wall(30, 6, 30, 13, STONE)
wall(40, 2, 40, 9, STONE)
wall(48, 10, 56, 10, STONE2)
# stanza segreta dietro un muro spingibile
area(58, 12, 61, 16, 10)
wall(57, 11, 62, 11, STONE)
wall(57, 11, 57, 17, STONE)
o[14, 57] = PUSHWALL

# -----------------------------------------------------------------------------
# STAR Institute: atrio con l'ascensore (copiato identico dal Piano 1)
# -----------------------------------------------------------------------------
wall(26, 33, 46, 48, STAR_FACADE)      # blocco dell'edificio
area(36, 36, 45, 47, 1)                # atrio
wall(36, 36, 45, 36, DARKWALL)         # parete nord interna
area(37, 37, 44, 47, 1)
door(40, 48, SECURE_H, LOCK_RED)       # ingresso principale: serve la Red card

# ingresso di gala: insegna STAR | porta | INSTITUTE, tra due colonne con lanterne
SIGN_ST, SIGN_AR, SIGN_INST, SIGN_ITUTE, COLUMN, VENT = 33, 34, 35, 36, 37, 38
for x, t in ((37, COLUMN), (38, SIGN_ST), (39, SIGN_AR), (41, SIGN_INST), (42, SIGN_ITUTE), (43, COLUMN)):
    w[48, x] = t

# seconda via: ingresso di servizio dal cortile (Yellow card)
door(40, 33, DOOR_H, LOCK_YELLOW)
area(40, 34, 40, 35, 1)
w[36, 40] = AREA + 1

# terza via: grata di servizio nella facciata (muro spingibile) e cunicolo fino all'atrio
w[48, 30] = VENT
o[48, 30] = PUSHWALL

lv1 = np.fromfile(LV1, np.uint16).reshape(2, 64, 64)
w1, o1 = lv1[0].T, lv1[1].T
for y in range(39, 46):
    for x in range(29, 36):
        v = int(w1[y, x])
        w[y, x] = AREA + 0 if v == 108 else v
w[42, 35] = AREA + 1                   # soglia verso l'atrio
# pareti interne dell'atrio attorno al blocco ascensore
for y in range(37, 48):
    for x in range(29, 36):
        if not (39 <= y <= 45):
            w[y, x] = DARKWALL
w[37:48, 35] = np.where(np.arange(37, 48) == 42, AREA + 1, w[37:48, 35])
area(36, 37, 36, 47, 1)
# cunicolo dietro la grata: la grata scorre fino a (30,46), si passa a est lungo la riga 47
area(30, 46, 30, 47, 1)
area(31, 47, 35, 47, 1)

# -----------------------------------------------------------------------------
# Arredo urbano
# -----------------------------------------------------------------------------
# lampioni lungo il viale e nella piazza
for x in (3, 9, 15, 21, 27, 33, 39, 45, 51, 57):
    put(x, 54, LAMP) if w[54, x] >= AREA else None
for x in (26, 44):
    put(x, 50, LAMP)
# auto parcheggiate sul lato sud del viale
for x, car in ((6, CAR_RED), (12, CAR_GRAY), (18, CAR_BLUE), (30, VAN), (36, CAR_RED), (48, CAR_GRAY), (60, CAR_BLUE)):
    put(x, 59, car)
put(24, 59, HYDRANT)
put(42, 59, BIN)
put(54, 59, HYDRANT)
# piazza: alberi, panchine, cestini
for x in (28, 33, 47 - 4):
    put(x, 52, TREE)
put(31, 50, BENCH)
put(37, 50, BENCH)
put(35, 52, BIN)
put(29, 50, MANHOLE)
put(46, 53, TRAFFIC_LIGHT)
put(23, 54, TRAFFIC_LIGHT)
# ingresso di gala: portiere, paletti col cordone ai lati del tappeto rosso
put(41, 49, DOORMAN)
for y in (50, 52):
    put(39, y, STANCHION)
    put(41, y, STANCHION)
# posto di blocco: auto della polizia, transenne, coni
put(49, 47, CAR_POLICE)
put(60, 48, CAR_POLICE)
for x in (48, 50, 52, 57, 59, 61):
    put(x, 45, BARRIER)
for x in (51, 58):
    put(x, 48, CONE)
put(53, 44, BOOTH)
# vicolo: cassonetti e spazzatura
put(2, 30, DUMPSTER)
put(6, 38, DUMPSTER)
put(2, 47, BIN)
put(5, 26, CONE)
# parcheggio: file di auto
for y in (4, 8):
    for x in (3, 6, 9, 12, 15):
        put(x, y, (CAR_RED, CAR_BLUE, CAR_GRAY, VAN)[(x + y) % 4])
for x in (3, 6, 9):
    put(x, 12, (CAR_GRAY, CAR_BLUE, VAN)[x % 3])
put(10, 20, LAMP)
put(4, 16, LAMP)
put(16, 2, BARRIER)
# cabina del parcheggio: scrivania e sedia
put(16, 16, SECURITY_DESK)
put(15, 16, OFFICE_CHAIR)
# cortile di servizio
for x, y in ((23, 22), (27, 22), (43, 22), (44, 31)):
    put(x, y, DUMPSTER)
put(30, 31, BIN)
put(38, 25, CRATE1)
put(39, 25, CRATE2)
put(24, 30, LAMP)
put(42, 26, LAMP)
# cantiere: casse, coni, transenne
for x, y, c in ((24, 4, CRATE1), (25, 4, CRATE2), (24, 5, CRATE3), (34, 4, CRATE1), (35, 4, CRATE1),
                (44, 13, CRATE2), (45, 13, CRATE3), (50, 4, CRATE1), (51, 4, CRATE2), (51, 5, CRATE3),
                (60, 4, CRATE1), (27, 15, CRATE3), (37, 15, CRATE2)):
    put(x, y, c)
for x, y in ((32, 12), (32, 8), (46, 7), (55, 14), (42, 16)):
    put(x, y, CONE)
for x in (25, 36, 47, 59):
    put(x, 9, LAMP)
put(28, 12, VAN)

# -----------------------------------------------------------------------------
# Obiettivi e oggetti
# -----------------------------------------------------------------------------
put(16, 17, YELLOW_KEY)        # nella cabina del parcheggio
put(60, 27, RED_KEY)           # nella garitta del posto di blocco
# munizioni e cure
for x, y, c in ((9, 57, CLIP), (20, 55, CHICKEN), (40, 57, CLIP), (61, 55, FIRST_AID), (3, 40, CLIP),
                (4, 24, WATER), (11, 18, CLIP), (2, 2, FIRST_AID), (17, 3, BIG_CLIP), (11, 19, HAM),
                (25, 27, CLIP), (36, 23, FIRST_AID), (23, 2, CLIP), (38, 3, BIG_CLIP), (55, 2, FIRST_AID),
                (61, 3, CLIP), (60, 21, CLIP), (48, 30, CHICKEN), (61, 38, FIRST_AID), (58, 29, BIG_CLIP),
                (44, 38, FIRST_AID), (37, 46, CLIP), (45, 50, MONEY), (13, 13, GOLD), (2, 52, LOOT)):
    put(x, y, c)
# stanza segreta del cantiere: fucile a raffica e tesoro
put(60, 14, BURST_RIFLE)
put(59, 13, GOLD)
put(61, 16, BIG_CLIP)
put(59, 16, FIRST_AID)
put(61, 13, 816)                # pezzo del dossier della Missione 1

# -----------------------------------------------------------------------------
# Nemici (solo umani)
# -----------------------------------------------------------------------------
# viale
enemy(14, 57, RENTACOP, E)
enemy(20, 57, RENTACOP, N, "medium")
enemy(52, 57, RENTACOP, W, "medium")
enemy(34, 58, PROGUARD, W, "hard")
# piazza davanti all'ingresso
enemy(38, 51, PROGUARD, S)
enemy(42, 51, PROGUARD, S)
enemy(40, 53, SWAT, S, "hard")
# vicolo
enemy(3, 44, RENTACOP, S, "medium", ambush=True)
# parcheggio
enemy(8, 16, RENTACOP, S)
enemy(5, 20, RENTACOP, N, "medium")
enemy(15, 18, RENTACOP, W, ambush=True)                 # dentro la cabina
# cortile di servizio
enemy(30, 26, PROGUARD, W)
enemy(40, 29, PROGUARD, W)
enemy(34, 23, RENTACOP, S, "medium")
# cantiere
enemy(27, 9, RENTACOP, E)
enemy(36, 12, RENTACOP, W)
enemy(45, 5, PROGUARD, S)
enemy(52, 13, PROGUARD, W)
enemy(58, 6, RENTACOP, W)
enemy(43, 9, RENTACOP, N, "medium")
enemy(26, 14, PROGUARD, E, "medium")
enemy(56, 3, SWAT, W, "hard")
# posto di blocco (nord)
enemy(51, 40, SWAT, S)
enemy(58, 40, SWAT, S)
enemy(54, 30, SWAT, S, "medium")
enemy(50, 24, PROGUARD, S, "hard")
enemy(59, 25, SWAT, W, ambush=True)                     # nella garitta
# atrio dello STAR
enemy(39, 39, PROGUARD, S)
enemy(43, 42, PROGUARD, W)
enemy(38, 44, SWAT, E, "hard")

# scienziati (civili: la meta' sono informatori) e i loro messaggi
SCIENTIST = 116
enemy(3, 28, SCIENTIST, S)            # nascosto nel vicolo
enemy(41, 40, SCIENTIST, W)           # nell'atrio
enemy(10, 14, SCIENTIST, E)           # nel parcheggio
for (x, y), m in (((5, 46), 4), ((5, 48), 7), ((44, 46), 8), ((17, 12), 14), ((2, 10), 5)):
    o[y, x] = 0xF100 | m              # suggerimenti degli informatori, per zona
for x, m in zip((10, 11, 13, 14, 15), (1, 3, 5, 7, 9)):
    o[58, x] = 0xF200 | m             # scienziati "gentili"
for x, m in zip((11, 12, 13, 15, 16), (1, 3, 5, 6, 11)):
    o[57, x] = 0xF300 | m             # scienziati "cattivi"

# ronde (dopo tutti gli oggetti, cosi' i percorsi vengono controllati)
lanes = set()                         # caselle delle ronde: niente arredi nuovi qui


def patrol(kind, route, level="base"):
    for (ax, ay), (bx, by) in zip(route, route[1:] + route[:1]):
        lanes.update((x, y) for x in range(min(ax, bx), max(ax, bx) + 1) for y in range(min(ay, by), max(ay, by) + 1))
    patrols.add_patrol(w, o, kind, route, level)


patrol(RENTACOP, [(12, 55), (32, 55), (32, 58), (12, 58)])            # viale ovest
patrol(RENTACOP, [(60, 58), (40, 58), (40, 55), (60, 55)])          # viale est
patrol(PROGUARD, [(25, 49), (35, 49), (35, 51), (25, 51)], "medium")  # piazza, passa davanti alla grata
patrol(RENTACOP, [(4, 5), (17, 5), (17, 7), (4, 7)])                # parcheggio nord
patrol(PROGUARD, [(18, 11), (3, 11), (3, 9), (18, 9)])              # parcheggio centrale
patrol(RENTACOP, [(4, 25), (4, 51)])                                # vicolo, avanti e indietro

# giocatore: estremita' ovest del viale, guarda a est
start = os.environ.get("TEST_START")
if start:
    sx, sy, sd = (int(v) for v in start.split(","))
    o[sy, sx] = 19 + sd
else:
    o[56, 2] = 20

# -----------------------------------------------------------------------------
# Restyle del 23/12/2026: facciate, pavimenti per zona e arredi nuovi. Pianta, porte, nemici e chiavi non cambiano.
# Texture: gen_street_textures.py. Arredi: tools/blender/props.py (codici 830+ = sprite 1040+).
# -----------------------------------------------------------------------------
from gen_street_textures_codes import CODES as T  # noqa: E402
EXCAVATOR, SCAFFOLD, MIXER, BRICKS, PHONE, NEWS, PLANTER, MOTO, TOILET, WORKLIGHT, FLAG, BOLLARDS, REEL, PIPESTACK, PLANT, BAGS, PAPERS, STEAM = range(830, 848)
FREE = {PAPERS, STEAM, MANHOLE, DOORMAN}


def floor_of(x, y):
    if w[y, x] >= AREA:
        return int(w[y, x]) - AREA
    if w[y, x] == AMBUSH:                  # casella d'agguato: vale la zona accanto
        near = [int(w[y + dy, x + dx]) - AREA for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if w[y + dy, x + dx] >= AREA]
        return near[0] if near else -1
    return -1


def solid_statics(x, y):
    c = int(o[y, x])
    return c in (392, 393, 394, SECURITY_DESK) or (600 <= c < 700 or 830 <= c < 850) and c not in FREE


def reachable():
    # caselle raggiungibili con tutte le chiavi e le due pareti segrete aperte
    ys, xs = np.where((o >= 19) & (o <= 22)); todo = [(int(xs[0]), int(ys[0]))]; seen = set(todo)
    while todo:
        x, y = todo.pop()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in seen and 0 <= nx < 64 and 0 <= ny < 64 and (w[ny, nx] >= 88 or o[ny, nx] == PUSHWALL) and not solid_statics(nx, ny):
                seen.add((nx, ny)); todo.append((nx, ny))
    return seen


# --- facciate: si rivestono solo i muri generici che guardano una zona
def skin(a, base, every=None, only=(BRICK, BRICK2, STONE, STONE2, STAR_FACADE, SHOP, DARKWALL)):
    n = 0
    for y in range(64):
        for x in range(64):
            if w[y, x] in only and (x, y) not in done and any(0 <= x + dx < 64 and 0 <= y + dy < 64 and floor_of(x + dx, y + dy) == a for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                n += 1; code = base
                for step, alt in (every or {}).items():
                    if n % step == step // 2 and o[y, x] != PUSHWALL:
                        code = alt
                w[y, x] = code; done.add((x, y))


done = set()
row = ['BRICK_WIN', 'SHOP_BAR', 'FIRE_ESC', 'BRICK_WIN', 'SHOP_CAFE', 'SHUTTER', 'BRICK_WIN', 'SHOP_BOOKS', 'FIRE_ESC', 'SHOP_HOTEL', 'BRICK_WIN', 'SHOP_PHARM', 'BRICK_DARK', 'SHUTTER']
for x in range(1, 63):
    w[60, x] = T[row[x % len(row)]]; done.add((x, 60))
for x in range(7, 24):
    if w[53, x] < 88:
        w[53, x] = T[row[(x + 4) % len(row)]]; done.add((x, 53))
skin(2, T['BRICK'], {3: T['BRICK_WIN'], 7: T['FIRE_ESC']}, only=(BRICK, BRICK2, SHOP))
skin(2, T['GLASS'], {3: T['GLASS_LIT']}, only=(STAR_FACADE,))
skin(2, T['STONE'], {3: T['STONE2']}, only=(STONE, STONE2))
skin(5, T['BRICK'], {3: T['ALLEY_PIPE'], 5: T['BRICK_DARK'], 7: T['ALLEY_POSTER'], 11: T['GRAFFITI'], 13: T['FIRE_ESC']})
skin(6, T['GARAGE'], {4: T['STONE'], 9: T['GRAFFITI']})
skin(3, T['GLASS'], {3: T['GLASS_LIT']}, only=(STAR_FACADE,))
skin(7, T['CONC']); skin(4, T['CONC'])
skin(3, T['STONE2'], {3: T['STONE'], 5: T['CONC']})
skin(8, T['BRICK_DARK'], {2: T['BRICK'], 5: T['ALLEY_PIPE']}, only=(BRICK, BRICK2, STONE, STONE2))
skin(8, T['GLASS_LIT'], {3: T['GLASS']}, only=(STAR_FACADE,))
skin(9, T['HOARD'], {7: T['HOARD_SIGN'], 4: T['CORR']})
skin(10, T['CORR'])
skin(1, T['LOBBY'], {4: T['LOBBY_GLASS'], 9: T['LOBBY_PLAQUE']}, only=(DARKWALL, STAR_FACADE, BRICK))
w[36, 41] = w[36, 41] if w[36, 41] >= 88 else T['LOBBY_STAR']; w[36, 39] = w[36, 39] if w[36, 39] >= 88 else T['LOBBY_STAR']

# --- arredi nuovi: solo su caselle libere, mai sulle ronde, davanti a porte o passaggi stretti
before = reachable()
added = 0
placed = set()
def dress(items):
    global added
    for x, y, c in items:
        near_door = any(88 <= w[y + dy, x + dx] <= 105 for dx in (-1, 0, 1) for dy in (-1, 0, 1) if 0 <= x + dx < 64 and 0 <= y + dy < 64)
        if o[y, x] or w[y, x] < AREA or ((x, y) in lanes or near_door) and c not in FREE:
            continue
        o[y, x] = c
        if c not in FREE:
            if before - reachable() - placed - {(x, y)}:      # chiuderebbe un passaggio
                o[y, x] = 0
                continue
            placed.add((x, y))
        added += 1


dress([
    # viale e piazza
    (1, 54, PHONE), (13, 54, NEWS), (18, 54, PLANTER), (47, 54, PHONE), (53, 54, PLANTER), (59, 54, NEWS), (24, 54, BAGS), (61, 59, BAGS), (15, 59, MOTO), (16, 59, MOTO), (33, 59, MOTO), (45, 59, MOTO), (51, 59, BAGS), (7, 57, PAPERS), (26, 57, PAPERS), (47, 56, PAPERS), (56, 56, PAPERS), (21, 56, MANHOLE), (43, 57, MANHOLE), (55, 58, MANHOLE),
    (25, 52, FLAG), (45, 52, FLAG), (36, 49, FLAG), (44, 49, FLAG), (34, 53, PLANTER), (31, 53, PLANTER), (38, 53, BOLLARDS), (42, 53, BOLLARDS), (45, 53, BOLLARDS), (25, 53, BOLLARDS), (28, 49, PLANTER), (33, 49, PLANTER),
    # strada del posto di blocco
    (62, 52, CAR_POLICE), (47, 51, WORKLIGHT), (62, 44, WORKLIGHT), (47, 44, WORKLIGHT), (47, 34, TOILET), (62, 36, VAN), (47, 24, BOOTH), (49, 20, BARRIER), (62, 33, BARRIER), (56, 36, PAPERS), (52, 28, PAPERS), (48, 38, CONE), (61, 42, BOLLARDS), (50, 45, BARRIER), (62, 40, CAR_GRAY),
    # vicolo
    (2, 24, BAGS), (6, 29, BAGS), (2, 36, BAGS), (6, 43, BIN), (2, 42, MOTO), (6, 50, BAGS), (3, 33, PAPERS), (5, 41, PAPERS), (3, 49, PAPERS), (5, 35, MANHOLE), (2, 51, DUMPSTER),
    # parcheggio
    (18, 14, MOTO), (18, 20, BIN), (2, 15, WORKLIGHT), (2, 19, CAR_RED), (12, 12, CAR_RED), (2, 21, BAGS), (12, 21, TOILET), (7, 14, PAPERS), (18, 2, WORKLIGHT), (8, 21, CONE), (15, 21, BIN),
    # cortile di servizio
    (22, 32, BAGS), (33, 32, REEL), (28, 32, CAR_GRAY), (44, 23, BAGS), (36, 32, CRATE1), (22, 27, MOTO), (31, 21, BAGS), (26, 25, PAPERS), (37, 28, MANHOLE), (43, 32, PLANTER), (38, 32, PLANTER), (29, 21, REEL),
    # cantiere
    (25, 12, EXCAVATOR), (52, 7, EXCAVATOR), (22, 7, SCAFFOLD), (22, 9, SCAFFOLD), (22, 13, SCAFFOLD), (62, 5, SCAFFOLD), (62, 8, SCAFFOLD), (44, 2, SCAFFOLD), (46, 2, SCAFFOLD), (29, 3, PIPESTACK), (33, 14, PIPESTACK), (47, 16, PIPESTACK), (31, 3, BRICKS), (39, 5, BRICKS), (41, 4, BRICKS), (43, 17, BRICKS), (28, 17, BRICKS), (39, 14, MIXER), (57, 3, MIXER), (29, 7, REEL), (49, 8, REEL), (38, 10, WORKLIGHT), (24, 17, WORKLIGHT), (53, 16, WORKLIGHT), (49, 2, TOILET), (36, 17, TOILET), (55, 7, WORKLIGHT), (46, 10, CRATE3),
    # atrio
    (37, 37, PLANT), (44, 37, PLANT), (37, 47, PLANT), (44, 47, PLANT), (42, 38, SECURITY_DESK), (38, 41, 60 + 600 if False else PLANTER), (44, 44, PLANTER),
])
lost = before - reachable()
assert lost <= placed, lost - placed
print('arredi nuovi:', added, '- caselle raggiungibili:', len(before), '->', len(before) - len(lost))
for name, (x, y) in {'gialla': (16, 17), 'rossa': (60, 27), 'atrio': (40, 46), 'ascensore': (35, 42), 'cantiere': (33, 16), 'grata': (31, 47)}.items():
    assert (x, y) in reachable(), f'non si raggiunge piu\': {name}'

# --- pavimenti: una texture per casella
floors = {}
for y in range(64):
    for x in range(64):
        a = floor_of(x, y)
        if a < 0 and not 88 <= w[y, x] <= 106 and o[y, x] != PUSHWALL:
            continue
        f = {0: 'lobby', 1: 'lobby', 2: 'asphalt', 3: 'asphalt', 4: 'roomfloor', 5: 'cobble', 6: 'asphalt', 7: 'roomfloor', 8: 'concrete', 9: 'mud', 10: 'planks'}.get(a, 'concrete')
        if a == 2 and 1 <= x <= 62:
            if y == 54: f = 'curb_s'
            if y == 59: f = 'curb_n'
            if y == 56: f = 'line_ew'
            if 24 <= x <= 46 and y <= 53: f = 'granite'
            if x in (22, 23) and 55 <= y <= 58: f = 'zebra'
            if x in (46, 47) and 55 <= y <= 58: f = 'zebra'
            if y < 54 and x >= 47: f = 'line_ns' if x == 54 else 'sidewalk' if x in (47, 62) else 'asphalt'
        if a == 3: f = 'line_ns' if x == 54 else 'sidewalk' if x in (47, 62) else 'asphalt'
        if a == 6 and y in (3, 4, 7, 8, 11, 12) and x % 3 == 2: f = 'bay'
        if a == 9:
            if y in (15, 16) and 23 <= x <= 56: f = 'tracks_ew'
            if x in (33, 54) and y >= 17: f = 'planks'
            if x == 26 and 5 <= y <= 14: f = 'tracks_ns'
        floors[(x, y)] = 'fl_st_' + f
for j in range(2):
    for i in range(2):
        floors[(27 + i, 51 + j)] = f'fl_st_emblem{j}{i}'     # stemma dello STAR sulla piazza
ceilings = [(x, y) for (x, y) in floors if floor_of(x, y) in (0, 1, 4, 7) or (x, y) in ((40, 33), (13, 17), (56, 27), (40, 48))]

# -----------------------------------------------------------------------------
# Codici speciali: colori e texture di cielo/asfalto (sui muri del bordo)
# -----------------------------------------------------------------------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = [sys.argv[0], "/tmp/unused", paths.VGAPAL]
import gen_weapons as gw  # noqa: E402

sky = gw.nearest((18, 22, 48))
ground = gw.nearest((56, 56, 60))
o[0, 0] = 0xFE00
o[0, 1] = (sky << 8) | ground
o[0, 3] = 0xFB00
o[0, 4] = (19 << 8) | 20       # soffitto = cielo (texture 19), pavimento = asfalto (texture 20)

# bordo esterno sempre muro
w[0, :] = w[63, :] = BRICK
w[:, 0] = w[:, 63] = BRICK
for x in range(0, 64, 2):
    w[0, x] = BRICK2

# -----------------------------------------------------------------------------
# Controlli e salvataggio
# -----------------------------------------------------------------------------
for y in range(64):
    for x in range(64):
        if o[y, x] and (o[y, x] >> 8) == 0 and w[y, x] < 88 and o[y, x] not in (PUSHWALL,):
            raise SystemExit(f"oggetto {o[y, x]} dentro un muro a {x},{y}")

os.makedirs(os.path.join(OUT, "maps"), exist_ok=True)
data = np.stack([w.T, o.T]).astype(np.uint16)       # formato .flr (x esterno)
data.tofile(os.path.join(OUT, "maps", "map_11.flr"))

# suggerimenti contestuali
with open(os.path.join(OUT, "maps", "map_11_prompts.txt"), "w") as f:
    f.write("30 48 [SPACE] PRY OFF THE LOOSE GRILLE\n")

# decal del pavimento: tappeto rosso dalla porta fino al viale
with open(os.path.join(OUT, "maps", "map_11_decals.txt"), "w") as f:
    for (x, y), n in sorted(floors.items()):
        f.write(f"{x} {y} {n}\n")
    for x, y in ceilings:
        f.write(f"{x} {y} ceil:fl_st_lobbyceil\n")
    for y in range(49, 55):
        f.write(f"40 {y} decal_carpet\n")
    for x, y, n in ((9, 56, 'puddle2'), (29, 57, 'metro_water'), (37, 56, 'puddle3'), (52, 58, 'puddle2'), (4, 32, 'puddle3'), (3, 44, 'metro_water'), (9, 15, 'puddle2'), (31, 27, 'metro_water'), (41, 24, 'puddle3'), (28, 14, 'metro_water'), (45, 12, 'puddle2'), (35, 7, 'puddle3'), (51, 34, 'puddle2'), (57, 41, 'metro_water')):
        f.write(f"{x} {y} {n}\n")

# anteprima
img = Image.new("RGB", (64 * 8, 64 * 8))
d = ImageDraw.Draw(img)
for y in range(64):
    for x in range(64):
        v = int(w[y, x])
        if v >= AREA or v == AMBUSH:
            a = v - AREA if v >= AREA else 2
            c = [(40, 40, 120), (60, 90, 140), (70, 70, 74), (90, 70, 60), (120, 100, 40), (60, 60, 60), (80, 80, 88),
                 (120, 110, 60), (70, 60, 80), (110, 90, 70), (160, 60, 160)][a % 11]
        elif 88 <= v <= 105:
            c = (230, 200, 40)
        elif v == STAR_FACADE:
            c = (60, 200, 240)
        elif v == SHOP:
            c = (220, 160, 90)
        else:
            c = (25, 20, 18)
        d.rectangle([x * 8, y * 8, x * 8 + 7, y * 8 + 7], fill=c)
        ov = int(o[y, x])
        if ov and (ov >> 8) == 0:
            col = (255, 60, 60) if 108 <= ov <= 260 else (60, 255, 60) if ov in (RED_KEY, YELLOW_KEY) else \
                (255, 255, 255) if ov >= 600 else (200, 200, 0)
            d.ellipse([x * 8 + 2, y * 8 + 2, x * 8 + 5, y * 8 + 5], fill=col)
img.save(os.path.join(OUT, "preview", "map_11.png"))
print("ok", int((o > 0).sum()), "oggetti")
