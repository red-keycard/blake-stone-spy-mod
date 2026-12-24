"""Mission 4, floor 0: freight yard (index 56).

From the underground Blake reaches the yard: loading area, corridor between the
containers, warehouse with the crates, anteroom/port office.
Exit: service elevator in the central corridor, to floor 1 of Mission 4.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from levelkit import *  # noqa: F401,F403,E402

init(sys.argv[1], sys.argv[2])

INDEX = 56

# --- wall codes (names taken from the existing generators)
INDUS, INDUS2, DANGER = 46, 48, 33          # gen_levels.py (industrial walls / stripes)
METAL = 22                                  # gen_map.py (container sheet metal)
ROCK = 7                                     # underground rock (only where needed)
FILL = INDUS                                 # default fill: industrial wall

# --- port objects (codes already in the project)
CRATE_BREAK_A, CRATE_BREAK_B, CRATE_BREAK_C = 432, 433, 434  # breakable crates (MAPS.md)
BIN, DUMPSTER = 607, 611                    # litter bin, dumpster (bstone_mod.cpp: sprite 600+n)
LAMP_POST = 604                             # lamp post (gen_map.py)

lv = Level(FILL)

# --- loading area (start, area 1)
lv.area(2, 24, 20, 40, 1)
# --- corridor between the containers (area 2), goes on to the warehouse
lv.area(21, 22, 45, 34, 2)
# --- warehouse with the crates (area 3)
lv.area(46, 16, 58, 34, 3)
# --- passage from the warehouse to the anteroom (area 3)
lv.area(54, 35, 56, 37, 3)
# --- anteroom / port office (area 4)
lv.area(51, 38, 60, 48, 4)

# --- underground rock: only the west wall of the loading area
lv.wall(1, 23, 1, 41, ROCK)


def container(x0, y0, levels, code=METAL):
    """Container 3 tiles wide x 2 high per level, stacked `levels` times."""
    for i in range(levels):
        lv.wall(x0, y0 + 2 * i, x0 + 2, y0 + 2 * i + 1, code)


# --- containers of the loading area (leaves the start zone free)
container(17, 25, 2)
container(2, 36, 2, INDUS2)                 # a slightly different container, towards the rock

# --- corridor containers: two rows to the north and south, central corridor free (y 26..28)
container(22, 22, 2)
container(37, 22, 2, DANGER)               # this one with the hazard stripes
container(22, 30, 2, INDUS2)
container(37, 30, 2)

# --- warehouse containers: two columns with a central lane (x 50..54)
container(47, 17, 2)
container(47, 24, 2, INDUS2)
container(55, 17, 3)
container(55, 26, 2)

# --- exit: service elevator copied from floor 1 of Mission 4 (level 46)
# The position is not free. AlignPlayerInElevator (3d_main.cpp) uses the coordinates
# where the player left the floor: only the same position leads into the cabin.
# In level 46 the elevator is placed like this:
#   door (33,31), tile in front of the door / threshold (34,31), cabin x 31..32, y 30..32.
# The corridor stays open to the north (y 22..25) and south (y 34) of the block.
lv.elevator(30, 29, 0, source=46, origin=(30, 29), size=5, hall=(4, 2))
lv.colors((30, 34, 40), (60, 56, 50))   # dark ceiling, concrete floor

# --- floor: concrete, with the yellow stripes of the forklift lanes
lv.floor(21, 27, 29, 27, "fl_hull_line")
lv.floor(46, 32, 57, 32, "fl_hull_line")
lv.paint([1, 2, 3, 4], "platform")
lv.decals += [(8, 31, "puddle2"), (13, 38, "metro_water"), (16, 33, "puddle3"), (28, 33, "puddle2"), (40, 28, "metro_water"), (53, 25, "puddle3")]

# --- port objects
for x, y, code in [
    # forklifts: one parked, two working between the lanes
    (19, 39, FORKLIFT), (5, 26, FORK_E), (47, 22, FORK_E),
    (20, 37, PALLET), (2, 34, PALLET), (15, 40, PALLET), (20, 24, PALLET), (46, 34, PALLET), (58, 16, PALLET), (46, 16, PALLET), (58, 30, PALLET),
    (10, 28, HOOK), (28, 27, HOOK), (42, 27, HOOK), (52, 22, HOOK), (52, 30, HOOK),
    (2, 28, DRUM), (3, 28, DRUM), (45, 22, DRUM), (45, 34, DRUM), (30, 34, DRUM),
    # port office
    (60, 39, DESK), (60, 41, LOCKER), (60, 43, LOCKER), (59, 39, SWIVEL), (51, 48, DESK), (52, 48, SWIVEL), (60, 48, LOCKER), (51, 42, METRO_BENCH), (56, 38, CLOCK),
    (36, 34, RAT), (18, 40, RAT), (57, 34, RAT), (23, 28, RAT),
    # yard
    (6, 30, CRATE1), (7, 33, CRATE2), (11, 32, CRATE3),
    (10, 36, CRATE_BREAK_A), (14, 29, CRATE_BREAK_B),
    (5, 28, BIN), (15, 32, DUMPSTER), (4, 32, FIRST_AID), (12, 40, WATER),
    (8, 35, CRATE1), (13, 26, CLIP),
    (4, 24, LAMP_POST), (18, 34, LAMP_POST), (7, 40, CONE), (9, 40, CONE), (16, 24, BARRIER),
    # corridor (crates next to the containers, off the patrol routes)
    (27, 23, CRATE1), (31, 25, CRATE2), (30, 22, CRATE_BREAK_C), (34, 23, BIN),
    (40, 32, MONEY), (26, 25, CRATE3),
    # store
    (52, 19, CRATE_BREAK_A), (53, 20, CRATE_BREAK_B), (52, 28, CRATE_BREAK_C),
    (51, 16, CRATE1), (52, 33, BIN), (50, 20, RED_KEY), (57, 32, BIG_CLIP),
    (48, 21, CRATE2),
    # anteroom / office
    (55, 40, CRATE1), (54, 44, CRATE3), (58, 46, WATER),
]:
    lv.put(x, y, code)

# --- idle guards (30 RENTACOP/PROGUARD + 2 SWAT in front of the elevator)
# loading area
lv.enemy(9, 26, RENTACOP, E)
lv.enemy(12, 25, PROGUARD, W)
lv.enemy(9, 30, RENTACOP, E)
lv.enemy(13, 34, PROGUARD, N, "medium")
lv.enemy(16, 37, RENTACOP, N)
lv.enemy(8, 38, PROGUARD, E, "medium")
# corridor between the containers
lv.enemy(21, 23, RENTACOP, E)
lv.enemy(26, 22, PROGUARD, S)
lv.enemy(33, 22, RENTACOP, S)
lv.enemy(44, 23, PROGUARD, W, "medium")
lv.enemy(44, 31, RENTACOP, W)
lv.enemy(35, 33, PROGUARD, N, "medium")
lv.enemy(21, 34, RENTACOP, E)
lv.enemy(41, 34, PROGUARD, W)
lv.enemy(28, 24, RENTACOP, E, "hard")
# store
lv.enemy(50, 18, RENTACOP, E)
lv.enemy(52, 17, PROGUARD, S, "medium")
lv.enemy(54, 24, RENTACOP, W)
lv.enemy(50, 29, PROGUARD, N, "medium")
lv.enemy(52, 32, RENTACOP, N)
lv.enemy(46, 20, PROGUARD, E)
lv.enemy(58, 20, RENTACOP, W)
lv.enemy(58, 33, PROGUARD, W, "hard")
lv.enemy(50, 25, RENTACOP, E)
lv.enemy(47, 31, PROGUARD, N, "medium")
# anteroom / port office
lv.enemy(53, 40, RENTACOP, E)
lv.enemy(56, 42, PROGUARD, S, "medium")
lv.enemy(58, 45, RENTACOP, W)
lv.enemy(53, 46, PROGUARD, N, "medium")
lv.enemy(57, 38, RENTACOP, S)
# SWAT in front of the elevator (the exit is the best defended part)
lv.enemy(35, 25, SWAT, S, "hard")
lv.enemy(36, 33, SWAT, N, "hard")

# --- patrols (always after all other objects), closed loop between the containers
lv.patrol(RENTACOP, [(25, 26), (36, 26), (36, 28), (25, 28)])          # central lane of the corridor
lv.patrol(PROGUARD, [(25, 30), (29, 30), (29, 33), (25, 33)], "medium")  # loop to the west of the elevator

# --- player: on the loading area, facing east towards the corridor
start_pos(lv, (3, 31), E, INDEX)
lv.secrets(INDEX, [[DOSSIER, BIG_CLIP, FIRST_AID], [GOLD, LOOT, BIG_CLIP]], (3, 31))
lv.verify({'elevator': (33, 31), 'port office': (56, 44)}, 'freight 56')
lv.save(INDEX, FILL)
