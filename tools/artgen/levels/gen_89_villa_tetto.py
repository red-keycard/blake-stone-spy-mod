"""Epilogo, 3 di 3: appartamenti privati e tetto di Villa Goldfire (indice 89).

Torre -> corridoio -> camera padronale, spogliatoio, laboratorio privato (tessera ROSSA) -> scala -> tetto.
Sul tetto Goldfire beve il siero e diventa la creatura: boss finale con barra della vita. Comignoli e condizionatori
fanno da riparo dai globi di acido; i kit medici ai bordi ricompaiono; sotto i due terzi e un terzo arrivano droni.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]
from villa import *  # noqa: F401,F403,E402

init(sys.argv[1], sys.argv[2])
INDEX = 89
rng = random.Random(INDEX)
lv = Level(WOODP)
lv.area(2, 55, 7, 61, 1)                          # torre
lv.area(9, 55, 61, 58, 2)                         # corridoio
lv.area(8, 57, 8, 57, 2)
lv.area(9, 41, 24, 53, 3)                         # camera padronale
lv.area(26, 41, 36, 53, 4)                        # spogliatoio e sala trofei
lv.area(38, 39, 61, 53, 5)                        # laboratorio privato
lv.area(2, 39, 7, 52, 6)                          # stanza dei monitor
lv.area(29, 35, 33, 38, 7)                        # scala del tetto
lv.wall(1, 1, 62, 33, NIGHTSEA)
lv.area(4, 3, 59, 31, 8)                          # tetto
lv.door(31, 34, SECURE_H); lv.area(31, 32, 31, 33, 8)
for x, y, c in [(16, 54, OFFICE_H), (31, 54, OFFICE_H), (49, 54, SPACE_H), (25, 47, OFFICE_V), (37, 46, SPACE_V), (8, 46, SECURE_V)]:
    lv.door(x, y, c)
lv.door(31, 39, SECURE_H, LOCK_RED); lv.area(31, 40, 31, 40, 4)
lv.skin(1, MARBLEW, {4: TORCH}); lv.skin(2, RED_D, {5: PAINT1, 8: PAINT2}); lv.skin(3, GREEN_D, {4: CURTAIN, 7: PAINT1}); lv.skin(4, WOODP, {3: BOOKS, 5: PAINT2})
lv.skin(5, KITCHEN, {4: VENTW}); lv.skin(6, WOODP, {3: BOOKS}); lv.skin(7, VAULT, {3: TORCH}); lv.skin(8, PARAPET, only=(NIGHTSEA,))
lv.wall(31, 2, 31, 2, NIGHTSEA)                   # la luna alle spalle di Goldfire
for x, y in [(16, 40), (31, 0)]:
    if y: lv.wall(x, y, x, y, FIREPL)
lv.wall(28, 32, 30, 33, FACADE); lv.wall(32, 32, 34, 33, FACADE)
# laboratorio: due file di celle
for x0, y0, x1, y1 in [(43, 43, 44, 45), (49, 43, 50, 45), (55, 43, 56, 45), (43, 48, 44, 49), (55, 48, 56, 49)]:
    lv.wall(x0, y0, x1, y1, VENTW)
# --- tetto: ripari pieni (comignoli e vani tecnici)
for x0, y0, x1, y1 in [(12, 9, 14, 10), (12, 20, 13, 23), (22, 14, 23, 16), (20, 26, 23, 27), (40, 14, 41, 16), (40, 26, 43, 27), (49, 9, 51, 10), (50, 20, 51, 23), (30, 20, 33, 21)]:
    lv.wall(x0, y0, x1, y1, VENTW)

P = [(SWAT, [(10, 56), (60, 56), (60, 57), (10, 57)], "base"),
     (PROGUARD, [(10, 42), (23, 42), (23, 52), (10, 52)], "base"),
     (RENTACOP, [(27, 42), (35, 42), (35, 52), (27, 52)], "medium"),
     (SWAT, [(39, 41), (60, 41), (60, 51), (39, 51)], "base"),
     (PROGUARD, [(46, 42), (53, 42), (53, 47), (46, 47)], "base")]
elevator_arrival(lv, 1, 59)
lv.reserve(*[p[1] for p in P])
lv.put(6, 58, ROTARY)
lv.soft([
    *[(x, y, ROTARY_BELT) for x, y in ((26, 57), (48, 57), (17, 45), (30, 47), (47, 46), (59, 50), (30, 37), (20, 21), (43, 21), (11, 13), (52, 13), (31, 28), (31, 11))],
    (2, 55, ARMOR), (7, 55, ARMOR), (7, 61, STATUE), (4, 58, CHANDELIER), (2, 58, FIRST_AID), (2, 60, BIG_CLIP),
    *[(x, 55, ARMOR) for x in (12, 24, 40, 56)], *[(x, 58, STATUE) for x in (14, 28, 44, 58)], (20, 58, FLOOR_LAMP), (36, 58, FLOOR_LAMP), (52, 58, FLOOR_LAMP), (34, 55, TOPIARY), (61, 58, FIRST_AID), (61, 55, TOPIARY),
    # camera padronale
    (16, 43, BUNK), (13, 43, FLOOR_LAMP), (19, 43, FLOOR_LAMP), (12, 47, ARMCHAIR), (12, 49, ARMCHAIR), (14, 48, STUDY), (20, 47, PIANO), (16, 48, CHANDELIER), (9, 41, STATUE), (24, 41, STATUE), (9, 53, TOPIARY), (24, 53, TOPIARY), (18, 50, FIRST_AID), (21, 45, GOLD), (11, 44, LOOT),
    # sala dei trofei
    *[(x, y, ARMOR) for x in (29, 33) for y in (44, 47, 50)], (31, 45, CHANDELIER), (31, 50, CHANDELIER), (26, 41, STATUE), (36, 41, STATUE), (36, 53, STATUE), (26, 53, STATUE), (28, 47, BIG_CLIP), (34, 47, FIRST_AID), (28, 51, GOLD),
    # laboratorio
    (46, 44, REACTOR), (52, 45, REACTOR), (41, 44, SERUM), (41, 47, SERUM), (58, 44, SERUM), (58, 47, SERUM), (47, 49, SERUM), (52, 49, SERUM), (40, 39, LOCKER), (42, 39, LOCKER), (44, 39, MONITOR), (46, 39, MONITOR), (54, 39, MONITOR), (56, 39, MONITOR), (58, 39, LOCKER), (38, 53, PIPES), (61, 53, PIPES), (38, 39, PIPES), (61, 39, PIPES), (50, 39, CONSOLE), (50, 47, RED_KEY), (45, 53, FIRST_AID), (56, 53, BIG_CLIP), (61, 46, FIRST_AID), (43, 52, SWIVEL),
    # stanza dei monitor
    *[(2, y, MONITOR) for y in range(40, 52, 2)], (4, 41, SWIVEL), (4, 45, SWIVEL), (4, 49, SWIVEL), (7, 39, LOCKER), (7, 52, LOCKER), (6, 43, DESK), (6, 50, DESK), (3, 52, BIG_CLIP), (3, 39, GOLD),
    (29, 35, BARREL), (33, 35, BARREL), (29, 38, FIRST_AID), (33, 38, BIG_CLIP), (31, 36, CHANDELIER),
    # tetto: condizionatori, lampioni, antenne, vasi
    (9, 14, AC_UNIT), (17, 6, AC_UNIT), (26, 9, AC_UNIT), (37, 9, AC_UNIT), (46, 6, AC_UNIT), (54, 14, AC_UNIT), (17, 18, AC_UNIT), (46, 18, AC_UNIT), (27, 24, AC_UNIT), (36, 24, AC_UNIT), (9, 27, AC_UNIT), (54, 27, AC_UNIT),
    (5, 4, GARDEN_LAMP), (58, 4, GARDEN_LAMP), (5, 30, GARDEN_LAMP), (58, 30, GARDEN_LAMP), (26, 31, TOPIARY), (36, 31, TOPIARY), (24, 4, DISH), (39, 4, DISH), (28, 5, TOPIARY), (35, 5, TOPIARY), (27, 17, STATUE), (36, 17, STATUE), (31, 5, SERUM), (8, 8, SOLAR), (55, 8, SOLAR), (15, 29, SOLAR), (48, 29, SOLAR),
    # kit che ricompaiono, lontani fra loro; munizioni
    (4, 17, HEAL), (59, 17, HEAL), (14, 3, HEAL), (49, 3, HEAL), (12, 31, HEAL), (51, 31, HEAL),
    (24, 29, BIG_CLIP), (39, 29, BIG_CLIP), (5, 10, BIG_CLIP), (58, 10, BIG_CLIP), (18, 12, BIG_CLIP), (45, 12, BIG_CLIP), (31, 14, BIG_CLIP), (8, 22, BIG_CLIP), (55, 22, BIG_CLIP), (25, 21, BIG_CLIP), (38, 21, BIG_CLIP),
])
lv.put(31, 7, GOLDFIRE)
start_pos(lv, (4, 59), E, INDEX)
A = [(4, 59, 7)]
lv.scatter(2, guards(1, 4, 4, 2, 2) + [DOG, DOG, DOG_M], rng, A, 4)
lv.scatter(3, guards(0, 3, 3, 1, 2) + [DOG, DOG], rng, A, 3)
lv.scatter(4, guards(0, 2, 3, 1, 1) + [DRONE], rng, A, 3)
lv.scatter(5, guards(0, 3, 4, 2, 2) + [GENETIC[0], BRUTE[0], MUTANT[0], GENETIC[1], DRONE, DRONE_M, G(SCIENTIST, 0), G(SCIENTIST, 1), G(SCIENTIST, 3)], rng, A, 3)
lv.scatter(6, guards(0, 1, 2, 1), rng, A, 3)
lv.scatter(7, guards(0, 0, 2, 0, 1), rng, A, 2)
for kind, route, level in P:
    lv.patrol(kind, route, level)

lv.secrets(INDEX, [[ROTARY_BELT, FIRST_AID, GOLD], [LOOT, GOLD, FIRST_AID]], (4, 59), only=(2, 3, 4, 5, 6))
lv.colors((3, 5, 14), (96, 92, 88))
lv.paint(8, "roof", "starsky")
lv.paint([1], "marble", "plaster"); lv.paint([2, 3], "carpet", "plaster"); lv.paint([4, 6], "parquet", "coffer"); lv.paint(5, "kitchen", "plaster"); lv.paint(7, "flagstone", "vaultceil")
lv.under_doors("parquet", "coffer")
lv.verify({'laboratorio': (50, 47), 'scala': (31, 36), 'Goldfire': (31, 9), 'monitor': (4, 45), 'camera': (16, 46)}, 'villa 89')
lv.save(INDEX, WOODP)
write_lines(INDEX, "dark", ["6"])
