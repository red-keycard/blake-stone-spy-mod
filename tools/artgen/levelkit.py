"""Kit comune per i generatori di livelli della mod.

Uso tipico in un generatore nuovo (tools/artgen/levels/gen_<indice>_<nome>.py):

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from levelkit import *          # noqa: F401,F403
    init(sys.argv[1], sys.argv[2])  # cartella mod/bstone_mod, cartella dei livelli estratti (build/levels)

    lv = Level(STONE)
    lv.area(10, 10, 20, 20, 1)
    ...
    start_pos(lv, (12, 12), E, 41)
    lv.save(41, STONE)

Coordinate: x 0..63 (ovest -> est), y 0..63 (nord -> sud). Matrici numpy indicizzate [y, x].
Lo lancia scripts/gen-maps.sh. Documentazione completa: notes/MAPPE.md
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import patrols  # noqa: E402

_OUT = None
_LVDIR = None


def init(out_mod_dir, levels_dir):
    """out_mod_dir: mod/bstone_mod; levels_dir: cartella con level_N.flr estratti dal gioco."""
    global _OUT, _LVDIR
    _OUT = out_mod_dir
    _LVDIR = levels_dir if os.path.isdir(levels_dir) else os.path.dirname(levels_dir)


def _out():
    assert _OUT, "chiama init() prima"
    return _OUT


def _lv(name):
    assert _LVDIR, "chiama init() prima"
    return os.path.join(_LVDIR, name)


def load_original(global_index):
    """Livello originale del gioco: (muri[y,x], oggetti[y,x])."""
    d = np.fromfile(_lv(f"level_{global_index}.flr"), np.uint16).reshape(2, 64, 64)
    return d[0].T.copy(), d[1].T.copy()


AREA = 108
AMBUSH = 106
PUSHWALL = 98
DOOR_V, DOOR_H = 90, 91
OFFICE_V, OFFICE_H = 102, 103
SECURE_V, SECURE_H = 96, 97
SPACE_V, SPACE_H = 104, 105
LOCK_RED, LOCK_YELLOW = 55, 56

RENTACOP, PROGUARD, SWAT, SCIENTIST = 108, 126, 216, 116
MEDIUM = {RENTACOP: 36, PROGUARD: 36, SWAT: 18, SCIENTIST: 36}
HARD = {RENTACOP: 72, PROGUARD: 72, SWAT: 36, SCIENTIST: 72}
N, E, S, W = 0, 1, 2, 3

CLIP, BIG_CLIP, FIRST_AID, RED_KEY, YELLOW_KEY = 49, 54, 52, 55, 56
CHICKEN, HAM, WATER = 65, 67, 63
MONEY, LOOT, GOLD = 85, 86, 87
BURST_RIFLE = 50
SECURITY_DESK, OFFICE_CHAIR, CRATE1, CRATE2, CRATE3 = 62, 61, 392, 393, 394
CONE, BARRIER, LAMP = 610, 605, 604
MONITOR = 656   # monitor della sala di controllo: sprite 956 (tools/artgen/gen_control_room.py),
#                 codice = 600 + (id sprite - 900)

# arredi della mod (tools/blender/props.py): codice = 600 + (id sprite - 900). Bloccano il passaggio,
# tranne quelli in PASSABLE
(DESK, SWIVEL, LOCKER, METRO_BENCH, TICKETS, TURNSTILE, RUBBLE, DRUM, CLOCK, SIGNAL_R, SIGNAL_G, FORKLIFT, PALLET, HOOK,
 PIPES, REACTOR, BUNK, NET, CONSOLE, CAPCHAIR, O2, REPEATER, REPEATER_OFF, DISH, SOLAR, THRUSTER, ARMCHAIR, STATUE, PIANO,
 DINING, TOPIARY, FOUNTAIN, COLUMN, CHANDELIER, BARREL, FLOOR_LAMP, ARMOR, STUDY, BOAT, AC_UNIT, SERUM, GARDEN_LAMP,
 WINE) = range(657, 700)
CAMERA = 622
PASSABLE = {SWIVEL, RUBBLE, CLOCK, HOOK, O2, CHANDELIER, CAMERA, 610, 613, 616, 654, 655}
# creature e veicoli (bstone_mod_world.cpp)
DOG, DOG_M, DOG_H, DRONE, DRONE_M, DRONE_H, RAT, OFFICER, GOLDFIRE = range(800, 809)
FORK_E, FORK_N, FORK_W, FORK_S = range(810, 814)     # muletto in movimento, con la direzione di partenza
DOSSIER = 816                                       # pezzo del dossier su Goldfire (uno per missione)
ROTARY, ROTARY_BELT = 814, 815                      # cannone rotante di Goldfire e nastro di munizioni
CLAMP, PUMP, GATECTL = 850, 852, 854                 # comandi dell'hangar da azionare (+1 = gia' fatto)
HEAL = 819                                           # kit medico che ricompare
# mostri originali: (base, media, alta difficolta')
MUTANT, BRUTE, GENETIC = (103, 104, 105), (106, 107, 125), (214, 142, 143)

# codici muro con comportamenti speciali (distributori, interruttori, teletrasporti...)
SPECIAL_WALLS = {15, 18, 21, 24, 27, 32, 45, 47, 57}
CABIN = 41


class Level:
    def __init__(self, fill):
        self.w = np.full((64, 64), fill, dtype=np.uint16)
        self.o = np.zeros((64, 64), dtype=np.uint16)
        self.fill = fill
        self.decals = []
        self.exits = []
        self.skipped = 0

    # --- pavimenti e soffitti casella per casella (hd/fl_<nome>.png)
    def floor(self, x0, y0, x1, y1, name):
        self.decals += [(x, y, name) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if self.w[y, x] >= 88]

    def paint(self, area, floor=None, ceil=None):
        """pavimento e soffitto di tutte le caselle di un'area (o di piu' aree)"""
        for a in (area if isinstance(area, (list, tuple)) else [area]):
            for y, x in zip(*np.where(self.w == AREA + a)):
                if floor and not any(d[0] == x and d[1] == y and not d[2].startswith('ceil:') and 'fl_' in d[2] for d in self.decals):
                    self.decals.append((int(x), int(y), 'fl_' + floor))
                if ceil:
                    self.decals.append((int(x), int(y), 'ceil:fl_' + ceil))

    def under_doors(self, floor, ceil=None, x0=0, y0=0, x1=63, y1=63):
        for y, x in zip(*np.where((self.w >= 88) & (self.w <= 105))):
            if x0 <= x <= x1 and y0 <= y <= y1:
                self.decals.append((int(x), int(y), 'fl_' + floor))
                if ceil:
                    self.decals.append((int(x), int(y), 'ceil:fl_' + ceil))

    def skin(self, area, code, every=None, only=None):
        """riveste i muri attorno a un'area; every = {passo: codice} per finestre, quadri, cartelli"""
        n = 0
        for y in range(64):
            for x in range(64):
                if not 1 <= self.w[y, x] <= 63 or (only is not None and self.w[y, x] not in only):
                    continue
                near = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < 64 and 0 <= y + dy < 64]
                if not any(self.w[b, a] == AREA + area for a, b in near):
                    continue
                n += 1
                c = code
                for step, alt in (every or {}).items():
                    if (x + y) % step == step // 2:
                        c = alt
                self.w[y, x] = c

    def soft(self, items):
        """arredi: chi non trova posto (muro o casella occupata) si salta"""
        for x, y, code in items:
            if self.w[y, x] >= AREA and self.o[y, x] == 0 and (x, y) not in getattr(self, 'blocked', ()):
                self.o[y, x] = code
            else:
                self.skipped += 1

    def scatter(self, area, codes, rng, avoid=(), gap=1, clear=None):
        """nemici e oggetti in caselle libere di un'area, lontani da porte e dal giocatore"""
        cells = [(int(x), int(y)) for y, x in zip(*np.where(self.w == AREA + area)) if self.o[y, x] == 0 and (int(x), int(y)) not in getattr(self, 'blocked', ())]
        rng.shuffle(cells)
        used = []
        for code in codes:
            for x, y in cells:
                if any(88 <= self.w[y + dy, x + dx] <= 105 for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    continue
                if any(abs(x - a) + abs(y - b) < r for a, b, r in avoid) or any(max(abs(x - a), abs(y - b)) < gap for a, b in used):
                    continue
                if self.o[y, x] == 0 and not self._on_lane(x, y):
                    self.o[y, x] = code
                    used.append((x, y))
                    break
            else:
                self.skipped += 1

    lanes = None

    def _on_lane(self, x, y):
        return self.lanes is not None and (x, y) in self.lanes

    def reserve(self, *routes):
        """caselle delle ronde da tenere libere (si dichiarano prima degli arredi, le ronde alla fine)"""
        self.lanes = self.lanes or set()
        for route in routes:
            for (x0, y0), (x1, y1) in zip(route, route[1:] + route[:1]):
                for x in range(min(x0, x1), max(x0, x1) + 1):
                    for y in range(min(y0, y1), max(y0, y1) + 1):
                        self.lanes.add((x, y))

    def secrets(self, index, wanted, start, **kw):
        """stanze segrete scavate nel pieno (secrets_kit.py); pavimento e soffitto li copia save() dalla casella davanti"""
        import secrets_kit
        self.secret_rooms = secrets_kit.carve(self.w, self.o, index, wanted, start, **kw)
        for front, wall, _ in self.secret_rooms:
            print(f'  segreto: davanti a {front}, muro {wall}')

    def exit(self, x0, y0, x1, y1, target, key=-1):
        """passaggio a un altro piano della missione: basta entrare nella zona"""
        self.exits.append((x0, y0, x1, y1, target, key))

    def verify(self, goals, name=''):
        """percorso del giocatore con le chiavi raccolte per strada. goals = {nome: (x, y)}"""
        if os.environ.get('NO_VERIFY'):
            return []
        ys, xs = np.where((self.o >= 19) & (self.o <= 22))
        start = (int(xs[0]), int(ys[0]))
        keys, order = set(), []

        def solid(x, y):
            v, ob = int(self.w[y, x]), int(self.o[y, x])
            if 88 <= v <= 105:
                return ob in (LOCK_RED, LOCK_YELLOW) and ob not in keys
            if v < 88:
                return ob != PUSHWALL
            if (x, y) in getattr(self, 'blocked', ()):
                return True                      # caselle occupate da un modello 3D (meshkit.py)
            return ob in range(850, 856) or (ob in range(600, 700) and ob not in PASSABLE) or ob in (392, 393, 394, 62, REPEATER)
        while True:
            seen, todo = {start}, [start]
            while todo:
                x, y = todo.pop()
                for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if (a, b) not in seen and 0 < a < 63 and 0 < b < 63 and not solid(a, b):
                        seen.add((a, b)); todo.append((a, b))
            new = {int(self.o[y, x]) for x, y in seen if self.w[y, x] >= AREA and self.o[y, x] in (LOCK_RED, LOCK_YELLOW)} - keys
            order.append((len(seen), sorted('rossa' if k == LOCK_RED else 'gialla' for k in new), [g for g, (x, y) in goals.items() if any((x + dx, y + dy) in seen for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))]))
            if not new:
                break
            keys |= new
        floor = {(int(x), int(y)) for y, x in zip(*np.where(self.w >= AREA)) if not solid(int(x), int(y))}
        lost = floor - seen
        for i, (n, k, g) in enumerate(order):
            print(f'  {name} fase {i + 1}: {n} caselle, raggiungibili {g or "-"}, chiavi trovate {k or "-"}')
        missing = [g for g in goals if g not in order[-1][2]]
        assert not missing, f'{name}: obiettivi irraggiungibili {missing}'
        assert len(lost) <= 0.02 * len(floor) + 4, f'{name}: {len(lost)} caselle isolate, es. {sorted(lost)[:12]}'
        print(f'  {name}: percorso completo OK ({len(seen)} caselle, {len(lost)} isolate, {self.skipped} arredi saltati)')
        return order

    def area(self, x0, y0, x1, y1, a):
        self.w[y0:y1 + 1, x0:x1 + 1] = AREA + a

    def wall(self, x0, y0, x1, y1, t):
        self.w[y0:y1 + 1, x0:x1 + 1] = t

    def put(self, x, y, code):
        assert self.w[y, x] >= AREA or self.w[y, x] == AMBUSH, f"oggetto su un muro a {x},{y}"
        assert self.o[y, x] == 0, f"doppio oggetto a {x},{y}"
        self.o[y, x] = code

    def enemy(self, x, y, kind, d, level="base", ambush=False):
        self.put(x, y, patrols.stand_code(kind, d, level))
        if ambush:
            self.w[y, x] = AMBUSH

    def patrol(self, kind, route, level="base"):
        patrols.add_patrol(self.w, self.o, kind, route, level)

    def door(self, x, y, code, lock=0):
        self.w[y, x] = code
        if lock:
            self.o[y, x] = lock

    def elevator(self, x0, y0, hall_area, source=None, fill=None, origin=(29, 39), size=7, hall=(6, 3)):
        """Ascensore copiato dal livello di arrivo (porta a est).

        Il motore (AlignPlayerInElevator, 3d_main.cpp) rimette il giocatore sulle coordinate con
        cui ha lasciato il piano di partenza: l'ascensore va copiato dal piano di arrivo e messo
        sulla sua stessa posizione. Per questo `source` e' l'indice globale del livello di arrivo
        (oppure un percorso) e `origin` la casella in alto a sinistra del blocco in quel livello.
        `hall` e' la casella davanti alla porta: quella dove si ferma il giocatore.

        Default: piano 1 della Missione 1 (livello 1), blocco 7x7 in (29,39), soglia in
        (x0+6, y0+3). Missione 3 (livello 31): origin=(8,27), size=5, hall=(4,2).
        Missione 4 (livello 46): origin=(30,29), size=5, hall=(4,2).
        """
        path = _lv(f"level_{source}.flr") if isinstance(source, int) else (source or _lv('level_1.flr'))
        lv1 = np.fromfile(path, np.uint16).reshape(2, 64, 64)
        w1 = lv1[0].T
        door = int(w1[origin[1] + hall[1], origin[0] + hall[0] - 1])
        assert door == 94, f"in {path} non c'e' la porta dell'ascensore prima della soglia (trovato {door}): " \
                            f"controlla origin e hall"
        for dy in range(size):
            for dx in range(size):
                v = int(w1[origin[1] + dy, origin[0] + dx])
                if v == 108:
                    v = AREA + 0
                elif v > 108 and fill is not None:
                    v = fill                     # altre aree del livello originale: muro
                self.w[y0 + dy, x0 + dx] = v
        self.w[y0 + hall[1], x0 + hall[0]] = AREA + hall_area

    def colors(self, ceil_rgb, floor_rgb, textures=None):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        saved = sys.argv
        sys.argv = [saved[0], "/tmp/unused", paths.VGAPAL]
        import gen_weapons as gw
        sys.argv = saved
        self.o[0, 0] = 0xFE00
        self.o[0, 1] = (gw.nearest(ceil_rgb) << 8) | gw.nearest(floor_rgb)
        if textures:
            self.o[0, 3] = 0xFB00
            self.o[0, 4] = (textures[0] << 8) | textures[1]

    def save(self, index, fill):
        for front, wall, room in getattr(self, 'secret_rooms', []):
            style = [d[2] for d in self.decals if (d[0], d[1]) == front and 'fl_' in d[2]]
            done = {(d[0], d[1]) for d in self.decals}
            self.decals += [(x, y, n) for x, y in [wall] + room if (x, y) not in done for n in style]
        w, o = self.w, self.o
        w[0, :] = w[63, :] = fill
        w[:, 0] = w[:, 63] = fill
        for y in range(64):
            for x in range(64):
                if o[y, x] and (o[y, x] >> 8) == 0 and w[y, x] < 88 and o[y, x] not in (PUSHWALL,):
                    raise SystemExit(f"oggetto {o[y, x]} dentro un muro a {x},{y}")
        os.makedirs(os.path.join(_out(), "maps"), exist_ok=True)
        if self.decals:
            write_lines(index, "decals", [f"{x} {y} {n}" for x, y, n in self.decals])
        if self.exits:
            write_lines(index, "exits", [" ".join(map(str, e)) for e in self.exits])
        np.stack([w.T, o.T]).astype(np.uint16).tofile(os.path.join(_out(), "maps", f"map_{index}.flr"))
        img = Image.new("RGB", (64 * 8, 64 * 8))
        d = ImageDraw.Draw(img)
        for y in range(64):
            for x in range(64):
                v = int(w[y, x])
                if v >= AREA or v == AMBUSH:
                    a = v - AREA if v >= AREA else 2
                    c = [(40, 40, 120), (60, 90, 140), (70, 70, 74), (90, 70, 60), (120, 100, 40), (60, 60, 60),
                         (80, 80, 88), (120, 110, 60), (70, 60, 80), (110, 90, 70), (160, 60, 160)][a % 11]
                elif 88 <= v <= 105:
                    c = (230, 200, 40)
                else:
                    c = (25, 20, 18)
                d.rectangle([x * 8, y * 8, x * 8 + 7, y * 8 + 7], fill=c)
                ov = int(o[y, x])
                if ov and (ov >> 8) == 0:
                    col = (255, 60, 60) if 103 <= ov <= 300 else (255, 0, 255) if 800 <= ov <= 808 else (90, 200, 255) if 657 <= ov < 700 else (60, 255, 60) if ov in (RED_KEY, YELLOW_KEY) else \
                        (255, 255, 255) if ov >= 19 and ov <= 22 else (200, 200, 0)
                    d.ellipse([x * 8 + 2, y * 8 + 2, x * 8 + 5, y * 8 + 5], fill=col)
        os.makedirs(os.path.join(_out(), "preview"), exist_ok=True)
        img.save(os.path.join(_out(), "preview", f"map_{index}.png"))
        print(f"map_{index}: {int((o > 0).sum())} oggetti")


def start_pos(lv, default_xy, default_dir, index):
    s = os.environ.get(f"TEST_START_{index}")
    if s:
        sx, sy, sd = (int(v) for v in s.split(","))
        lv.o[sy, sx] = 19 + sd
    else:
        lv.o[default_xy[1], default_xy[0]] = 19 + default_dir


def start_pos(lv, default_xy, default_dir, index):
    """Posizione di partenza del giocatore (direzione N/E/S/W).
    Per le prove: TEST_START_<indice>="x,y,dir" la sposta."""
    s = os.environ.get(f"TEST_START_{index}")
    if s:
        sx, sy, sd = (int(v) for v in s.split(","))
        lv.o[sy, sx] = 19 + sd
    else:
        lv.o[default_xy[1], default_xy[0]] = 19 + default_dir


def write_lines(index, suffix, lines):
    """Scrive maps/map_<indice>_<suffix>.txt (decals, prompts): righe 'x y testo'."""
    with open(os.path.join(_out(), "maps", f"map_{index}_{suffix}.txt"), "w") as f:
        for line in lines:
            f.write(line.rstrip("\n") + "\n")
