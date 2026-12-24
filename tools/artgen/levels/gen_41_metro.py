"""Missione 3, piano 0: stazione metro abbandonata (indice 41).

Blake arriva con la capsula di salvataggio schiantata nel tunnel ovest.
Uscita: ascensore di servizio a ovest, in fondo alla banchina, dietro la porta
che richiede la chiave rossa.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from levelkit import *  # noqa: F401,F403,E402

init(sys.argv[1], sys.argv[2])

INDEX = 41
STONE, STONE2, METAL = 7, 8, 22

lv = Level(STONE)

# --- stanze (area = numero della stanza)
lv.area(2, 30, 56, 33, 1)          # tunnel dei binari
lv.area(10, 25, 40, 29, 2)         # banchina
for x in (14, 20, 26, 32, 38):     # pilastri della banchina
    lv.wall(x, 27, x, 27, STONE2)
lv.wall(22, 31, 34, 32, METAL)     # vagone abbandonato in mezzo al tunnel
lv.area(18, 12, 32, 20, 3)         # atrio della biglietteria
lv.area(25, 22, 25, 24, 2)         # scala dalla banchina all'atrio
lv.door(25, 21, DOOR_H)
lv.area(8, 12, 15, 17, 4)          # sala di controllo
lv.area(17, 14, 17, 14, 3)
lv.door(16, 14, DOOR_V)
lv.area(11, 18, 11, 23, 6)         # cunicolo di servizio (via stealth verso la sala di controllo)
lv.door(11, 24, OFFICE_H)
lv.area(55, 34, 55, 37, 5)         # passaggio verso l'anticamera, chiuso con la chiave gialla
lv.door(55, 35, SECURE_H, lock=LOCK_YELLOW)  # chiave gialla: apre solo l'anticamera
lv.area(51, 38, 60, 48, 5)         # anticamera separata (ora senza ascensore: vedi Dubbi)

# --- uscita: ascensore di servizio in fondo alla banchina (ovest)
# La posizione non e' libera. AlignPlayerInElevator (3d_main.cpp) cerca l'ascensore di
# arrivo sulla riga con cui il giocatore ha lasciato il piano e, se in quella riga non
# trova la casella davanti alla porta, usa le coordinate esatte di partenza: quindi solo
# la stessa posizione porta nella cabina. L'ascensore va copiato dal piano 1 della
# Missione 3 (livello 31) e messo dove sta li':
#   porta dell'ascensore (11,29), casella davanti alla porta / soglia (12,29),
#   cabina x 9..10, y 28..30. Il giocatore parte da (12,29) e arriva in (12,29).
lv.elevator(8, 27, 0, source=31, origin=(8, 27), size=5, hall=(4, 2))
lv.wall(13, 27, 13, 28, STONE)     # stipiti della porta rossa davanti all'ascensore
lv.wall(13, 30, 13, 31, STONE)
lv.door(13, 29, SECURE_V, lock=LOCK_RED)
lv.colors((40, 38, 36), (55, 50, 45))  # soffitto e pavimento scuri

# --- texture della stazione (gen_level_textures.py, solo per questo piano)
TILE, TILE_SIGN, POSTER = 62, 56, 59
TRAIN_SIDE, TRAIN_WIN, TRAIN_DOOR, TRAIN_NOSE = 46, 48, 50, 52
for x in range(22, 35):                     # treno fermo: motrici in testa e in coda, porte e finestrini
    c = TRAIN_NOSE if x in (22, 34) else TRAIN_DOOR if x in (25, 28, 31) else TRAIN_WIN if x % 2 else TRAIN_SIDE
    lv.wall(x, 31, x, 32, c)
lv.skin(3, TILE, {7: POSTER}, only=(STONE, STONE2))        # atrio della biglietteria
lv.skin(2, TILE, {6: TILE_SIGN, 9: POSTER}, only=(STONE,))  # banchina

# --- pavimenti: massicciata e binari nel tunnel, banchina con la striscia gialla
lv.floor(2, 31, 56, 32, "fl_rails")
lv.floor(2, 30, 56, 30, "fl_ballast")
lv.floor(2, 33, 56, 33, "fl_ballast")
lv.floor(13, 29, 40, 29, "fl_platform_edge")
lv.paint([2, 3], "platform")
lv.decals += [(x, y, n) for x, y, n in [               # pozzanghere (sopra al pavimento)
    (5, 32, "metro_water"), (10, 30, "puddle2"), (15, 33, "puddle3"), (20, 30, "metro_water"), (38, 33, "puddle2"), (41, 31, "metro_water"),
    (45, 32, "puddle3"), (46, 32, "puddle2"), (50, 30, "metro_water"), (53, 33, "puddle3"), (17, 27, "puddle2"), (24, 26, "metro_water"),
    (30, 28, "puddle3"), (37, 26, "metro_water"), (11, 20, "puddle2"), (11, 22, "puddle3"), (57, 42, "puddle2")]]

# --- oggetti
for x, y, code in [
    # arredi della stazione
    (16, 25, METRO_BENCH), (22, 25, METRO_BENCH), (28, 25, METRO_BENCH), (34, 25, METRO_BENCH),
    (18, 26, CLOCK), (36, 27, CLOCK), (24, 28, CLOCK),
    (13, 33, SIGNAL_R), (42, 30, SIGNAL_R), (48, 33, SIGNAL_G), (56, 30, SIGNAL_R),
    (40, 26, DRUM), (40, 28, RUBBLE), (43, 33, RUBBLE), (7, 30, RUBBLE), (52, 31, RUBBLE), (2, 30, DRUM), (47, 30, DRUM),
    # atrio: biglietterie, tornelli davanti alla scala, panche
    (19, 12, TICKETS), (21, 12, TICKETS), (23, 12, TICKETS), (32, 14, TICKETS), (32, 16, TICKETS),
    (24, 19, TURNSTILE), (27, 19, TURNSTILE), (18, 17, METRO_BENCH), (18, 20, DRUM), (30, 20, METRO_BENCH), (32, 12, RUBBLE), (25, 12, CLOCK),
    # sala di controllo e anticamera di servizio
    (8, 14, DESK), (15, 12, LOCKER), (10, 17, LOCKER), (12, 17, SWIVEL),
    (51, 38, LOCKER), (51, 40, LOCKER), (60, 38, LOCKER), (60, 40, DESK), (60, 43, DESK), (60, 47, PALLET), (51, 48, DRUM), (53, 48, PALLET), (56, 48, LOCKER), (54, 38, SWIVEL),
    # topi nel buio
    (6, 31, RAT), (7, 32, RAT), (12, 33, RAT), (18, 33, RAT), (37, 31, RAT), (44, 31, RAT), (46, 33, RAT), (51, 32, RAT), (19, 27, RAT), (33, 28, RAT), (39, 27, RAT), (11, 19, RAT), (11, 21, RAT),
    (5, 30, CRATE1), (5, 33, CRATE2), (7, 33, CRATE3), (4, 30, RUBBLE), (6, 33, RUBBLE),   # rottami della capsula
    (4, 32, FIRST_AID), (6, 32, CLIP),
    (30, 26, CLIP),
    (9, 13, YELLOW_KEY),                                  # chiave gialla nella sala di controllo: apre l'anticamera
    # sala di controllo (area 4): monitor sui muri e sulle scrivanie (sprite 956, codice 656).
    # Caselle libere da guardie, ronde e chiave: gli angoli della sala e la fila di scrivanie.
    (8, 12, MONITOR), (8, 17, MONITOR), (15, 17, MONITOR),
    (11, 13, MONITOR), (12, 13, MONITOR), (13, 13, MONITOR),
    (28, 14, WATER), (31, 20, MONEY),
    (59, 47, BIG_CLIP),
    (59, 45, RED_KEY),                                    # chiave rossa nell'anticamera, tra le guardie
]:
    lv.put(x, y, code)

# --- guardie ferme: 25 in tutto, distribuite su tutta la stazione
# tunnel dei binari (area 1). La capsula del giocatore e' a (3,31) e la soglia
# dell'ascensore a (12,29): nessuna guardia a meno di 4 caselle da quei due punti.
lv.enemy(16, 31, RENTACOP, E)              # tunnel ovest, fra la capsula e il vagone
lv.enemy(17, 32, PROGUARD, E)              # tunnel ovest, seconda linea
lv.enemy(55, 31, RENTACOP, W)              # fondo est del tunnel
lv.enemy(56, 32, PROGUARD, W, "medium")    # fondo est del tunnel, difficolta' media
# banchina (area 2)
lv.enemy(18, 28, RENTACOP, N)              # banchina ovest, fra i pilastri
lv.enemy(23, 28, RENTACOP, S)              # banchina, centro
lv.enemy(29, 28, PROGUARD, N, "medium")    # banchina, davanti alla scala
lv.enemy(36, 26, PROGUARD, W)              # fondo della banchina (gia' presente)
lv.enemy(37, 28, RENTACOP, W)              # banchina est
# atrio della biglietteria (area 3)
lv.enemy(20, 14, RENTACOP, E)              # atrio, lato ovest
lv.enemy(22, 15, RENTACOP, S)              # atrio, verso la banchina
lv.enemy(28, 12, PROGUARD, S)              # atrio, fondo nord
lv.enemy(29, 16, RENTACOP, W)              # atrio della biglietteria (gia' presente)
lv.enemy(30, 18, PROGUARD, W, "medium")    # atrio, angolo est
# sala di controllo (area 4)
lv.enemy(11, 14, PROGUARD, S)              # sala di controllo, davanti ai quadri
lv.enemy(12, 15, RENTACOP, E)              # sala di controllo, guarda la porta (gia' presente)
lv.enemy(13, 17, RENTACOP, E)              # sala di controllo, angolo sud
# i tre scienziati della sala: in questa stanza sono tutti traditori (regola nel motore,
# bstone_mod.cpp -> scientist_info), ti sembrano alleati e poi fanno scattare l'allarme.
# Caselle libere da guardie, monitor e ronde (le ronde girano su x=10, x=14, y=12 e y=16).
lv.enemy(12, 14, SCIENTIST, N)             # davanti alla fila di monitor
lv.enemy(9, 16, SCIENTIST, E)              # lato ovest, verso la chiave gialla
lv.enemy(13, 15, SCIENTIST, W)             # angolo sud-est della sala
# anticamera dell'uscita (area 5): la zona piu' difesa, con i due SWAT
lv.enemy(55, 38, RENTACOP, S)              # imbocco del passaggio, lato anticamera
lv.enemy(53, 40, SWAT, S, "hard")          # anticamera dell'uscita (gia' presente)
lv.enemy(59, 41, RENTACOP, W)              # anticamera, parete est
lv.enemy(54, 42, PROGUARD, W, "medium")    # anticamera, centro
lv.enemy(58, 43, PROGUARD, W, "medium")    # anticamera dell'uscita (gia' presente)
lv.enemy(55, 43, SWAT, S, "hard")          # anticamera, seconda sentinella
lv.enemy(51, 45, PROGUARD, N, "medium")    # anticamera, angolo sud-ovest
lv.enemy(57, 47, RENTACOP, E)              # anticamera, fondo sud

# --- ronde (sempre dopo tutti gli altri oggetti)
# 13 ronde in tutto. Nessuna passa sopra l'ascensore di arrivo (blocco x 8..12, y 27..31)
# ne' sopra la soglia (12,29). Gli anelli nuovi hanno quattro angoli.
lv.patrol(RENTACOP, [(12, 25), (39, 25)])                              # avanti e indietro sulla banchina
lv.patrol(RENTACOP, [(19, 19), (31, 19), (31, 13), (19, 13)])          # giro dell'atrio
lv.patrol(RENTACOP, [(36, 30), (54, 30), (54, 33), (36, 33)], "medium")  # tunnel est, oltre il vagone
# banchina: tre anelli fra i pilastri
lv.patrol(RENTACOP, [(15, 26), (19, 26), (19, 29), (15, 29)])
lv.patrol(RENTACOP, [(21, 26), (25, 26), (25, 29), (21, 29)])
lv.patrol(PROGUARD, [(33, 26), (35, 26), (35, 29), (33, 29)], "medium")
# atrio della biglietteria
lv.patrol(RENTACOP, [(21, 13), (24, 13), (24, 16), (21, 16)])
lv.patrol(RENTACOP, [(22, 18), (26, 18), (26, 20), (22, 20)])
# sala di controllo (area 4)
lv.patrol(RENTACOP, [(10, 12), (14, 12), (14, 16), (10, 16)])
# tunnel dei binari: un anello a ovest e il giro completo del vagone abbandonato
lv.patrol(RENTACOP, [(14, 30), (20, 30), (20, 33), (14, 33)])
lv.patrol(RENTACOP, [(21, 30), (35, 30), (35, 33), (21, 33)], "medium")
# anticamera dell'uscita: due anelli, uno per lato
lv.patrol(RENTACOP, [(52, 39), (57, 39), (57, 46), (52, 46)])
lv.patrol(PROGUARD, [(53, 41), (56, 41), (56, 44), (53, 44)], "medium")

# --- giocatore: accanto alla capsula, guarda a est lungo il tunnel
start_pos(lv, (3, 31), E, INDEX)
lv.secrets(INDEX, [[DOSSIER, BIG_CLIP, FIRST_AID], [GOLD, LOOT, BIG_CLIP]], (3, 31))
lv.verify({'sala di controllo': (9, 13), 'anticamera': (59, 45), 'ascensore': (11, 29)}, 'metro 41')
lv.save(INDEX, STONE)

# --- zone buie: tunnel (1), banchina (2), cunicolo (6)
write_lines(INDEX, "dark", ["1 2 6"])
