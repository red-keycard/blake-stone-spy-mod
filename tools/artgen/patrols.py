"""Nemici in ronda per le mappe del mod.

Il motore (SpawnPatrol/SelectPathDir) fa camminare le guardie "patrol" in linea
retta e le fa girare sulle frecce del piano oggetti (ICONARROWS = 90 + direzione a 8 vie:
0=E 1=NE 2=N 3=NO 4=O 5=SO 6=S 7=SE). Una ronda e' un giro chiuso di punti allineati:
su ogni vertice mettiamo la freccia verso il vertice successivo.
"""

AREA = 108
AMBUSH = 106

# codici base in piedi / in ronda e incrementi di difficolta'
# Gli scienziati sono en_gen_scientist del motore (3d_game.cpp, casi 116..123): il motore li crea
# con FL_FRIENDLY e, una volta su due, FL_INFORMANT (chi e' informatore parla e puo' tradire).
STAND = {"rentacop": 108, "proguard": 126, "swat": 216, "scientist": 116}
PATROL = {"rentacop": 112, "proguard": 130, "swat": 220, "scientist": 120}
MEDIUM = {"rentacop": 36, "proguard": 36, "swat": 18, "scientist": 36}
HARD = {"rentacop": 72, "proguard": 72, "swat": 36, "scientist": 72}
KIND_BY_CODE = {108: "rentacop", 126: "proguard", 216: "swat", 116: "scientist"}

# direzioni dei nemici nel motore: dir4 << 1 = dirtype (0=E 1=N 2=O 3=S)
N, E, S, W = 0, 1, 2, 3          # convenzione dei generatori (come il giocatore)
ENEMY_DIR = {N: 1, E: 0, S: 3, W: 2}


def stand_code(kind_code, d, level="base"):
    kind = KIND_BY_CODE[kind_code]
    extra = MEDIUM[kind] if level == "medium" else HARD[kind] if level == "hard" else 0
    return STAND[kind] + ENEMY_DIR[d] + extra


def _step_dir(a, b):
    (x0, y0), (x1, y1) = a, b
    assert (x0 == x1) != (y0 == y1), f"tratto non allineato {a}->{b}"
    if x1 > x0:
        return (1, 0), 0, 0       # passo, freccia (8 vie), dir4 del motore
    if x1 < x0:
        return (-1, 0), 4, 2
    if y1 < y0:
        return (0, -1), 2, 1
    return (0, 1), 6, 3


def add_patrol(w, o, kind_code, route, level="base", walkable=None):
    """route: lista di vertici (x, y) di un giro chiuso; il nemico parte dal primo."""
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
            assert ok, f"ronda attraverso un muro a {x},{y}"
            ov = int(o[y, x])
            if (x, y) not in route:
                assert ov == 0 or (ov >> 8) != 0 or 90 <= ov <= 97 or ov in (49, 52, 54, 55, 56, 63, 65, 67, 85, 86, 87), \
                    f"ronda bloccata da un oggetto {ov} a {x},{y}"
            x += sx
            y += sy
        x, y = a
        assert int(w[y, x]) >= AREA, f"vertice della ronda non su un pavimento a {x},{y}"
        assert int(o[y, x]) == 0 or 90 <= int(o[y, x]) <= 97, f"vertice occupato a {x},{y}"
        o[y, x] = 90 + arrow
    # il nemico parte dalla casella dopo il primo vertice, verso il secondo
    (sx, sy), _, d4 = _step_dir(route[0], route[1])
    sx0, sy0 = route[0][0] + sx, route[0][1] + sy
    assert (sx0, sy0) != tuple(route[1]), "primo tratto troppo corto"
    assert int(o[sy0, sx0]) == 0, f"partenza della ronda occupata a {sx0},{sy0}"
    o[sy0, sx0] = PATROL[kind] + d4 + extra
