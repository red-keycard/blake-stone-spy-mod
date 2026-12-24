"""Mission 3, floor 0: abandoned metro station (index 41).

Blake arrives in the escape capsule that crashed in the west tunnel.
Exit: service elevator to the west, at the end of the platform, behind the door
that needs the red key.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from levelkit import *  # noqa: F401,F403,E402

init(sys.argv[1], sys.argv[2])

INDEX = 41
STONE, STONE2, METAL = 7, 8, 22

lv = Level(STONE)

# --- rooms (area = room number)
lv.area(2, 30, 56, 33, 1)          # railway tunnel
lv.area(10, 25, 40, 29, 2)         # platform
for x in (14, 20, 26, 32, 38):     # platform pillars
    lv.wall(x, 27, x, 27, STONE2)
lv.wall(22, 31, 34, 32, METAL)     # abandoned carriage in the middle of the tunnel
lv.area(18, 12, 32, 20, 3)         # ticket hall
lv.area(25, 22, 25, 24, 2)         # stairs from the platform to the hall
lv.door(25, 21, DOOR_H)
lv.area(8, 12, 15, 17, 4)          # control room
lv.area(17, 14, 17, 14, 3)
lv.door(16, 14, DOOR_V)
lv.area(11, 18, 11, 23, 6)         # service tunnel (stealth way to the control room)
lv.door(11, 24, OFFICE_H)
lv.area(55, 34, 55, 37, 5)         # passage to the anteroom, closed with the yellow key
lv.door(55, 35, SECURE_H, lock=LOCK_YELLOW)  # yellow key: opens only the anteroom
lv.area(51, 38, 60, 48, 5)         # separate anteroom (now without elevator)

# --- exit: service elevator at the end of the platform (west)
# The position is not free. AlignPlayerInElevator (3d_main.cpp) looks for the arrival
# elevator on the row where the player left the floor and, if that row does not
# contain the tile in front of the door, uses the exact starting coordinates: so only
# the same position leads into the cabin. The elevator must be copied from floor 1 of
# Mission 3 (level 31) and placed where it is there:
#   elevator door (11,29), tile in front of the door / threshold (12,29),
#   cabin x 9..10, y 28..30. The player leaves from (12,29) and arrives at (12,29).
lv.elevator(8, 27, 0, source=31, origin=(8, 27), size=5, hall=(4, 2))
lv.wall(13, 27, 13, 28, STONE)     # jambs of the red door in front of the elevator
lv.wall(13, 30, 13, 31, STONE)
lv.door(13, 29, SECURE_V, lock=LOCK_RED)
lv.colors((40, 38, 36), (55, 50, 45))  # dark ceiling and floor

# --- station textures (gen_level_textures.py, for this floor only)
TILE, TILE_SIGN, POSTER = 62, 56, 59
TRAIN_SIDE, TRAIN_WIN, TRAIN_DOOR, TRAIN_NOSE = 46, 48, 50, 52
for x in range(22, 35):                     # standing train: engines at both ends, doors and windows
    c = TRAIN_NOSE if x in (22, 34) else TRAIN_DOOR if x in (25, 28, 31) else TRAIN_WIN if x % 2 else TRAIN_SIDE
    lv.wall(x, 31, x, 32, c)
lv.skin(3, TILE, {7: POSTER}, only=(STONE, STONE2))        # ticket hall
lv.skin(2, TILE, {6: TILE_SIGN, 9: POSTER}, only=(STONE,))  # platform

# --- floors: ballast and tracks in the tunnel, platform with the yellow strip
lv.floor(2, 31, 56, 32, "fl_rails")
lv.floor(2, 30, 56, 30, "fl_ballast")
lv.floor(2, 33, 56, 33, "fl_ballast")
lv.floor(13, 29, 40, 29, "fl_platform_edge")
lv.paint([2, 3], "platform")
lv.decals += [(x, y, n) for x, y, n in [               # puddles (above the floor)
    (5, 32, "metro_water"), (10, 30, "puddle2"), (15, 33, "puddle3"), (20, 30, "metro_water"), (38, 33, "puddle2"), (41, 31, "metro_water"),
    (45, 32, "puddle3"), (46, 32, "puddle2"), (50, 30, "metro_water"), (53, 33, "puddle3"), (17, 27, "puddle2"), (24, 26, "metro_water"),
    (30, 28, "puddle3"), (37, 26, "metro_water"), (11, 20, "puddle2"), (11, 22, "puddle3"), (57, 42, "puddle2")]]

# --- objects
for x, y, code in [
    # station furniture
    (16, 25, METRO_BENCH), (22, 25, METRO_BENCH), (28, 25, METRO_BENCH), (34, 25, METRO_BENCH),
    (18, 26, CLOCK), (36, 27, CLOCK), (24, 28, CLOCK),
    (13, 33, SIGNAL_R), (42, 30, SIGNAL_R), (48, 33, SIGNAL_G), (56, 30, SIGNAL_R),
    (40, 26, DRUM), (40, 28, RUBBLE), (43, 33, RUBBLE), (7, 30, RUBBLE), (52, 31, RUBBLE), (2, 30, DRUM), (47, 30, DRUM),
    # hall: ticket offices, turnstiles in front of the stairs, benches
    (19, 12, TICKETS), (21, 12, TICKETS), (23, 12, TICKETS), (32, 14, TICKETS), (32, 16, TICKETS),
    (24, 19, TURNSTILE), (27, 19, TURNSTILE), (18, 17, METRO_BENCH), (18, 20, DRUM), (30, 20, METRO_BENCH), (32, 12, RUBBLE), (25, 12, CLOCK),
    # control room and service anteroom
    (8, 14, DESK), (15, 12, LOCKER), (10, 17, LOCKER), (12, 17, SWIVEL),
    (51, 38, LOCKER), (51, 40, LOCKER), (60, 38, LOCKER), (60, 40, DESK), (60, 43, DESK), (60, 47, PALLET), (51, 48, DRUM), (53, 48, PALLET), (56, 48, LOCKER), (54, 38, SWIVEL),
    # rats in the dark
    (6, 31, RAT), (7, 32, RAT), (12, 33, RAT), (18, 33, RAT), (37, 31, RAT), (44, 31, RAT), (46, 33, RAT), (51, 32, RAT), (19, 27, RAT), (33, 28, RAT), (39, 27, RAT), (11, 19, RAT), (11, 21, RAT),
    (5, 30, CRATE1), (5, 33, CRATE2), (7, 33, CRATE3), (4, 30, RUBBLE), (6, 33, RUBBLE),   # capsule wreckage
    (4, 32, FIRST_AID), (6, 32, CLIP),
    (30, 26, CLIP),
    (9, 13, YELLOW_KEY),                                  # yellow key in the control room: opens the anteroom
    # control room (area 4): monitors on the walls and on the desks (sprite 956, code 656).
    # Tiles free of guards, patrols and key: the corners of the room and the row of desks.
    (8, 12, MONITOR), (8, 17, MONITOR), (15, 17, MONITOR),
    (11, 13, MONITOR), (12, 13, MONITOR), (13, 13, MONITOR),
    (28, 14, WATER), (31, 20, MONEY),
    (59, 47, BIG_CLIP),
    (59, 45, RED_KEY),                                    # red key in the anteroom, among the guards
]:
    lv.put(x, y, code)

# --- idle guards: 25 in all, spread over the whole station
# railway tunnel (area 1). The player's capsule is at (3,31) and the elevator
# threshold at (12,29): no guard within 4 tiles of those two points.
lv.enemy(16, 31, RENTACOP, E)              # west tunnel, between the capsule and the carriage
lv.enemy(17, 32, PROGUARD, E)              # west tunnel, second line
lv.enemy(55, 31, RENTACOP, W)              # east end of the tunnel
lv.enemy(56, 32, PROGUARD, W, "medium")    # east end of the tunnel, medium difficulty
# platform (area 2)
lv.enemy(18, 28, RENTACOP, N)              # west platform, between the pillars
lv.enemy(23, 28, RENTACOP, S)              # platform, centre
lv.enemy(29, 28, PROGUARD, N, "medium")    # platform, in front of the stairs
lv.enemy(36, 26, PROGUARD, W)              # end of the platform (already present)
lv.enemy(37, 28, RENTACOP, W)              # east platform
# ticket hall (area 3)
lv.enemy(20, 14, RENTACOP, E)              # hall, west side
lv.enemy(22, 15, RENTACOP, S)              # hall, towards the platform
lv.enemy(28, 12, PROGUARD, S)              # hall, north end
lv.enemy(29, 16, RENTACOP, W)              # ticket hall (already present)
lv.enemy(30, 18, PROGUARD, W, "medium")    # hall, east corner
# control room (area 4)
lv.enemy(11, 14, PROGUARD, S)              # control room, in front of the panels
lv.enemy(12, 15, RENTACOP, E)              # control room, watches the door (already present)
lv.enemy(13, 17, RENTACOP, E)              # control room, south corner
# the three scientists of the room: here they are all traitors (rule in the engine,
# bstone_mod.cpp -> scientist_info), they look like allies and then raise the alarm.
# Tiles free of guards, monitors and patrols (patrols run on x=10, x=14, y=12 and y=16).
lv.enemy(12, 14, SCIENTIST, N)             # in front of the row of monitors
lv.enemy(9, 16, SCIENTIST, E)              # west side, towards the yellow key
lv.enemy(13, 15, SCIENTIST, W)             # south-east corner of the room
# exit anteroom (area 5): the best defended zone, with the two SWAT
lv.enemy(55, 38, RENTACOP, S)              # mouth of the passage, anteroom side
lv.enemy(53, 40, SWAT, S, "hard")          # exit anteroom (already present)
lv.enemy(59, 41, RENTACOP, W)              # anteroom, east wall
lv.enemy(54, 42, PROGUARD, W, "medium")    # anteroom, centre
lv.enemy(58, 43, PROGUARD, W, "medium")    # exit anteroom (already present)
lv.enemy(55, 43, SWAT, S, "hard")          # anteroom, second sentry
lv.enemy(51, 45, PROGUARD, N, "medium")    # anteroom, south-west corner
lv.enemy(57, 47, RENTACOP, E)              # anteroom, south end

# --- patrols (always after all other objects)
# 13 patrols in all. None crosses the arrival elevator (block x 8..12, y 27..31)
# or the threshold (12,29). The new loops have four corners.
lv.patrol(RENTACOP, [(12, 25), (39, 25)])                              # back and forth on the platform
lv.patrol(RENTACOP, [(19, 19), (31, 19), (31, 13), (19, 13)])          # tour of the hall
lv.patrol(RENTACOP, [(36, 30), (54, 30), (54, 33), (36, 33)], "medium")  # east tunnel, beyond the carriage
# platform: three loops between the pillars
lv.patrol(RENTACOP, [(15, 26), (19, 26), (19, 29), (15, 29)])
lv.patrol(RENTACOP, [(21, 26), (25, 26), (25, 29), (21, 29)])
lv.patrol(PROGUARD, [(33, 26), (35, 26), (35, 29), (33, 29)], "medium")
# ticket hall
lv.patrol(RENTACOP, [(21, 13), (24, 13), (24, 16), (21, 16)])
lv.patrol(RENTACOP, [(22, 18), (26, 18), (26, 20), (22, 20)])
# control room (area 4)
lv.patrol(RENTACOP, [(10, 12), (14, 12), (14, 16), (10, 16)])
# railway tunnel: a loop to the west and the full tour of the abandoned carriage
lv.patrol(RENTACOP, [(14, 30), (20, 30), (20, 33), (14, 33)])
lv.patrol(RENTACOP, [(21, 30), (35, 30), (35, 33), (21, 33)], "medium")
# exit anteroom: two loops, one per side
lv.patrol(RENTACOP, [(52, 39), (57, 39), (57, 46), (52, 46)])
lv.patrol(PROGUARD, [(53, 41), (56, 41), (56, 44), (53, 44)], "medium")

# --- player: next to the capsule, facing east along the tunnel
start_pos(lv, (3, 31), E, INDEX)
lv.secrets(INDEX, [[DOSSIER, BIG_CLIP, FIRST_AID], [GOLD, LOOT, BIG_CLIP]], (3, 31))
lv.verify({'control room': (9, 13), 'anteroom': (59, 45), 'elevator': (11, 29)}, 'metro 41')
lv.save(INDEX, STONE)

# --- dark areas: tunnel (1), platform (2), service tunnel (6)
write_lines(INDEX, "dark", ["1 2 6"])
