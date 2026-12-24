"""Missione 2, piano 0: la baia d'attracco della Floating Fortress (indice 26).

Si comincia dentro la "Kestrel", appena atterrata. Usciti dal portello arriva una squadra d'ispezione.
Percorso: baia -> corridoio -> alloggi a sud-ovest (tessera GIALLA) -> posto di guardia -> sala macchine -> ascensore.
L'ascensore sta nella stessa posizione di quello del piano 1 (x 29-35, y 39-45): non va spostato.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from levelkit import *  # noqa: F401,F403,E402
import meshkit as mk  # noqa: E402

init(sys.argv[1], sys.argv[2])
INDEX = 26
rng = random.Random(INDEX)
FB, FB2, ENG, CREW, HAZ, BRI, BOX, PORT = 2, 4, 16, 42, 33, 26, 52, 10
CX, TAIL = 31, 23

lv = Level(FB)
m = mk.Mesh('b')
lv.area(14, 6, 49, 29, 1)                     # baia (36 x 24)
lv.area(4, 31, 60, 33, 2)                     # corridoio
lv.area(4, 36, 14, 48, 3)                     # alloggi
lv.area(16, 36, 26, 43, 7)                    # mensa
lv.area(16, 45, 26, 54, 5)                    # lavanderia e magazzino viveri
lv.area(37, 37, 50, 50, 4)                    # sala macchine
lv.area(52, 36, 61, 48, 8)                    # posto di guardia
lv.area(2, 10, 12, 28, 9)                     # stiva doganale
lv.area(51, 10, 61, 28, 10)                   # controllo del traffico
lv.area(52, 50, 61, 57, 11)                   # armeria
ship = mk.ship(lv, m, CX, TAIL, 6, 0, FB)
WINDOWS = [(50, y) for y in range(14, 20)]
lv.elevator(29, 39, 4, source=16, fill=FB)
lv.wall(36, 37, 36, 50, FB)
lv.area(35, 42, 36, 42, 4)
# --- porte
lv.door(9, 34, OFFICE_H); lv.w[35, 9] = AREA + 3
lv.door(21, 34, OFFICE_H); lv.w[35, 21] = AREA + 7
lv.door(15, 40, OFFICE_V)
lv.door(20, 44, OFFICE_H)
lv.door(15, 47, OFFICE_V)
lv.door(56, 34, SPACE_H); lv.w[35, 56] = AREA + 8
lv.door(51, 43, SECURE_V, LOCK_YELLOW)
lv.door(56, 49, SECURE_H)
lv.door(7, 29, DOOR_H); lv.w[30, 7] = AREA + 2
lv.door(56, 29, DOOR_H); lv.w[30, 56] = AREA + 2
lv.door(20, 30, SPACE_H)
lv.door(43, 30, SPACE_H)
lv.door(13, 18, SPACE_V)
lv.door(50, 25, DOOR_V)
mk.hall(lv, m, 14, 6, 49, 29, 10, gate=(27, 36), windows=WINDOWS, signs=[(17, 30), (46, 30), (13, 11), (13, 24), (50, 22), (22, 5), (41, 5)])
for x, y, k, h in [(15, 7, 2, 1), (15, 10, 1, 2), (18, 8, 2, 2), (45, 7, 1, 2), (47, 9, 2, 1), (43, 10, 2, 1), (17, 26, 2, 2), (15, 23, 1, 1), (19, 23, 2, 1), (24, 27, 1, 1), (38, 27, 2, 2), (42, 24, 1, 1), (46, 27, 2, 1), (46, 23, 1, 2),
                   (19, 14, 1, 1), (19, 18, 2, 1), (43, 14, 1, 1), (43, 20, 2, 1)]:
    lv.decals += [(x, y, 'fl_deck'), (x + 1, y, 'fl_deck')]
    mk.stack(lv, m, x, y, k, h, FB)
mk.tank(lv, m, 15, 14, FB)
lv.decals += [(x, y, 'fl_deck') for x in (15, 16) for y in (14, 15)]
lv.blocked = m.mark
# --- rivestimenti (i codici dell'ascensore, copiati dal piano 1, non si toccano)
for a, c, e in ((2, FB, {6: FB2, 9: HAZ}), (3, CREW, None), (7, CREW, None), (5, FB2, None), (4, ENG, {6: FB2}), (8, FB, {5: BRI}), (9, FB, {5: FB2}), (10, BRI, None), (11, FB2, {4: HAZ})):
    lv.skin(a, c, e, only=(FB,))
for y in range(12, 28, 3):
    lv.wall(62, y, 62, y, PORT); lv.wall(1, y, 1, y, PORT)
for x0, y0, x1, y1 in [(4, 13, 5, 15), (8, 13, 9, 16), (4, 19, 6, 20), (9, 20, 10, 22), (4, 24, 5, 26), (18, 48, 19, 50), (22, 48, 23, 51)]:
    lv.wall(x0, y0, x1, y1, BOX)
lv.wall(41, 41, 42, 45, ENG); lv.wall(45, 41, 46, 45, ENG)

P = [(PROGUARD, [(22, 9), (40, 9), (40, 26), (22, 26)], "base"),
     (RENTACOP, [(17, 9), (17, 21)], "base"),
     (RENTACOP, [(47, 12), (47, 21)], "base"),
     (PROGUARD, [(5, 32), (27, 32)], "base"),
     (PROGUARD, [(33, 32), (59, 32)], "base"),
     (RENTACOP, [(5, 39), (13, 39), (13, 46), (5, 46)], "base"),
     (PROGUARD, [(38, 39), (49, 39), (49, 48), (38, 48)], "base"),
     (RENTACOP, [(3, 11), (11, 11), (11, 27), (3, 27)], "base"),
     (PROGUARD, [(53, 38), (60, 38), (60, 47), (53, 47)], "medium"),
     (RENTACOP, [(54, 12), (59, 12), (59, 26), (54, 26)], "medium")]
lv.reserve(*[p[1] for p in P])
lv.soft([
    # alloggi
    (4, 36, BUNK), (6, 36, BUNK), (12, 36, BUNK), (14, 36, BUNK), (4, 41, BUNK), (4, 43, BUNK), (8, 42, BUNK), (10, 42, BUNK), (8, 44, BUNK), (10, 44, BUNK), (4, 48, LOCKER), (5, 48, LOCKER), (6, 48, LOCKER), (8, 48, DESK), (9, 48, SWIVEL), (13, 48, LOCKER), (14, 48, YELLOW_KEY), (14, 44, FIRST_AID), (4, 38, MONEY),
    # mensa
    (18, 38, DINING), (18, 41, DINING), (22, 38, DINING), (22, 41, DINING), (19, 38, SWIVEL), (17, 41, SWIVEL), (23, 38, SWIVEL), (21, 41, SWIVEL), (26, 36, LOCKER), (26, 38, TICKETS), (26, 40, TICKETS), (26, 43, HAM), (16, 43, CHICKEN), (16, 36, WATER),
    # viveri
    (16, 45, PALLET), (24, 45, NET), (26, 45, DRUM), (26, 48, PALLET), (16, 54, NET), (20, 54, DRUM), (21, 54, DRUM), (26, 54, PALLET), (25, 52, NET), (26, 51, BIG_CLIP), (17, 52, FIRST_AID), (19, 45, RAT), (24, 53, RAT), (17, 50, RAT),
    # sala macchine
    (43, 41, REACTOR), (44, 45, REACTOR), (37, 37, PIPES), (40, 37, PIPES), (44, 37, PIPES), (48, 37, PIPES), (50, 38, PIPES), (50, 47, PIPES), (50, 50, PIPES), (46, 50, PIPES), (42, 50, PIPES), (37, 50, DRUM), (38, 50, DRUM), (37, 46, CONSOLE), (37, 38, FIRST_AID), (50, 40, BIG_CLIP), (39, 50, LOOT), (43, 43, CLIP),
    # posto di guardia e armeria
    (52, 36, LOCKER), (53, 36, LOCKER), (61, 36, MONITOR), (61, 38, MONITOR), (58, 36, DESK), (58, 37, SWIVEL), (61, 48, LOCKER), (52, 48, CLIP), (57, 42, DESK), (56, 42, SWIVEL), (61, 42, FIRST_AID),
    (52, 57, LOCKER), (53, 57, LOCKER), (54, 57, LOCKER), (60, 57, LOCKER), (61, 57, BURST_RIFLE), (61, 50, NET), (52, 50, NET), (59, 57, BIG_CLIP), (57, 57, BIG_CLIP), (61, 53, FIRST_AID), (55, 54, PALLET), (58, 54, PALLET), (52, 53, GOLD),
    # stiva doganale
    (2, 10, NET), (12, 10, PALLET), (7, 18, HOOK), (12, 14, DRUM), (12, 21, NET), (12, 28, PALLET), (2, 28, DRUM), (2, 21, FIRST_AID), (7, 24, PALLET), (2, 16, CLIP), (12, 23, CLIP), (6, 17, DESK),
    # controllo del traffico
    (52, 13, CONSOLE), (52, 16, CONSOLE), (52, 19, CONSOLE), (53, 16, CAPCHAIR), (53, 20, CAPCHAIR), (52, 10, MONITOR), (54, 10, MONITOR), (57, 10, MONITOR), (60, 10, MONITOR), (57, 16, DESK), (57, 17, SWIVEL), (57, 21, DESK), (57, 22, SWIVEL), (61, 20, LOCKER), (61, 22, LOCKER), (51, 28, LOCKER), (61, 28, BIG_CLIP), (61, 10, FIRST_AID), (52, 23, LOOT),
    # corridoio
    (4, 31, PIPES), (4, 33, PIPES), (15, 33, DRUM), (28, 33, PIPES), (38, 33, PIPES), (47, 33, DRUM), (60, 31, PIPES), (30, 33, FIRST_AID), (52, 33, WATER), (12, 33, CLIP),
    # baia
    (14, 6, CLIP), (49, 6, FIRST_AID), (14, 29, FIRST_AID), (49, 29, CLIP), (49, 18, FORKLIFT), (14, 18, PALLET), (14, 20, DRUM), (28, 28, PALLET), (35, 28, NET), (48, 13, DRUM), (36, 29, CLIP), (26, 29, CLIP), (49, 14, MONEY),
    # nella nave: rifornimento prima di uscire
    (30, 16, FIRST_AID), (32, 21, BIG_CLIP), (30, 21, CLIP), (30, 20, CLIP), (30, 13, WATER),
])
start_pos(lv, (31, 13), S, INDEX)
ST = [(31, 22, 7)]
R_, G_, W_ = (lambda k, l="base": patrols.stand_code(RENTACOP, k, l)), (lambda k, l="base": patrols.stand_code(PROGUARD, k, l)), (lambda k, l="base": patrols.stand_code(SWAT, k, l))
lv.scatter(1, [G_(S), G_(W), G_(E), R_(N), W_(W), W_(N, "medium"), G_(N, "medium"), W_(E, "hard"), DRONE_M], rng, ST, 5)
lv.scatter(2, [G_(E), R_(W), G_(W), R_(E, "medium")], rng, ST, 6)
lv.scatter(3, [R_(E), R_(N), G_(S)], rng, ST, 3)
lv.scatter(7, [R_(W), R_(S), G_(E), R_(N, "medium")], rng, ST, 3)
lv.scatter(5, [R_(W), G_(N, "medium")], rng, ST, 3)
lv.scatter(4, [G_(W), G_(N), W_(S), DRONE, W_(E, "medium")], rng, ST, 3)
lv.scatter(8, [G_(W), W_(S), G_(N), DOG_M], rng, ST, 3)
lv.scatter(11, [W_(N), G_(E, "medium")], rng, ST, 3)
lv.scatter(9, [G_(S), R_(E), DOG], rng, ST, 3)
lv.scatter(10, [G_(W), R_(S), W_(W, "medium")], rng, ST, 3)
for kind, route, level in P:
    lv.patrol(kind, route, level)

lv.secrets(INDEX, [[DOSSIER, BIG_CLIP, FIRST_AID], [GOLD, LOOT, BIG_CLIP]], (31, 13), only=[2, 3, 5, 7, 8, 9, 11])
lv.colors((30, 27, 34), (60, 56, 62))
lv.paint([1, 6], "deck")
lv.paint([4], "grating", "deckceil")
lv.paint([0, 2, 5, 8, 9, 10, 11], "deck", "deckceil")
lv.paint([3, 7], "platform", "plaster")
lv.under_doors("deck", "deckceil")
lv.verify({'uscita': ship['ramp'], 'gialla': (14, 48), 'ascensore': (35, 42), 'armeria': (56, 53)}, 'baia 26')
lv.save(INDEX, FB)
m.save(INDEX)
