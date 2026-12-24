"""Missione 6, piano 0: passeggiata sullo scafo di Satellite Defense (indice 86).

Blake esce da una camera stagna sul lato ovest. Fuori: ossigeno che cala, scarpe magnetiche, silenzio, piogge di
micrometeoriti (ci si ripara nelle aree al chiuso, elencate in map_86_shelter.txt), droni armati.
Obiettivo: spegnere i 3 ripetitori. Il terzo sblocca la tessera ROSSA del portello principale, a est.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from levelkit import *  # noqa: F401,F403,E402

init(sys.argv[1], sys.argv[2])
INDEX = 86
rng = random.Random(INDEX)
HULL, HULL2, WIN, SPACE, PLANET, LOCKW = 1, 2, 10, 9, 16, 33

lv = Level(SPACE)
lv.area(3, 3, 60, 60, 1)                       # l'esterno dello scafo
# --- moduli abitati: volumi pieni che spezzano la visuale e creano corridoi
MOD = [(9, 6, 14, 9), (19, 3, 21, 12), (27, 8, 33, 12), (40, 3, 42, 11), (48, 6, 54, 8), (8, 14, 12, 20), (17, 17, 24, 20), (30, 17, 32, 26), (38, 16, 45, 19), (50, 13, 53, 21),
       (13, 25, 16, 27), (21, 25, 25, 30), (37, 25, 41, 31), (46, 25, 49, 27), (13, 35, 16, 38), (21, 35, 26, 37), (31, 32, 33, 40), (38, 36, 44, 38), (48, 36, 51, 44), (7, 42, 11, 47), (16, 43, 22, 46),
       (27, 45, 30, 52), (36, 44, 42, 47), (54, 48, 57, 53), (12, 52, 20, 55), (36, 53, 45, 55), (24, 57, 25, 60), (49, 57, 50, 60), (57, 14, 58, 20), (3, 23, 6, 24), (55, 40, 58, 42)]
for x0, y0, x1, y1 in MOD:
    lv.wall(x0, y0, x1, y1, HULL)


def module(x0, y0, x1, y1, area, doors, lock=0):
    """volume con una stanza dentro (aria e riparo) e le sue porte"""
    lv.wall(x0, y0, x1, y1, HULL)
    lv.area(x0 + 1, y0 + 1, x1 - 1, y1 - 1, area)
    for x, y, code in doors:
        lv.door(x, y, code, lock)


module(2, 28, 9, 35, 2, [(9, 32, SECURE_V)])                       # camera stagna di partenza
module(54, 27, 62, 35, 3, [(54, 31, SECURE_V)], LOCK_RED)          # portello principale (uscita)
module(22, 12, 29, 16, 4, [(25, 16, SPACE_H), (22, 14, SPACE_V)])  # officina
module(43, 10, 48, 15, 5, [(43, 13, SPACE_V)])                     # deposito bombole
module(17, 38, 24, 43, 6, [(20, 38, SPACE_H), (24, 41, SPACE_V)])  # sala antenne
module(44, 46, 50, 52, 7, [(44, 49, SPACE_V), (47, 46, SPACE_H)])  # rifugio sud-est
module(33, 56, 39, 61, 8, [(33, 58, SPACE_V)])                     # rifugio sud
lv.wall(26, 41, 28, 43, HULL)
# --- rivestimenti
for a in (2, 3, 4, 5, 6, 7, 8):
    lv.skin(a, HULL2, {3: HULL})
for y in range(64):
    for x in range(64):
        if lv.w[y, x] == HULL and (x * 7 + y * 5) % 9 == 0:
            lv.w[y, x] = HULL2
        if lv.w[y, x] == HULL and (x * 3 + y * 11) % 13 == 0:
            lv.w[y, x] = WIN
        if lv.w[y, x] == SPACE and y == 61 and 1 <= x <= 62:
            lv.w[y, x] = PLANET                     # a sud si vede il pianeta
for y in (30, 32):
    lv.wall(54, y, 54, y, LOCKW)
for y in (31, 33):
    lv.wall(9, y, 9, y, LOCKW)

# --- ripetitori: tre angoli lontani, ognuno con la sua guardia di droni
lv.put(5, 5, REPEATER)
lv.put(58, 5, REPEATER)
lv.put(30, 58, REPEATER)
lv.soft([
    # bombole di ossigeno
    (4, 33, O2), (16, 5, O2), (24, 14, O2), (28, 13, O2), (36, 14, O2), (45, 12, O2), (47, 14, O2), (47, 12, O2), (59, 11, O2), (19, 41, O2), (22, 42, O2), (34, 28, O2), (46, 49, O2), (49, 50, O2), (6, 50, O2), (35, 58, O2), (38, 60, O2), (55, 45, O2), (12, 30, O2), (45, 33, O2),
    # antenne, pannelli solari, ugelli
    (3, 9, SOLAR), (7, 3, DISH), (16, 11, SOLAR), (24, 5, DISH), (26, 4, SOLAR), (28, 4, SOLAR), (30, 4, SOLAR), (36, 6, DISH), (45, 4, SOLAR), (47, 4, SOLAR), (49, 4, SOLAR), (55, 3, DISH), (60, 9, SOLAR), (15, 15, THRUSTER), (14, 22, DISH), (27, 22, SOLAR), (27, 24, SOLAR), (35, 21, DISH), (47, 21, SOLAR), (47, 23, SOLAR),
    (56, 23, THRUSTER), (60, 23, DISH), (11, 24, SOLAR), (19, 32, DISH), (28, 33, SOLAR), (29, 29, THRUSTER), (35, 34, DISH), (43, 28, SOLAR), (44, 34, THRUSTER), (12, 40, DISH), (5, 38, SOLAR), (5, 40, SOLAR), (14, 48, SOLAR), (14, 50, SOLAR), (24, 48, DISH), (33, 43, SOLAR), (33, 49, THRUSTER), (34, 52, DISH), (52, 55, SOLAR), (54, 57, SOLAR), (56, 59, DISH),
    (58, 45, THRUSTER), (4, 56, DISH), (8, 57, SOLAR), (10, 59, SOLAR), (43, 59, SOLAR), (45, 58, SOLAR), (60, 38, SOLAR), (52, 24, DISH),
    # interni
    (3, 29, LOCKER), (4, 29, LOCKER), (3, 34, PIPES), (8, 29, O2), (6, 29, FIRST_AID), (23, 13, DESK), (26, 13, MONITOR), (28, 15, BIG_CLIP), (47, 11, NET), (44, 14, FIRST_AID), (18, 39, MONITOR), (18, 42, CONSOLE), (23, 39, FIRST_AID), (22, 39, CLIP), (45, 51, PIPES), (49, 47, FIRST_AID), (47, 51, BIG_CLIP), (38, 57, FIRST_AID), (35, 60, BIG_CLIP),
    (55, 28, LOCKER), (56, 28, LOCKER), (55, 34, PIPES), (58, 34, PIPES), (58, 28, MONITOR),
])
start_pos(lv, (4, 31), E, INDEX)
A = [(4, 31, 13)]
lv.scatter(1, [DRONE] * 11 + [DRONE_M] * 6 + [DRONE_H] * 6, rng, A, 6)
for x, y in ((7, 7), (56, 7), (55, 4), (28, 56), (32, 60)):       # guardia dei ripetitori
    lv.soft([(x, y, DRONE)])
lv.scatter(1, [260, 262, 278, 280, 296] * 2, rng, A, 5)           # mine fluttuanti originali
lv.scatter(3, [patrols.stand_code(SWAT, W), patrols.stand_code(SWAT, W, "medium"), patrols.stand_code(PROGUARD, W)], rng, [(60, 31, 3)], 2)
lv.exit(60, 29, 61, 33, 1)                                        # oltre il portello: piano 1

lv.secrets(INDEX, [[DOSSIER, O2, FIRST_AID], [GOLD, O2, BIG_CLIP]], (4, 31), area=9)
lv.colors((2, 3, 8), (120, 124, 132))
for x in range(3, 61):
    if lv.w[31, x] == AREA + 1:
        lv.decals.append((x, 31, "fl_hull_line"))
lv.paint(1, "hull", "starsky")
lv.paint([2, 3, 4, 5, 6, 7, 8], "deck", "deckceil")
lv.under_doors("hull_line", "deckceil")

# la tessera rossa arriva dal terzo ripetitore: per la verifica la si finge sul ripetitore piu' lontano
lv.o[6, 58] = lv.o[6, 58] or RED_KEY
fake = lv.o[6, 58] == RED_KEY
lv.verify({'ripetitore NO': (5, 5), 'ripetitore NE': (58, 5), 'ripetitore S': (30, 58), 'portello': (60, 31)}, 'scafo 86')
if fake:
    lv.o[6, 58] = 0
lv.save(INDEX, SPACE)
write_lines(INDEX, "shelter", ["2 3 4 5 6 7 8 9"])
