"""Epilogo, 1 di 3: il parco e le cantine di Villa Goldfire (indice 87).

Blake arriva in motoscafo al pontile (sud). Il viale d'onore porta dritto al portone, ma e' una trappola: telecamere,
cani, guardie e portone chiuso con la tessera ROSSA (nella casa del custode, giardino est).
Strada delle spie: il labirinto di siepi a ovest arriva a una grata allentata, da cui si entra nelle cantine
(creature e soldati). Le due strade si ritrovano alla scala di servizio che sale in casa.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]
from villa import *  # noqa: F401,F403,E402

init(sys.argv[1], sys.argv[2])
INDEX = 87
rng = random.Random(INDEX)
lv = Level(HEDGE)
lv.wall(0, 0, 63, 17, VAULT)                      # sotto la casa: cantine
lv.wall(0, 54, 63, 63, SEA)
# --- fuori
lv.area(29, 54, 34, 61, 1)                        # pontile
lv.area(8, 47, 55, 53, 2)                         # riva
lv.area(26, 19, 37, 46, 3)                        # viale d'onore
lv.area(3, 19, 23, 45, 4)                         # labirinto a ovest
lv.area(40, 19, 60, 45, 6)                        # giardino est
lv.area(24, 40, 25, 41, 3)                        # varchi dal viale ai giardini
lv.area(38, 40, 39, 41, 3)
lv.area(38, 24, 39, 25, 3)
lv.area(10, 46, 11, 46, 4)
lv.area(50, 46, 51, 46, 6)
# --- casa del custode (tessera rossa)
lv.wall(50, 20, 60, 30, FACADE)
lv.area(51, 21, 59, 29, 7)
lv.door(50, 25, DOOR_V)
lv.wall(55, 25, 55, 29, FACADE)
lv.door(55, 27, OFFICE_V)
# --- labirinto di siepi (muri alti: ci si nasconde)
for a in [(5, 43, 21, 43), (5, 21, 5, 41), (7, 41, 9, 41), (12, 41, 21, 41), (21, 33, 21, 41), (7, 39, 19, 39), (7, 23, 7, 37), (19, 25, 19, 37), (9, 37, 17, 37), (9, 21, 9, 35), (11, 35, 15, 35), (17, 23, 17, 35),
          (11, 23, 11, 33), (13, 33, 15, 33), (13, 21, 13, 31), (15, 25, 15, 31), (15, 21, 21, 21), (15, 23, 15, 23), (21, 23, 21, 31), (3, 45, 8, 45), (13, 45, 23, 45), (23, 19, 23, 38)]:
    lv.wall(*a, HEDGE)
for x, y in [(9, 28), (11, 28), (13, 26), (17, 29), (19, 31), (5, 33), (7, 30), (21, 27), (7, 41), (14, 39), (16, 43), (8, 43), (13, 37)]:
    if lv.w[y, x] == HEDGE:
        lv.w[y, x] = AREA + 4                      # scorciatoie
# --- cantine
lv.area(3, 11, 14, 15, 5)                         # sotto la grata
lv.area(3, 3, 14, 8, 8)                           # cripta
lv.area(17, 3, 32, 11, 9)                         # cantina dei vini
lv.area(35, 3, 52, 10, 10)                        # sala delle botti
lv.area(55, 3, 61, 15, 11)                        # scala di servizio
lv.door(8, 9, DOOR_H); lv.area(8, 10, 8, 10, 5)
lv.door(15, 6, DOOR_V); lv.area(16, 6, 16, 6, 9)
lv.door(33, 7, DOOR_V); lv.area(34, 7, 34, 7, 10)
lv.door(53, 6, DOOR_V); lv.area(54, 6, 54, 6, 11)
# --- atrio del portone
lv.area(27, 13, 36, 16, 12)
lv.area(37, 14, 53, 14, 12)
lv.door(54, 14, DOOR_V)
# --- facciata
for x in range(1, 63):
    lv.wall(x, 17, x, 18, FACADE)
    if x % 4 == 1 and not 29 <= x <= 34:
        lv.wall(x, 18, x, 18, VWINDOW)
lv.wall(31, 17, 31, 17, FACADE)
lv.area(31, 17, 31, 17, 12)
lv.door(31, 18, OFFICE_H, LOCK_RED)
lv.wall(12, 18, 12, 18, GRATE)
lv.o[18, 12] = PUSHWALL                           # si spinge: scorre dentro di due caselle
lv.area(12, 16, 12, 17, 5)
# --- rivestimenti
lv.skin(5, VAULT, {6: TORCH}, only=(VAULT,))
lv.skin(8, ROCKW, only=(VAULT,))
lv.skin(9, VAULT, {5: TORCH}, only=(VAULT,))
lv.skin(10, VAULT, {5: TORCH}, only=(VAULT,))
lv.skin(11, VAULT, {5: TORCH}, only=(VAULT,))
lv.skin(12, FACADE, only=(VAULT, TORCH))
for y in range(47, 54):
    lv.wall(7, y, 7, y, ROCKW); lv.wall(56, y, 56, y, ROCKW)
lv.wall(7, 54, 28, 54, SEA); lv.wall(35, 54, 56, 54, SEA)
lv.wall(28, 58, 28, 58, NIGHTSEA); lv.wall(12, 54, 12, 54, NIGHTSEA)    # la luna sul mare, da due soli punti
for x0, y0, x1, y1 in [(20, 5, 24, 5), (20, 8, 24, 8), (27, 5, 30, 5), (27, 8, 30, 8)]:
    lv.wall(x0, y0, x1, y1, VAULT)                # corsie della cantina
for x, y in [(39, 6), (43, 6), (47, 6), (41, 9), (45, 9), (49, 4)]:
    lv.wall(x, y, x, y, VAULT)                    # pilastri

elevator_up(lv, 58, 3, 11, 13, 55, 61)             # ascensore di servizio -> casa

P = [(RENTACOP, [(27, 21), (36, 21), (36, 44), (27, 44)], "base"),
     (PROGUARD, [(28, 26), (35, 26), (35, 36), (28, 36)], "base"),
     (RENTACOP, [(12, 49), (50, 49), (50, 52), (12, 52)], "base"),
     (PROGUARD, [(42, 33), (58, 33), (58, 43), (42, 43)], "base"),
     (SWAT, [(42, 20), (48, 20), (48, 30), (42, 30)], "medium"),
     (RENTACOP, [(4, 20), (4, 44)], "base"),
     (SWAT, [(28, 14), (35, 14), (35, 16), (28, 16)], "base")]
lv.reserve(*[p[1] for p in P])
lv.put(57, 24, ROTARY); lv.put(9, 13, ROTARY)       # cannone rotante: sulle due strade, chi prende il secondo trova munizioni
lv.soft([
    *[(x, y, ROTARY_BELT) for x, y in ((6, 13), (12, 7), (25, 9), (44, 8), (60, 9), (34, 15), (53, 28))],
    # pontile e riva
    (30, 61, BOAT), (33, 58, GARDEN_LAMP), (29, 55, GARDEN_LAMP), (34, 55, GARDEN_LAMP), (34, 61, CRATE1), (29, 58, DRUM), (18, 53, BOAT), (45, 53, BOAT), (10, 47, TOPIARY), (22, 47, GARDEN_LAMP), (41, 47, GARDEN_LAMP), (53, 47, TOPIARY), (15, 47, METRO_BENCH), (47, 47, METRO_BENCH), (9, 53, FIRST_AID), (55, 53, CLIP),
    # viale: fontana al centro, statue, lampioni, telecamere sulle siepi
    (31, 31, FOUNTAIN), (32, 31, FOUNTAIN), (30, 24, STATUE), (33, 24, STATUE), (30, 38, STATUE), (33, 38, STATUE),
    (26, 20, GARDEN_LAMP), (37, 20, GARDEN_LAMP), (26, 28, GARDEN_LAMP), (37, 28, GARDEN_LAMP), (26, 36, GARDEN_LAMP), (37, 36, GARDEN_LAMP), (26, 45, TOPIARY), (37, 45, TOPIARY), (29, 19, COLUMN), (33, 19, COLUMN), (28, 19, TOPIARY), (34, 19, TOPIARY),
    (26, 32, CAMERA), (37, 32, CAMERA), (26, 23, CAMERA), (37, 23, CAMERA), (26, 42, CAMERA), (37, 43, CAMERA),
    # labirinto
    (10, 45, GARDEN_LAMP), (22, 20, STATUE), (3, 20, STATUE), (16, 34, FOUNTAIN), (10, 20, BIG_CLIP), (18, 24, FIRST_AID), (8, 38, MONEY), (14, 28, LOOT), (20, 44, CLIP), (6, 22, WATER),
    # giardino est
    (45, 38, FOUNTAIN), (41, 36, TOPIARY), (41, 40, TOPIARY), (53, 37, TOPIARY), (53, 41, TOPIARY), (60, 32, STATUE), (60, 44, STATUE), (47, 45, METRO_BENCH), (55, 45, METRO_BENCH), (40, 20, GARDEN_LAMP), (49, 32, GARDEN_LAMP), (60, 38, GARDEN_LAMP), (46, 24, STATUE), (44, 27, TOPIARY), (40, 30, FIRST_AID), (59, 35, BIG_CLIP),
    # casa del custode
    (52, 21, DESK), (53, 22, SWIVEL), (51, 29, LOCKER), (54, 29, LOCKER), (59, 21, BUNK), (57, 21, LOCKER), (59, 24, MONITOR), (57, 29, ARMCHAIR), (58, 26, RED_KEY), (59, 29, BIG_CLIP), (56, 21, FIRST_AID), (51, 24, FLOOR_LAMP),
    # sotto la grata e cripta
    (3, 11, BARREL), (4, 11, BARREL), (3, 12, BARREL), (14, 11, WINE), (13, 15, RUBBLE), (5, 15, RUBBLE), (14, 14, CLIP), (3, 3, ARMOR), (14, 3, ARMOR), (6, 3, STATUE), (11, 3, STATUE), (3, 8, RUBBLE), (13, 8, RUBBLE), (12, 5, GOLD), (5, 5, FIRST_AID), (8, 4, LOOT),
    # cantina dei vini
    *[(x, 3, WINE) for x in range(18, 32, 2)], *[(x, 11, WINE) for x in range(18, 32, 2)], (17, 9, BARREL), (17, 10, BARREL), (32, 3, BARREL), (32, 10, BARREL), (25, 6, DINING), (26, 9, MONEY), (31, 9, HAM), (19, 7, BIG_CLIP),
    # sala delle botti
    *[(x, 3, BARREL) for x in range(36, 53, 2)], *[(x, 10, BARREL) for x in range(36, 53, 2)], (52, 4, BARREL), (52, 9, BARREL), (41, 5, CHANDELIER), (47, 8, CHANDELIER), (40, 8, FIRST_AID), (50, 7, BIG_CLIP), (45, 5, LOOT),
    # atrio e scala
    (27, 13, ARMOR), (36, 13, ARMOR), (30, 13, COLUMN), (33, 13, COLUMN), (31, 15, CHANDELIER), (55, 6, ARMOR), (61, 6, ARMOR), (61, 15, BARREL), (60, 15, BARREL), (58, 12, CHANDELIER), (61, 10, FIRST_AID), (55, 12, CLIP),
    # topi
    (6, 13, RAT), (11, 14, RAT), (6, 7, RAT), (22, 6, RAT), (29, 9, RAT), (38, 8, RAT), (48, 8, RAT), (57, 10, RAT), (59, 8, RAT),
])
start_pos(lv, (32, 59), N, INDEX)
A = [(32, 59, 11)]
lv.scatter(2, guards(3, 1) + [DOG, DOG_M], rng, A, 5)
lv.scatter(3, guards(3, 4, 2, 2, 2) + [DOG, DOG, DOG, DOG_M, DOG_H], rng, A, 3)
lv.scatter(4, guards(3, 1, 0, 1) + [DOG, DOG, DOG_M, DOG_H], rng, A, 4)
lv.scatter(6, guards(3, 3, 1, 1, 1) + [DOG, DOG, DOG, DOG, DOG_M, DOG_H], rng, A, 3)
lv.scatter(7, guards(1, 2, 1, 1), rng, A, 2)
lv.scatter(5, guards(1, 1) + [MUTANT[0], MUTANT[1]], rng, A, 3)
lv.scatter(8, [GENETIC[0], MUTANT[0], MUTANT[0], BRUTE[1], GENETIC[2]], rng, A, 3)
lv.scatter(9, [MUTANT[0], BRUTE[0], BRUTE[0], MUTANT[1], GENETIC[1]] + guards(0, 2, 1), rng, A, 3)
lv.scatter(10, [GENETIC[0], BRUTE[0], MUTANT[0], MUTANT[0], GENETIC[1], BRUTE[2]] + guards(0, 1, 2, 1), rng, A, 3)
lv.scatter(11, guards(0, 1, 1, 1), rng, A, 2)
lv.scatter(12, guards(0, 2, 3, 1, 1), rng, A, 2)
for kind, route, level in P:
    lv.patrol(kind, route, level)

lv.secrets(INDEX, [[ROTARY_BELT, FIRST_AID, GOLD], [LOOT, GOLD, FIRST_AID]], (32, 59), only=(5, 8, 9, 10, 11, 12))
lv.colors((3, 5, 14), (40, 52, 34))
lv.paint(1, "dock", "starsky")
lv.paint(2, "gravel", "starsky")
lv.floor(30, 19, 33, 46, "fl_gravel")
lv.paint([3, 4, 6], "grass", "starsky")
lv.paint([7], "parquet", "plaster")
lv.paint([5, 8, 9, 10, 11], "flagstone", "vaultceil")
lv.paint([12], "marble", "coffer")
lv.under_doors("flagstone", "vaultceil")
lv.decals += [(31, 19, "decal_carpet"), (31, 20, "decal_carpet"), (57, 3, "fl_carpet_ns"), (58, 3, "fl_carpet_ns")][:2]
lv.verify({'grata': (12, 19), 'cantina': (25, 10), 'casa del custode': (58, 26), 'portone': (31, 17), 'scala': (58, 4)}, 'villa 87')
lv.save(INDEX, HEDGE)
write_lines(INDEX, "prompts", ["12 18 [SPACE] PRY OFF THE LOOSE GRATE"])
write_lines(INDEX, "dark", ["4 5 8 9"])
