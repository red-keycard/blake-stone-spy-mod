# How the mod maps are made

Maps are **not drawn by hand**: a Python program (the "generator") writes them. To change a map, edit its generator and run `bash scripts/gen-maps.sh` again.

- New generators: `tools/artgen/levels/gen_<index>_<name>.py`, for example `gen_41_metro.py`. They use the kit `tools/artgen/levelkit.py`.
- Old generator, to be left as it is: `tools/artgen/gen_map.py` (Floor 0).
- The two hangars (`gen_13_hangar.py`, `gen_26_dock.py`) also use 3D models: see "3D models in the map" below.
- Every generator also writes a preview in `mod/bstone_mod/preview/map_<index>.png`. Always look at it: it is the quickest way to see large mistakes.

## Format
A map has 64×64 tiles and two planes of numbers:
- **walls** (`lv.w[y, x]`): walls, floors (areas), doors;
- **objects** (`lv.o[y, x]`): player, enemies, objects, patrol arrows.

The outer border (rows and columns 0 and 63) must be all wall: `save()` takes care of it.

### Wall plane
| Value | Meaning |
|---|---|
| 1–63 | wall. The number chooses the texture. **Do not use** 15, 18, 21, 24, 27, 32, 45, 47, 57: they are switches, dispensers, teleports |
| 88–105 | doors. Even: door in a vertical wall, crossed east to west. Odd: door in a horizontal wall, crossed north to south |
| 106 (`AMBUSH`) | "ambush" floor: an enemy standing here ignores noises and reacts only if it sees you |
| 108 + n (`AREA + n`) | floor of area n (0–35). Different rooms have different areas: a noise alerts only the enemies of the same area |

Doors in use: `DOOR_V/DOOR_H` (90/91), `OFFICE_V/OFFICE_H` (102/103), `SECURE_V/SECURE_H` (96/97), `SPACE_V/SPACE_H` (104/105). A locked door is made with `lv.door(x, y, code, lock=LOCK_RED)` (or `LOCK_YELLOW`).

### Object plane
| Value | Meaning |
|---|---|
| 19 + d | start of the player. Use `start_pos()`, with d = `N`, `E`, `S`, `W` |
| enemies | `lv.enemy(x, y, RENTACOP / PROGUARD / SWAT, direction, "base" / "medium" / "hard")`. "medium" and "hard" appear only from that difficulty up |
| patrols | `lv.patrol(type, [(x1,y1), (x2,y2), ...])`: see below |
| 49, 54 | ammo (`CLIP`, `BIG_CLIP`) |
| 52 | medkit (`FIRST_AID`) |
| 55, 56 | red and yellow key (`RED_KEY`, `YELLOW_KEY`) |
| 63, 65, 67 | water, chicken, ham |
| 85, 86, 87 | money and treasure (`MONEY`, `LOOT`, `GOLD`) |
| 392–394 | decorative crates (`CRATE1-3`) |
| 432–485 | **exploding crates of the original game**: they break when shot and may contain objects (see `3d_game.cpp`, "BLASTABLE CRATES") |
| 98 (`PUSHWALL`) | placed on a wall tile, makes it pushable (secret passage, grate) |
| 600 + n | mod sprites (cars, lamp posts, barriers...): names in `gen_map.py` |

## Patrols (`patrols.py`)
- A patrol is a **closed loop** of aligned points: every stretch must be only horizontal or only vertical.
- Declare it **last**, after all other objects, so the check finds any obstacle.
- If the route crosses a wall or a bulky object, the generator stops with an error that names the tile. Move the route and run it again.
- Two points are enough for a back and forth: `[(4, 25), (4, 51)]`.
- Idle guards of the same room must not stand on the route.

## Elevator and exit
`lv.elevator(x0, y0, lobby_area)` makes an exact copy of the elevator of the original floor 1: 7×7 block, door to the east, threshold at (x0+6, y0+3). It is the exit from level 0 to floor 1 of the mission.

## Hints and decorations
- `write_lines(index, "prompts", ["30 48 [SPACE] PRY OFF THE LOOSE GRILLE"])`: on-screen text when the player looks at that wall tile from close by.
- `write_lines(index, "decals", ["41 50 decal_carpet"])`: drawing on the floor (HD texture in `mod/bstone_mod/hd/`).
- `write_lines(index, "dark", ["1 2 6"])`: dark areas.

## Connecting a new level to the game
1. The generator writes `map_<index>.flr`, where index = episode*15 + 11 for a level 0.
2. Add a line to the `mod_levels[]` table in `engine/src/bstone/src/bstone_mod.cpp`, for example:
   `{2 * 15 + 11, "UNDERGROUND - ABANDONED STATION", "FLOOR: 0"},`
