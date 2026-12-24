"""Patrolling enemies for the mod maps.

The engine (SpawnPatrol/SelectPathDir) makes "patrol" guards walk in a
straight line and turns them on the arrows of the object plane (ICONARROWS = 90 + 8-way direction:
0=E 1=NE 2=N 3=NW 4=W 5=SW 6=S 7=SE). A patrol is a closed loop of aligned points:
on every corner we place the arrow towards the next one.
"""

AREA = 108
AMBUSH = 106

# base codes standing / patrolling and difficulty increments'
# Scientists are en_gen_scientist in the engine (3d_game.cpp, cases 116..123): it creates them
# with FL_FRIENDLY and, one time out of two, FL_INFORMANT (an informant talks and may betray).
STAND = {"rentacop": 108, "proguard": 126, "swat": 216, "scientist": 116}
PATROL = {"rentacop": 112, "proguard": 130, "swat": 220, "scientist": 120}
MEDIUM = {"rentacop": 36, "proguard": 36, "swat": 18, "scientist": 36}
HARD = {"rentacop": 72, "proguard": 72, "swat": 36, "scientist": 72}
KIND_BY_CODE = {108: "rentacop", 126: "proguard", 216: "swat", 116: "scientist"}

# enemy directions in the engine: dir4 << 1 = dirtype (0=E 1=N 2=W 3=S)
N, E, S, W = 0, 1, 2, 3          # convention of the generators (same as the player)
ENEMY_DIR = {N: 1, E: 0, S: 3, W: 2}


def stand_code(kind_code, d, level="base"):
    kind = KIND_BY_CODE[kind_code]
    extra = MEDIUM[kind] if level == "medium" else HARD[kind] if level == "hard" else 0
    return STAND[kind] + ENEMY_DIR[d] + extra


def _step_dir(a, b):
    (x0, y0), (x1, y1) = a, b
    assert (x0 == x1) != (y0 == y1), f"stretch not aligned {a}->{b}"
    if x1 > x0:
        return (1, 0), 0, 0       # step, arrow (8-way), engine dir4
    if x1 < x0:
        return (-1, 0), 4, 2
    if y1 < y0:
        return (0, -1), 2, 1
    return (0, 1), 6, 3


def add_patrol(w, o, kind_code, route, level="base", walkable=None):
    """route: list of corners (x, y) of a closed loop; the enemy starts from the first."""
    kind = KIND_BY_CODE[kind_code]
    extra = MEDIUM[kind] if level == "medium" else HARD[kind] if level == "hard" else 0
    n = len(route)
    assert n >= 2
    for i in range(n):
        a, b = route[i], route[(i + 1) % n]
        (sx, sy), arrow, d4 = _step_dir(a, b)
        x, y = a
        while (x, y) != b:
            v = int(w[y, x])
            ok = v >= AREA or v == AMBUSH or (88 <= v <= 105) or (walkable and walkable(x, y))
            assert ok, f"patrol through a wall at {x},{y}"
            ov = int(o[y, x])
            if (x, y) not in route:
                assert ov == 0 or (ov >> 8) != 0 or 90 <= ov <= 97 or ov in (49, 52, 54, 55, 56, 63, 65, 67, 85, 86, 87), \
                    f"patrol blocked by an object {ov} a {x},{y}"
            x += sx
            y += sy
        x, y = a
        assert int(w[y, x]) >= AREA, f"patrol corner not on a floor at {x},{y}"
        assert int(o[y, x]) == 0 or 90 <= int(o[y, x]) <= 97, f"corner taken at {x},{y}"
        o[y, x] = 90 + arrow
    # the enemy starts from the tile after the first corner, towards the second
    (sx, sy), _, d4 = _step_dir(route[0], route[1])
    sx0, sy0 = route[0][0] + sx, route[0][1] + sy
    assert (sx0, sy0) != tuple(route[1]), "first stretch too short"
    assert int(o[sy0, sx0]) == 0, f"patrol start taken at {sx0},{sy0}"
    o[sy0, sx0] = PATROL[kind] + d4 + extra
