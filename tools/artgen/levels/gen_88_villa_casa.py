"""Epilogo, 2 di 3: pianterreno e primo piano di Villa Goldfire (indice 88).

Pianterreno (sud): scala di servizio, cucina, sala da pranzo, salone da ballo, atrio, biblioteca, giardino d'inverno.
La tessera ROSSA (nel salone da ballo) apre lo scalone. Primo piano (nord): galleria, casino', camere, studio di Goldfire
con la tessera GIALLA, che apre la torre verso gli appartamenti privati.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]
from villa import *  # noqa: F401,F403,E402

init(sys.argv[1], sys.argv[2])
INDEX = 88
rng = random.Random(INDEX)
lv = Level(WOODP)
# --- pianterreno
lv.area(2, 55, 7, 61, 1)                          # arrivo dalla scala di servizio
lv.area(9, 50, 20, 61, 2)                         # cucina
lv.area(22, 50, 36, 61, 3)                        # sala da pranzo
lv.area(38, 45, 61, 61, 4)                        # salone da ballo
lv.area(22, 34, 36, 48, 5)                        # atrio
lv.area(2, 34, 20, 48, 6)                         # biblioteca
lv.area(38, 34, 61, 43, 7)                        # giardino d'inverno
lv.area(2, 50, 6, 53, 16)                         # stanza segreta dietro la biblioteca
# --- primo piano
lv.area(28, 30, 30, 32, 8)                        # scalone
lv.area(3, 26, 60, 29, 8)                         # ballatoio
lv.area(2, 12, 18, 24, 9)                         # galleria
lv.area(20, 12, 40, 24, 10)                       # casino'
lv.area(42, 19, 50, 24, 11)                       # camera 1
lv.area(52, 19, 61, 24, 12)                       # camera 2
lv.area(42, 12, 61, 17, 13)                       # suite degli ospiti
lv.area(20, 2, 40, 10, 14)                        # studio di Goldfire
lv.area(2, 2, 9, 10, 15)                          # torre
lv.area(11, 5, 18, 8, 9)                          # anticamera della torre
# --- porte
for x, y, c in [(8, 58, OFFICE_V), (21, 55, OFFICE_V), (37, 55, OFFICE_V), (29, 49, OFFICE_H), (37, 47, OFFICE_V), (21, 41, OFFICE_V), (37, 38, OFFICE_V), (50, 44, OFFICE_H), (10, 25, OFFICE_H), (30, 25, OFFICE_H),
                (46, 25, OFFICE_H), (56, 25, OFFICE_H), (46, 18, OFFICE_H), (41, 15, OFFICE_V), (30, 11, OFFICE_H), (15, 11, OFFICE_H), (19, 20, OFFICE_V)]:
    lv.door(x, y, c)
lv.area(15, 9, 15, 10, 9)
lv.door(29, 33, SECURE_H, LOCK_RED)
lv.door(10, 7, SECURE_V, LOCK_YELLOW)
# --- rivestimenti
lv.skin(1, VAULT, {4: TORCH})
lv.skin(2, KITCHEN)
lv.skin(3, WOODP, {5: PAINT2, 7: CURTAIN})
lv.skin(4, MARBLEW, {4: CURTAIN})
lv.skin(5, MARBLEW, {6: PAINT1})
lv.skin(6, BOOKS)
lv.skin(7, MARBLEW, {3: HEDGE + 0} if False else {5: CURTAIN})
lv.skin(8, RED_D, {7: PAINT1})
lv.skin(9, GREEN_D, {3: PAINT1, 7: PAINT2})
lv.skin(10, RED_D, {5: CURTAIN})
lv.skin(11, GREEN_D, {5: CURTAIN})
lv.skin(12, GREEN_D, {5: PAINT2})
lv.skin(13, RED_D, {6: PAINT1})
lv.skin(14, WOODP, {3: BOOKS, 8: PAINT1})
lv.skin(15, MARBLEW, {4: TORCH})
lv.skin(16, VAULT, {3: TORCH})
for x, y in [(29, 62), (49, 62), (11, 33), (30, 1), (52, 11), (1, 18)]:
    lv.wall(x, y, x, y, FIREPL)
# biblioteca: scaffali a corsie; un armadio scorre e apre la stanza segreta
for x0, y0, x1, y1 in [(5, 37, 8, 37), (12, 37, 17, 37), (5, 40, 8, 40), (12, 40, 16, 40), (5, 43, 8, 43), (12, 43, 17, 43), (6, 46, 9, 46), (13, 46, 17, 46)]:
    lv.wall(x0, y0, x1, y1, BOOKS)
lv.wall(4, 49, 4, 49, BOOKS)
lv.o[49, 4] = PUSHWALL
# casino': bancone del bar
lv.wall(34, 14, 38, 14, WOODP)

P = [(RENTACOP, [(23, 35), (35, 35), (35, 47), (23, 47)], "base"),
     (PROGUARD, [(39, 46), (60, 46), (60, 60), (39, 60)], "base"),
     (SWAT, [(44, 50), (55, 50), (55, 56), (44, 56)], "medium"),
     (RENTACOP, [(23, 51), (35, 51), (35, 60), (23, 60)], "base"),
     (PROGUARD, [(3, 35), (19, 35), (19, 47), (3, 47)], "base"),
     (RENTACOP, [(39, 35), (60, 35), (60, 42), (39, 42)], "base"),
     (SWAT, [(4, 27), (59, 27), (59, 28), (4, 28)], "base"),
     (PROGUARD, [(3, 13), (17, 13), (17, 23), (3, 23)], "base"),
     (RENTACOP, [(21, 16), (39, 16), (39, 23), (21, 23)], "base"),
     (SWAT, [(21, 3), (39, 3), (39, 9), (21, 9)], "base"),
     (PROGUARD, [(43, 13), (60, 13), (60, 16), (43, 16)], "medium")]
elevator_up(lv, 4, 2, 15, 14, 2, 9)               # ascensore della torre -> appartamenti privati
elevator_arrival(lv, 1, 58)
lv.reserve(*[p[1] for p in P])
lv.put(6, 60, ROTARY)                             # per chi parte da qui; altrimenti vale come munizioni
lv.soft([
    *[(x, y, ROTARY_BELT) for x, y in ((13, 53), (30, 58), (47, 58), (59, 47), (24, 44), (11, 46), (55, 36), (17, 28), (46, 28), (8, 22), (30, 22), (26, 9), (16, 7))],
    (2, 61, BARREL), (3, 61, BARREL), (7, 55, BARREL), (2, 55, FIRST_AID), (7, 61, CLIP),
    # cucina
    *[(x, 61, DESK) for x in (10, 12, 14, 16)], (13, 55, DINING), (14, 55, DINING), (15, 55, DINING), (20, 50, LOCKER), (18, 50, LOCKER), (9, 50, BARREL), (9, 51, BARREL), (20, 61, BARREL), (11, 50, HAM), (13, 50, CHICKEN), (15, 50, CHICKEN), (19, 58, WATER), (12, 58, CLIP),
    # sala da pranzo
    *[(x, 55, DINING) for x in range(26, 33)], *[(x, 56, DINING) for x in range(26, 33)], (27, 53, CHANDELIER), (31, 53, CHANDELIER), (22, 50, TOPIARY), (36, 50, TOPIARY), (22, 61, ARMOR), (36, 61, ARMOR), (29, 58, HAM), (25, 53, FLOOR_LAMP), (33, 58, FLOOR_LAMP), (24, 58, MONEY),
    # salone da ballo
    *[(x, y, COLUMN) for x in (42, 47, 52, 57) for y in (48, 58)], (58, 53, PIANO), (57, 53, SWIVEL), *[(x, y, CHANDELIER) for x in (45, 50, 54) for y in (52, 55)], (38, 61, STATUE), (61, 61, STATUE), (61, 45, STATUE), (38, 45, STATUE), (61, 51, ARMCHAIR), (61, 56, ARMCHAIR), (48, 61, FLOOR_LAMP), (50, 61, FLOOR_LAMP), (61, 53, RED_KEY), (41, 53, FIRST_AID), (49, 53, BIG_CLIP),
    # atrio
    *[(x, y, COLUMN) for x in (25, 33) for y in (37, 41, 45)], (29, 41, FOUNTAIN), (29, 37, CHANDELIER), (29, 45, CHANDELIER), (22, 34, ARMOR), (36, 34, ARMOR), (27, 34, STATUE), (31, 34, STATUE), (22, 48, TOPIARY), (36, 48, TOPIARY), (26, 40, CLIP),
    # biblioteca
    (10, 38, STUDY), (10, 42, ARMCHAIR), (4, 41, ARMCHAIR), (18, 38, ARMCHAIR), (10, 45, FLOOR_LAMP), (18, 44, FLOOR_LAMP), (4, 38, FLOOR_LAMP), (10, 34, ARMCHAIR), (12, 34, ARMCHAIR), (2, 34, STATUE), (20, 48, STATUE), (10, 40, FIRST_AID),
    (3, 51, GOLD), (5, 51, GOLD), (4, 52, LOOT), (2, 53, BIG_CLIP), (6, 53, FIRST_AID), (6, 50, LOOT), (2, 50, ARMOR),
    # giardino d'inverno
    *[(x, y, TOPIARY) for x in (42, 46, 54, 58) for y in (37, 40)], (50, 38, FOUNTAIN), (44, 39, METRO_BENCH), (56, 39, METRO_BENCH), (61, 34, STATUE), (61, 43, STATUE), (38, 34, TOPIARY), (52, 43, FIRST_AID), (40, 39, CLIP),
    # ballatoio
    (3, 26, ARMOR), (60, 26, ARMOR), (3, 29, STATUE), (60, 29, STATUE), (16, 26, FLOOR_LAMP), (24, 29, TOPIARY), (36, 29, TOPIARY), (40, 26, FLOOR_LAMP), (51, 26, ARMOR), (20, 29, ARMCHAIR), (44, 29, ARMCHAIR), (52, 29, FIRST_AID), (29, 30, CHANDELIER),
    # galleria
    *[(x, y, STATUE) for x in (6, 10, 14) for y in (16, 20)], (8, 18, METRO_BENCH), (12, 18, METRO_BENCH), (2, 12, ARMOR), (18, 12, ARMOR), (2, 24, ARMOR), (18, 24, ARMOR), (7, 18, LOOT), (13, 18, MONEY), (10, 16, CHANDELIER), (4, 18, FIRST_AID), (18, 5, ARMOR), (18, 8, ARMOR), (12, 5, FLOOR_LAMP), (12, 8, BIG_CLIP),
    # casino'
    (24, 19, DINING), (28, 19, DINING), (32, 20, DINING), (24, 21, SWIVEL), (28, 20, SWIVEL), (32, 19, SWIVEL), (26, 19, CHANDELIER), (33, 18, CHANDELIER), (34, 13, WINE), (36, 13, WINE), (38, 13, WINE), (35, 15, SWIVEL), (37, 15, SWIVEL), (20, 12, TICKETS), (22, 12, TICKETS), (24, 12, TICKETS), (26, 12, TICKETS), (20, 24, TOPIARY), (40, 24, TOPIARY), (28, 13, PIANO), (36, 20, MONEY), (26, 21, MONEY), (31, 18, GOLD),
    # camere
    (42, 19, BUNK), (44, 19, FLOOR_LAMP), (50, 19, STUDY), (50, 23, LOCKER), (42, 23, ARMCHAIR), (48, 21, MONEY), (61, 19, BUNK), (59, 19, FLOOR_LAMP), (52, 19, STUDY), (52, 23, LOCKER), (61, 23, ARMCHAIR), (54, 21, FIRST_AID),
    (49, 12, BUNK), (55, 12, BUNK), (52, 14, CHANDELIER), (47, 15, ARMCHAIR), (57, 15, ARMCHAIR), (61, 12, STATUE), (42, 17, STATUE), (61, 17, LOCKER), (59, 14, LOOT), (45, 14, BIG_CLIP),
    # studio
    (30, 4, STUDY), (30, 3, CAPCHAIR) if False else (31, 5, CAPCHAIR), (24, 5, ARMCHAIR), (36, 5, ARMCHAIR), (24, 7, ARMCHAIR), (36, 7, ARMCHAIR), (20, 2, STATUE), (40, 2, STATUE), (20, 10, ARMOR), (40, 10, ARMOR), (27, 5, FLOOR_LAMP), (33, 5, FLOOR_LAMP), (30, 6, CHANDELIER), (28, 4, YELLOW_KEY), (37, 4, GOLD), (23, 4, GOLD), (33, 7, FIRST_AID),
    # torre
    (2, 10, ARMOR), (9, 10, ARMOR), (9, 5, STATUE), (6, 7, CHANDELIER), (2, 6, FIRST_AID), (8, 10, BIG_CLIP),
])
start_pos(lv, (4, 58), E, INDEX)
A = [(4, 58, 8)]
lv.scatter(2, guards(2, 2, 0, 1, 1), rng, A, 3)
lv.scatter(3, guards(2, 2, 1, 1, 1), rng, A, 3)
lv.scatter(4, guards(3, 4, 3, 2, 2) + [DOG, DOG, DOG_M], rng, A, 4)
lv.scatter(5, guards(1, 3, 2, 1, 1) + [DOG], rng, A, 3)
lv.scatter(6, guards(3, 2, 0, 1, 1) + [G(SCIENTIST, 0), G(SCIENTIST, 2)], rng, A, 3)
lv.scatter(7, guards(1, 2, 0, 1) + [DOG, DOG, DOG_M, DOG_H, MUTANT[0]], rng, A, 4)
lv.scatter(8, guards(2, 3, 2, 2, 2) + [DOG, DOG_M], rng, A, 4)
lv.scatter(9, guards(2, 2, 1, 2, 1) + [DRONE], rng, A, 3)
lv.scatter(10, guards(3, 3, 2, 2, 1) + [DRONE, DRONE_M], rng, A, 3)
lv.scatter(11, guards(1, 1, 0, 1), rng, A, 3)
lv.scatter(12, guards(0, 1, 1), rng, A, 3)
lv.scatter(13, guards(1, 2, 1, 1), rng, A, 3)
lv.scatter(14, guards(0, 3, 4, 2, 2) + [DOG, DOG], rng, A, 3)
lv.scatter(15, guards(0, 0, 2, 1) + [DRONE], rng, A, 2)
for kind, route, level in P:
    lv.patrol(kind, route, level)

lv.secrets(INDEX, [[ROTARY_BELT, FIRST_AID, GOLD], [LOOT, GOLD, FIRST_AID]], (4, 58))
lv.colors((150, 142, 124), (70, 40, 22))
lv.floor(28, 30, 30, 32, "fl_carpet"); lv.floor(3, 27, 60, 27, "fl_carpet_ew") if False else None
lv.floor(28, 34, 30, 48, "fl_carpet")
lv.paint([1, 16], "flagstone", "vaultceil")
lv.paint(2, "kitchen", "plaster")
lv.paint([3, 6], "parquet", "coffer")
lv.paint([4, 5, 7, 15], "marble", "plaster")
lv.paint([8, 10, 13], "carpet", "plaster")
lv.paint([9, 11, 12, 14], "parquet", "coffer")
lv.under_doors("parquet", "coffer")
lv.verify({'tessera rossa': (61, 53), 'scalone': (29, 31), 'tessera gialla': (28, 4), 'torre': (4, 3), 'stanza segreta': (4, 52), 'giardino': (50, 41), 'suite': (52, 16)}, 'villa 88')
lv.save(INDEX, WOODP)
write_lines(INDEX, "dark", ["1 6 16"])