3. Build again (`bash scripts/build.sh`). The mission will start from that level.
4. Tests: screenshot (`bash scripts/test/screenshot.sh metro 41`) and soak (`bash scripts/test/soak.sh`).

## Test with the player at a precise point
`TEST_START_41="20,30,1" bash scripts/gen-maps.sh` puts the player at (20,30) facing east.
Then `bash scripts/test/screenshot.sh test 41`. **Remember to regenerate without TEST_START before committing.**

## Indices of the mod levels
Index = episode × 15 + floor (episodes from 0). Use only free indices.

| Index | Level | How you get there | How you leave |
|---|---|---|---|
| 41 | abandoned metro | start of Mission 3 | elevator (red card) |
| 56 | freight yard | start of Mission 4 | elevator |
| 71 | cargo ship "Auriga" | start of Mission 5 | helm on the bridge → flight → Habitat II floor 1 |
| 86 | hull of Satellite Defense | start of Mission 6, after the flight | east hatch → floor 1 |
| 87 | Villa Goldfire, grounds and cellars | after the six missions and the briefing "Operation Last Dance" | service stairs → 88 |
| 88 | Villa Goldfire, ground floor and first floor | from 87 | tower → 89 |
| 89 | Villa Goldfire, apartments and roof | from 88 | death of the boss → ending |

## Mod creatures and vehicles (object plane)
| Code | What |
|---|---|
| 800, 801, 802 | guard dog: always / from medium difficulty / hard only |
| 803, 804, 805 | armed drone: same |
| 806 | rat (does no damage, does not count as an enemy) |
| 807 | Navigation Officer (71) |
| 808 | Goldfire, who turns into the boss (89) |
| 810–813 | moving forklift, starting direction east, north, west, south |
| 814, 815 | Goldfire's rotary cannon, belt of 120 rounds |
| 816 | dossier folder (one per mission, in a secret room of level 0) |
| 819 | medkit that comes back |
| 850, 852, 854 | hangar controls: clamp (`CLAMP`), pump (`PUMP`), gate (`GATECTL`). The next code (+1) is the same control already operated |
| 830–847 | street furniture (sprites 1040–1057): the first 16 block the way |
| 657–699 | furniture: list with names in `tools/artgen/levelkit.py` |

## Additional files per level
- `map_<n>_exits.txt`: six numbers per line, `x0 y0 x1 y1 floor key`: zone leading to another floor of the same mission (key -1 = none).
- `map_<n>_shelter.txt`: indoor areas (hull).
- `map_<n>_stars.txt`: wall pages with moving stars (portholes).
- In `map_<n>_decals.txt` the prefix `ceil:` puts the texture on the ceiling. Full floor coverings are called `fl_<name>`.
- `lv.verify(...)` in the generator walks the level in phases, key after key, and stops with an error if an objective cannot be reached or a door can be bypassed.

## Villa elevators
`elevator_up(...)` in `tools/artgen/levels/villa.py` builds a real cabin: sliding door, lit signs, panel. Once inside, it leaves by itself after a second. An exit must never be just an invisible zone on the floor. Test: `bash scripts/test/elevators.sh`, which walks with the keyboard.

## Level 0
Layout in `tools/artgen/gen_map.py`; facades and floors in `gen_street_textures.py`; furniture in `tools/blender/props.py`. New furniture is added with `dress([...])`, which discards anything that would close a passage. To look at it from a point: `bash scripts/test/view0.sh NAME "x,y,dir"`.

## Secret passages
- The marks on the floor are placed by the engine (`add_secret_marks`) in front of every wall with object code 98, on the original floors too: the map does not change.
- In the mod levels: `lv.secrets(INDEX, [[content], ...], start)`, which carves the room in the solid. Call it before `lv.paint`.

## Order of the game
Villa Goldfire opens when the six missions are finished, in any order and in any game (`bstone_mod_progress.txt` in the profile folder). Test: `bash scripts/test/villa-gate.sh`.

## 3D models in the map
The shuttle "Kestrel" and the tall hangar halls are real 3D models, with the light already computed in the texture.

1. `python3 tools/blender/kestrel.py` and `python3 tools/blender/hangar.py` build the models (Blender) and write `tools/blender/meshes/*.npz` and `mod/bstone_mod/hd/mesh_*.png`. Needed only when shape or colour change: a few minutes of computing.
2. The level generator mounts them with `tools/artgen/meshkit.py`: `ship()`, `clamps()`, `hall()`, `stack()`, `tank()`.
3. `save()` writes `map_<n>.mesh` (pieces and copies) and `map_<n>_cells.txt` (what the tiles do: `mesh`, `glass`, `block`).

Rules: the floor stays at the same height everywhere (the engine does not know height differences); where there is a piece of model the tile must be closed with `glass` (you can see past it) or with a wall (you cannot). For the engine they remain normal walls, doors and enemies.
