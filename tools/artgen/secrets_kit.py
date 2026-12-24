"""Secret rooms behind pushable walls, for the mod levels.

carve() digs into the solid: the wall (object code 98) slides in by two tiles, then you walk around it.
The marks on the floor in front of the wall are drawn by the engine (load_secret_marks in bstone_mod.cpp), on every floor of the game.
"""
import random

AREA, PUSHWALL = 108, 98


def carve(w, o, seed, wanted, start, area=None, min_gap=14, avoid=(), only=None, codes=None):
    """wanted = [content of each room (list of object codes)]. Returns [(tile in front, wall, new tiles)].
    only = areas you can enter from; codes = wall codes allowed for the pushable wall."""
    rng = random.Random(seed * 7919)
    cand = []
    solid = lambda x, y: 0 < x < 63 and 0 < y < 63 and w[y, x] < 64 and o[y, x] == 0
    for y in range(2, 62):
        for x in range(2, 62):
            if w[y, x] < AREA or o[y, x] != 0 or (only and int(w[y, x]) - AREA not in only) or abs(x - start[0]) + abs(y - start[1]) < 9:
                continue
            if any(88 <= w[y + b, x + a] <= 105 for a in (-1, 0, 1) for b in (-1, 0, 1)):
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                sx, sy = -dy, dx                       # sideways
                wall = (x + dx, y + dy)
                if codes and (not (0 < wall[0] < 63 and 0 < wall[1] < 63) or int(w[wall[1], wall[0]]) not in codes):
                    continue
                room = [(x + dx * (d + 1) + sx * s, y + dy * (d + 1) + sy * s) for d in (1, 2, 3) for s in (-1, 0, 1)]
                ring = [(x + dx * (d + 1) + sx * s, y + dy * (d + 1) + sy * s) for d in (0, 1, 2, 3, 4) for s in (-2, -1, 0, 1, 2)]
                if all(solid(a, b) for a, b in ring) and not any(abs(a - p) + abs(b - q) < 4 for a, b in room for p, q in avoid):
                    cand.append(((x, y), wall, room, (dx, dy)))
    rng.shuffle(cand)
    out = []
    for loot in wanted:
        for c in cand:
            (x, y), wall, room, (dx, dy) = c
            if any(abs(x - q[0][0]) + abs(y - q[0][1]) < min_gap for q in out) or not all(solid(a, b) for a, b in room + [wall]):
                continue
            a = int(w[y, x]) - AREA if area is None else area
            for p, q in room:
                w[q, p] = AREA + a
            o[wall[1], wall[0]] = PUSHWALL
            # the wall stops at the centre of the room (2 tiles further): objects go at the sides and at the end
            sx, sy = -dy, dx
            spots = [(x + dx * 4 + sx * s, y + dy * 4 + sy * s) for s in (0, -1, 1)] + [(x + dx * 3 + sx * s, y + dy * 3 + sy * s) for s in (-1, 1)]
            for code, (p, q) in zip(loot, spots):
                o[q, p] = code
            out.append(((x, y), wall, room))
            break
        else:
            raise SystemExit(f'no place for a secret room (seed {seed}, found {len(out)} su {len(wanted)})')
    return out
