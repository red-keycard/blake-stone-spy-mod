"""Missione 5, piano 0: a bordo del cargo "Auriga" (indice 71).

Blake e' clandestino nella stiva di un cargo in viaggio da STAR Port a Habitat II; dagli oblo' scorrono le stelle.
Percorso: stiva -> corridoio centrale -> sala macchine (chiave ROSSA) -> posto di guardia -> cabina del capitano
(chiave GIALLA) -> plancia: si abbatte l'Ufficiale di Rotta e si prende il timone, che fa partire l'atterraggio.
Via silenziosa: dalla stiva un condotto pieno di topi porta agli alloggi dell'equipaggio.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from levelkit import *  # noqa: F401,F403,E402

init(sys.argv[1], sys.argv[2])
INDEX = 71
rng = random.Random(INDEX)
PORT, BULK, BULK2, ENG, CREW, POD, BRI, BOX = 10, 1, 2, 16, 42, 33, 26, 34   # gen_level_textures.py

lv = Level(BULK)
# --- stanze
lv.area(2, 18, 20, 46, 1)                     # stiva
lv.area(22, 31, 44, 34, 2)                    # corridoio centrale
lv.area(23, 21, 33, 29, 3)                    # alloggi
lv.area(35, 21, 44, 29, 4)                    # mensa
lv.area(23, 36, 44, 50, 5)                    # sala macchine
lv.area(46, 27, 51, 38, 6)                    # posto di guardia
lv.area(53, 26, 61, 40, 7)                    # plancia
lv.area(46, 16, 54, 24, 8)                    # cabina del capitano
lv.area(49, 25, 49, 25, 8)
lv.area(8, 15, 28, 15, 9)                     # condotto di servizio
lv.area(8, 16, 8, 17, 9)
lv.area(28, 16, 28, 20, 9)
lv.area(46, 40, 51, 49, 10)                   # capsule di salvataggio e deposito
# --- porte
lv.door(21, 32, DOOR_V)
lv.door(28, 30, OFFICE_H)
lv.door(40, 30, OFFICE_H)
lv.door(34, 25, OFFICE_V)
lv.door(30, 35, SPACE_H)
lv.door(42, 35, SPACE_H)
lv.door(45, 32, SECURE_V, LOCK_RED)
lv.door(49, 26, OFFICE_H)
lv.door(52, 32, SECURE_V, LOCK_YELLOW)
lv.door(49, 39, SPACE_H)
# --- rivestimenti: oblo' sui lati esterni, tubi in sala macchine, schermi in plancia
lv.skin(1, BULK, {5: BULK2})
lv.skin(2, BULK, {6: BULK2})
lv.skin(5, ENG, {7: BULK2})
lv.skin(6, BULK, {5: BRI})
lv.skin(3, CREW)
lv.skin(4, CREW)
lv.skin(8, CREW)
lv.skin(7, BRI)
lv.skin(9, BULK2)
lv.skin(10, BULK, {4: POD})
for x in (24, 26, 30, 32, 36, 38, 40, 42):
    lv.wall(x, 20, x, 20, PORT)
for x in (47, 49, 51, 53):
    lv.wall(x, 15, x, 15, PORT)
for y in range(20, 46, 4):
    lv.wall(1, y, 1, y, PORT)
for y in range(26, 40):
    lv.wall(62, y, 62, y, PORT)
for y in (42, 44, 46, 48):
    lv.wall(52, y, 52, y, PORT)
# --- stiva: pile di container che formano corsie (coperture per lo stealth)
for x0, y0, x1, y1 in [(5, 21, 7, 24), (11, 20, 12, 25), (16, 21, 18, 22), (5, 28, 9, 29), (13, 28, 14, 33), (17, 26, 18, 28),
                       (4, 33, 5, 37), (9, 33, 10, 38), (14, 36, 18, 37), (5, 41, 7, 42), (11, 41, 12, 45), (16, 40, 17, 43), (18, 32, 18, 33)]:
    lv.wall(x0, y0, x1, y1, BOX)
# --- sala macchine: due blocchi motore
lv.wall(27, 40, 29, 46, ENG)
lv.wall(38, 40, 40, 46, ENG)
lv.wall(4, 18, 6, 18, BULK)

# --- ronde: prima si riservano le corsie, poi gli arredi
P = [(RENTACOP, [(3, 26), (15, 26), (15, 19), (3, 19)], "base"),
     (PROGUARD, [(8, 31), (12, 31), (12, 39), (8, 39)], "base"),
     (RENTACOP, [(19, 34), (19, 45)], "base"),
     (RENTACOP, [(23, 32), (43, 32), (43, 33), (23, 33)], "base"),
     (PROGUARD, [(25, 38), (34, 38), (34, 48), (25, 48)], "base"),
     (RENTACOP, [(36, 38), (42, 38), (42, 48), (36, 48)], "base"),
     (PROGUARD, [(47, 28), (50, 28), (50, 36), (47, 36)], "medium"),
     (RENTACOP, [(37, 23), (43, 23), (43, 28), (37, 28)], "medium")]
lv.reserve(*[p[1] for p in P])

lv.soft([
    # stiva
    (2, 21, NET), (2, 24, NET), (2, 30, PALLET), (2, 34, PALLET), (2, 38, NET), (20, 20, NET), (20, 24, PALLET), (20, 28, NET), (20, 37, PALLET), (8, 46, NET), (13, 46, PALLET), (4, 46, DRUM), (5, 46, DRUM), (18, 46, DRUM),
    (10, 22, HOOK), (9, 27, HOOK), (12, 35, HOOK), (15, 43, HOOK), (20, 46, FORKLIFT), (7, 39, CLIP), (16, 24, CLIP), (2, 44, WATER),
    # corridoio
    (22, 34, PIPES), (33, 34, PIPES), (38, 34, DRUM), (36, 31, LOCKER), (25, 31, LOCKER),
    # alloggi
    (23, 21, BUNK), (25, 21, BUNK), (30, 21, BUNK), (32, 21, BUNK), (23, 25, BUNK), (23, 27, BUNK), (33, 29, LOCKER), (32, 29, LOCKER), (31, 29, LOCKER), (26, 25, DESK), (27, 25, SWIVEL), (33, 22, FIRST_AID),
    # mensa
    (38, 25, DINING), (40, 25, DINING), (38, 26, SWIVEL), (40, 26, SWIVEL), (39, 24, SWIVEL), (44, 21, LOCKER), (35, 21, TICKETS), (36, 29, CHICKEN), (44, 27, HAM), (41, 21, WATER),
    # sala macchine
    (32, 42, REACTOR), (32, 45, REACTOR), (43, 41, REACTOR), (24, 43, PIPES), (24, 40, PIPES), (23, 46, PIPES), (35, 50, PIPES), (31, 50, PIPES), (27, 50, PIPES), (39, 50, PIPES), (44, 45, PIPES), (23, 50, DRUM), (24, 50, DRUM), (44, 50, DRUM), (33, 36, CONSOLE), (37, 36, CONSOLE), (44, 36, BIG_CLIP), (23, 36, FIRST_AID), (33, 50, RED_KEY),
    # posto di guardia
    (46, 27, LOCKER), (47, 38, DESK), (48, 38, SWIVEL), (51, 38, LOCKER), (46, 38, MONITOR), (46, 30, MONITOR), (51, 27, BIG_CLIP),
    # deposito capsule
    (46, 49, NET), (48, 49, PALLET), (51, 49, O2), (46, 40, O2), (51, 41, FIRST_AID), (47, 45, MONEY), (50, 46, LOOT), (46, 47, BIG_CLIP),
    # cabina del capitano
    (54, 16, BUNK), (47, 17, STUDY), (48, 18, CAPCHAIR), (46, 21, LOCKER), (54, 20, ARMCHAIR), (54, 23, FLOOR_LAMP), (46, 24, FLOOR_LAMP), (51, 16, YELLOW_KEY), (53, 16, GOLD), (46, 16, LOOT),
    # plancia
    (61, 32, CONSOLE), (61, 30, CONSOLE), (61, 34, CONSOLE), (59, 32, CAPCHAIR), (59, 29, CAPCHAIR), (59, 35, CAPCHAIR), (57, 26, MONITOR), (59, 26, MONITOR), (57, 40, MONITOR), (59, 40, MONITOR), (55, 26, LOCKER), (55, 40, LOCKER), (53, 26, FIRST_AID), (53, 40, FIRST_AID), (61, 26, BIG_CLIP), (61, 40, BIG_CLIP),
    (56, 28, PIPES), (56, 37, PIPES),            # ripari per lo scontro con l'Ufficiale
    # topi: stiva e condotto
    (10, 15, RAT), (14, 15, RAT), (19, 15, RAT), (24, 15, RAT), (28, 18, RAT), (3, 40, RAT), (13, 26, RAT), (8, 45, RAT), (17, 31, RAT),
])
lv.put(57, 32, OFFICER)
start_pos(lv, (3, 44), N, INDEX)
START = [(3, 44, 9)]
R_, G_, W_ = (lambda k, l="base": patrols.stand_code(RENTACOP, k, l)), (lambda k, l="base": patrols.stand_code(PROGUARD, k, l)), (lambda k, l="base": patrols.stand_code(SWAT, k, l))
lv.scatter(1, [R_(E), R_(S), G_(W), R_(N), G_(S), G_(E, "medium"), R_(W, "medium"), G_(N, "hard")], rng, START, 4)
lv.scatter(2, [R_(W), G_(W), R_(E, "medium")], rng, START, 5)
lv.scatter(3, [R_(S), R_(E), G_(W, "medium")], rng, START, 3)
lv.scatter(4, [R_(W), R_(S), G_(S)], rng, START, 3)
lv.scatter(5, [G_(N), G_(E), R_(W), DRONE, DRONE, DRONE_M, DRONE_H, G_(S, "medium"), R_(N)], rng, START, 4)
lv.scatter(6, [G_(W), G_(S), W_(W, "medium"), DRONE_M], rng, START, 3)
lv.scatter(8, [G_(S), R_(E)], rng, START, 3)
lv.scatter(10, [R_(N), DRONE], rng, START, 3)
lv.scatter(7, [W_(W, "medium"), W_(W, "hard"), DRONE], rng, [(57, 32, 3)], 4)
for kind, route, level in P:
    lv.patrol(kind, route, level)

lv.secrets(INDEX, [[DOSSIER, BIG_CLIP, FIRST_AID], [GOLD, LOOT, BIG_CLIP]], (3, 44))
lv.colors((26, 30, 38), (52, 56, 64))
lv.paint([5, 9], "grating", "deckceil")
lv.paint([1, 2, 6, 7, 10], "deck", "deckceil")
lv.paint([3, 4, 8], "platform", "plaster")
lv.floor(56, 31, 58, 33, "fl_hull_line")
lv.under_doors("deck", "deckceil")
lv.verify({'chiave rossa': (33, 50), 'chiave gialla': (51, 16), 'timone': (61, 32), 'alloggi': (28, 22)}, 'cargo 71')
lv.save(INDEX, BULK)
write_lines(INDEX, "dark", ["1 9 5"])
