"""Missione 1, uscita: l'hangar dello STAR Institute (indice 13).

Blake deve rubare la navetta "Kestrel". Percorso: montacarichi -> posto di controllo -> corridoio ->
caserma (tessera GIALLA) -> sala controllo a est (tessera ROSSA, comando del portellone) -> due morse ai lati della
nave e pompa del carburante al serbatoio dell'hangar -> portello di coda (ROSSO) -> posto di pilotaggio: 40 secondi di
riscaldamento motori mentre arrivano due squadre, poi il volo.
Morse e pompa si possono azionare in qualsiasi ordine. Via silenziosa: condotto dallo spogliatoio al magazzino.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from levelkit import *  # noqa: F401,F403,E402
import meshkit as mk  # noqa: E402

init(sys.argv[1], sys.argv[2])
INDEX = 13
rng = random.Random(INDEX)
BULK, BULK2, ENG, CREW, HAZ, BRI = 1, 2, 16, 42, 33, 26            # gen_level_textures.py
ESIGN, ESIDE, EDOOR = 50, 22, 60
CX, TAIL = 31, 23

lv = Level(BULK)
m = mk.Mesh('a')
# --- stanze
lv.area(14, 6, 49, 29, 5)                     # hangar (36 x 24)
lv.area(4, 31, 60, 33, 2)                     # corridoio sud
lv.area(30, 34, 33, 50, 1)                    # passaggio dal montacarichi
lv.area(26, 44, 37, 50, 1)                    # posto di controllo
lv.area(28, 52, 35, 59, 3)                    # atrio del montacarichi
lv.area(4, 37, 14, 47, 4)                     # spogliatoio
lv.area(16, 37, 27, 42, 7)                    # caserma
lv.area(16, 44, 23, 52, 7)                    # caserma, bagni e deposito
lv.area(18, 43, 18, 43, 7)
lv.area(36, 36, 48, 42, 8)                    # officina
lv.area(50, 36, 61, 50, 9)                    # deposito carburante
lv.area(2, 10, 12, 28, 10)                    # magazzino
lv.area(51, 10, 61, 21, 11)                   # sala controllo
lv.area(51, 23, 61, 29, 12)                   # posto di guardia
lv.area(2, 30, 2, 41, 13)                     # condotto
lv.area(2, 29, 2, 29, 13)
lv.area(3, 41, 3, 41, 13)
lv.area(39, 44, 48, 50, 14)                   # magazzino ricambi
# --- la nave e la sala
ship = mk.ship(lv, m, CX, TAIL, 6, LOCK_RED)
mk.clamps(m, CX, TAIL)
WINDOWS = [(50, y) for y in range(13, 19)]
# --- porte
lv.door(31, 51, DOOR_H)
lv.door(9, 36, OFFICE_H)
lv.door(9, 35, OFFICE_H); lv.w[35, 9] = AREA + 4; lv.w[34, 9] = AREA + 2
lv.door(15, 40, OFFICE_V)
lv.door(22, 36, OFFICE_H); lv.w[34:36, 22] = AREA + 2
lv.door(42, 35, SPACE_H); lv.w[34, 42] = AREA + 2
lv.door(43, 43, SPACE_H)
lv.door(55, 35, SPACE_H); lv.w[34, 55] = AREA + 2
lv.door(49, 47, DOOR_V)
lv.door(38, 47, DOOR_V)
lv.door(7, 29, DOOR_H); lv.w[30, 7] = AREA + 2
lv.door(56, 30, DOOR_H)
lv.door(56, 22, SECURE_H, LOCK_YELLOW)
lv.door(20, 30, SPACE_H)
lv.door(43, 30, SPACE_H)
lv.door(13, 20, SPACE_V)
lv.door(50, 26, DOOR_V)
mk.hall(lv, m, 14, 6, 49, 29, 11, gate=(27, 36), windows=WINDOWS, signs=[(17, 30), (46, 30), (13, 12), (13, 24), (50, 23), (22, 5), (41, 5)])
# --- container e serbatoi nell'hangar: ripari per lo scontro finale
for x, y, k, h in [(15, 7, 1, 2), (17, 7, 2, 1), (15, 9, 2, 1), (46, 7, 2, 2), (44, 7, 1, 1), (47, 9, 1, 1), (17, 26, 1, 1), (17, 27, 2, 2), (15, 24, 2, 1), (22, 27, 1, 1), (40, 27, 2, 1), (45, 26, 1, 2), (47, 26, 2, 1), (46, 22, 1, 1),
                   (20, 15, 2, 1), (20, 11, 1, 2), (42, 12, 2, 2), (42, 17, 1, 1), (28, 27, 2, 1), (34, 27, 1, 1)]:
    lv.decals += [(x, y, 'fl_deck'), (x + 1, y, 'fl_deck')]
    mk.stack(lv, m, x, y, k, h)
mk.tank(lv, m, 46, 14)
lv.decals += [(x, y, 'fl_deck') for x in (46, 47) for y in (14, 15)]
lv.blocked = m.mark
# --- rivestimenti
lv.skin(2, BULK, {6: BULK2, 9: HAZ})
lv.skin(1, BULK2, {5: BULK})
lv.skin(3, ESIDE)
lv.skin(4, CREW); lv.skin(7, CREW)
lv.skin(8, ENG, {6: BULK2}); lv.skin(14, BULK2)
lv.skin(9, ENG, {5: HAZ})
lv.skin(10, BULK, {5: BULK2})
lv.skin(12, BULK, {5: BRI})
lv.skin(11, BRI)
lv.skin(13, BULK2)
for x in (30, 31, 32, 33):
    lv.wall(x, 60, x, 60, EDOOR)                                   # il montacarichi da cui si arriva
lv.wall(29, 60, 29, 60, ESIGN); lv.wall(34, 60, 34, 60, ESIGN)

P = [(PROGUARD, [(23, 9), (40, 9), (40, 25), (23, 25)], "base"),                       # giro attorno alla nave
     (PROGUARD, [(18, 10), (18, 22)], "base"),
     (RENTACOP, [(44, 10), (44, 24)], "base"),
     (RENTACOP, [(5, 32), (28, 32)], "base"),
     (RENTACOP, [(35, 32), (59, 32)], "base"),
     (RENTACOP, [(31, 36), (31, 48)], "base"),
     (PROGUARD, [(4, 12), (10, 12), (10, 26), (4, 26)], "base"),
     (PROGUARD, [(52, 38), (60, 38), (60, 48), (52, 48)], "base"),
     (RENTACOP, [(37, 38), (47, 38), (47, 41), (37, 41)], "medium"),
     (PROGUARD, [(52, 25), (60, 25), (60, 28), (52, 28)], "medium")]
lv.reserve(*[p[1] for p in P])

lv.put(27, 20, CLAMP); lv.put(35, 20, CLAMP)                       # sotto le ali, accanto alle morse
lv.put(46, 16, PUMP)                                               # davanti al serbatoio H2 FUEL, nell'hangar
lv.put(53, 15, GATECTL)
lv.soft([
    # atrio e posto di controllo
    (28, 52, LOCKER), (35, 52, LOCKER), (28, 58, CLIP), (35, 58, FIRST_AID), (28, 55, PALLET), (35, 55, DRUM),
    (28, 46, DESK), (28, 47, SWIVEL), (26, 44, LOCKER), (26, 50, LOCKER), (37, 44, MONITOR), (36, 44, LOCKER), (29, 46, TURNSTILE), (34, 46, TURNSTILE), (26, 47, MONITOR), (35, 50, CLIP), (37, 50, WATER),
    # corridoio
    (4, 31, PIPES), (4, 33, PIPES), (14, 33, DRUM), (26, 33, PIPES), (37, 33, PIPES), (47, 33, DRUM), (48, 33, DRUM), (60, 33, LOCKER), (60, 31, FIRST_AID), (19, 33, CLIP),
    # spogliatoio
    (4, 37, LOCKER), (5, 37, LOCKER), (6, 37, LOCKER), (7, 37, LOCKER), (12, 37, LOCKER), (13, 37, LOCKER), (8, 41, METRO_BENCH), (10, 41, METRO_BENCH), (8, 44, METRO_BENCH), (10, 44, METRO_BENCH), (4, 47, LOCKER), (5, 47, LOCKER), (6, 47, LOCKER), (13, 47, LOCKER), (14, 47, LOCKER), (14, 44, FIRST_AID), (4, 44, CHICKEN),
    # caserma: cuccette, tavolo
    (16, 37, BUNK), (18, 37, BUNK), (20, 37, BUNK), (24, 37, BUNK), (26, 37, BUNK), (16, 42, BUNK), (20, 42, BUNK), (22, 42, BUNK), (24, 42, BUNK), (26, 42, LOCKER), (27, 42, LOCKER), (27, 39, DINING), (26, 39, SWIVEL), (27, 40, SWIVEL),
    (16, 45, LOCKER), (16, 46, LOCKER), (16, 47, LOCKER), (23, 45, LOCKER), (23, 46, LOCKER), (17, 52, DRUM), (22, 52, DESK), (21, 52, SWIVEL), (23, 52, YELLOW_KEY), (23, 49, BIG_CLIP), (16, 50, HAM), (18, 52, MONEY),
    # officina: motori smontati, gru
    (39, 40, THRUSTER), (42, 40, THRUSTER), (45, 40, THRUSTER), (39, 39, HOOK), (45, 39, HOOK), (36, 36, PIPES), (38, 36, DESK), (48, 36, LOCKER), (47, 36, LOCKER), (36, 42, DRUM), (48, 42, PALLET), (45, 36, CLIP), (40, 42, FIRST_AID),
    (39, 44, PALLET), (41, 44, PALLET), (46, 44, PALLET), (48, 44, NET), (39, 50, DRUM), (40, 50, DRUM), (44, 50, FORKLIFT), (48, 50, PALLET), (42, 48, PALLET), (46, 48, NET), (47, 50, BIG_CLIP), (45, 46, MONEY),
    # deposito carburante
    (54, 40, REACTOR), (56, 40, REACTOR), (58, 40, REACTOR), (54, 44, REACTOR), (50, 36, PIPES), (52, 36, PIPES), (58, 36, PIPES), (60, 36, PIPES), (61, 40, PIPES), (61, 44, PIPES), (50, 42, PIPES), (50, 50, DRUM), (51, 50, DRUM), (53, 50, DRUM), (57, 50, PIPES), (61, 50, DRUM), (61, 42, FIRST_AID), (55, 50, BIG_CLIP), (61, 47, CLIP), (57, 44, GOLD), (57, 46, LOOT),
    # magazzino
    (4, 15, NET), (6, 15, PALLET), (8, 15, NET), (6, 18, PALLET), (8, 18, PALLET), (4, 18, DRUM), (6, 21, NET), (8, 21, NET), (4, 21, PALLET), (6, 24, PALLET), (8, 24, DRUM), (12, 10, FORKLIFT), (2, 10, NET), (7, 13, HOOK), (7, 20, HOOK), (12, 16, PALLET), (12, 24, NET), (2, 20, DRUM), (2, 14, CLIP), (12, 27, FIRST_AID), (2, 26, CLIP),
    # sala controllo
    (51, 11, MONITOR), (53, 10, MONITOR), (55, 10, MONITOR), (57, 10, MONITOR), (59, 10, MONITOR), (52, 13, CONSOLE), (52, 17, CONSOLE), (54, 13, SWIVEL), (54, 17, SWIVEL), (57, 14, DESK), (57, 15, SWIVEL), (57, 18, DESK), (58, 18, SWIVEL), (61, 11, LOCKER), (61, 12, LOCKER), (61, 16, RED_KEY), (61, 20, LOCKER), (51, 21, FIRST_AID), (61, 14, BIG_CLIP), (52, 21, GOLD),
    # posto di guardia
    (51, 23, LOCKER), (52, 23, LOCKER), (61, 23, MONITOR), (59, 23, DESK), (59, 24, SWIVEL), (61, 29, LOCKER), (54, 23, CLIP), (51, 29, CHICKEN),
    # hangar
    (14, 6, FIRST_AID), (49, 6, BIG_CLIP), (14, 29, CLIP), (49, 29, FIRST_AID), (49, 20, FORKLIFT), (14, 16, PALLET), (14, 21, DRUM), (14, 22, DRUM), (24, 28, PALLET), (38, 28, NET), (48, 12, DRUM), (25, 28, CLIP), (37, 28, CLIP), (14, 13, CLIP), (49, 11, LOOT),
    # nella nave
    (30, 16, FIRST_AID), (32, 21, BIG_CLIP), (30, 21, CLIP), (30, 13, CLIP),
    # topi nel condotto
    (2, 33, RAT), (2, 37, RAT), (2, 40, RAT),
])
start_pos(lv, (31, 58), N, INDEX)
ST = [(31, 58, 9)]
R_, G_, W_ = (lambda k, l="base": patrols.stand_code(RENTACOP, k, l)), (lambda k, l="base": patrols.stand_code(PROGUARD, k, l)), (lambda k, l="base": patrols.stand_code(SWAT, k, l))
lv.scatter(5, [G_(S), G_(W), G_(E), R_(N), R_(W), W_(S), W_(N, "medium"), W_(E, "medium"), W_(W, "hard"), G_(N, "hard"), DRONE_M], rng, ST, 5)
lv.scatter(1, [R_(S), G_(S), R_(W, "medium")], rng, ST, 3)
lv.scatter(2, [G_(E), R_(W), G_(W, "medium")], rng, ST, 6)
lv.scatter(4, [R_(E), R_(N)], rng, ST, 3)
lv.scatter(7, [G_(S), R_(E), G_(W), R_(N, "medium"), G_(E, "medium")], rng, ST, 3)
lv.scatter(8, [R_(S), G_(W)], rng, ST, 3)
lv.scatter(14, [R_(N), DOG], rng, ST, 3)
lv.scatter(9, [G_(W), G_(N), R_(S), W_(W, "medium")], rng, ST, 3)
lv.scatter(10, [G_(S), R_(E), DOG, R_(N, "medium")], rng, ST, 3)
lv.scatter(11, [G_(W), G_(S), W_(S), W_(W, "hard")], rng, ST, 3)
lv.scatter(12, [G_(W), R_(S)], rng, ST, 3)
for kind, route, level in P:
    lv.patrol(kind, route, level)

lv.secrets(INDEX, [[BURST_RIFLE, GOLD, BIG_CLIP], [LOOT, FIRST_AID, BIG_CLIP]], (31, 58), only=[1, 2, 7, 8, 9, 10, 14])
lv.colors((26, 30, 38), (52, 56, 64))
lv.paint([5, 6], "deck")
lv.paint([9, 13], "grating", "deckceil")
lv.paint([1, 2, 3, 8, 10, 11, 12, 14], "deck", "deckceil")
lv.paint([4, 7], "platform", "plaster")
lv.under_doors("deck", "deckceil")
lv.verify({'gialla': (23, 52), 'rossa': (61, 16), 'portellone': (53, 15), 'morsa ovest': (27, 20), 'morsa est': (35, 20), 'pompa': (46, 16), 'cabina': ship['helm']}, 'hangar 13')
lv.save(INDEX, BULK)
m.save(INDEX)
write_lines(INDEX, "dark", ["13"])
