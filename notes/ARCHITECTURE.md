# Architecture of the mod

## Engine
`engine/` contains BStone v1.3.4 (upstream https://github.com/bibendovsky/bstone, commit `e65a6b4`).
All the logic of the mod is in a few new files:

| File | Content |
|---|---|
| `engine/src/bstone/src/bstone_mod.cpp` | Almost everything: audio, weapons, stealth, scientists, bullets, mod levels, cameras, HD interface, developer area (over 8000 lines, split in `// ===` sections) |
| `engine/src/bstone/src/bstone_mod.h` | The functions called by the engine (namespace `bstone_mod`) |
| `engine/src/bstone/src/bstone_mod_shop.cpp` | Terminal screens: shop between floors, end of floor report, briefing, developer menu |
| `engine/src/bstone/src/bstone_mod_world.cpp` | Creatures and mechanics of the new levels: dogs, drones, rats, forklift, Navigation Officer, Goldfire and boss, passages between levels, oxygen, micrometeoroids, relays, ambient sounds |
| `engine/src/bstone/src/bstone_mod_menu.cpp` | High definition menu. `3d_menu.cpp` describes the screen in `MenuView`, this file draws it. Images: `tools/blender/menu_art.py`, `tools/artgen/gen_menu.py` |
| `engine/src/bstone/src/bstone_mod_story.cpp` | High definition screens outside the menu: introduction, dossier, debrief, field manual, briefing, death, game over, ending, loading, pause, map (Tab), elevator, shop and report. Each screen is a function that draws one frame. Images: `tools/blender/story_art.py`. To test a single screen: `BSTONE_MOD_STORY_TEST=debrief\|outro\|gameover\|dossier\|manual\|report\|brief0..7` |
| `engine/src/bstone/src/bstone_mod_paint.h` | Fonts and drawing helpers shared by the menu and the screens |
| `engine/src/bstone/src/bstone_mod_portrait.cpp` | Blake's backlit figure in the menu, computed from the portrait in the player's data |
| `engine/src/bstone/src/bstone_mod_mesh.cpp` | 3D models in the map and tall halls (shuttle, hangar) |
| `engine/src/bstone/src/bstone_mod_flight.cpp` | Shuttle flight minigame (Hangar → Docking bay) |
| `engine/src/bstone/src/bstone_mod_config.h`, `bstone_mod_value.h` | Settings and balance values |

The original engine files only contain **hooks**, marked by the comment `// [mod]`. To find them all:
`grep -rn "\[mod\]" engine/src/bstone/src/*.cpp`

Main hooks:
- `3d_game.cpp`: level loading (`on_level_loading`, `override_map`), floor name, report and shop at the end of a floor.
- `3d_act2.cpp`, `3d_state.cpp`: enemy behaviour (stealth, scientists, patrols, `T_Path`, `T_Stand`, `SightPlayer`).
- `3d_agent.cpp`: player shots, use of objects.
- `3d_draw.cpp`: `ThreeDRefresh` reports that the scene was drawn (`note_3d_refresh`).
- `bstone_hw_video.cpp`: full view, HD layer (`draw_mod_hd`), floor decals.
- `3d_main.cpp`: new game, saves (`.mod` next to the save), starting floor.

## Coordinates and directions (careful)
- 64×64 map: x from 0 to 63 goes west to east, y from 0 to 63 goes north to south.
- Enemy directions in the engine (`dirtype`): 0=E 1=NE 2=N 3=NW 4=W 5=SW 6=S 7=SE.
- **An enemy must change direction only at the centre of a tile**, otherwise it walks through walls.
- Player angle: degrees, 0=east, 90=north.

## Mod levels
- Global index of a level = `episode * 15 + floor`. Examples: 11 = Mission 1 Floor 0, 26 = Mission 2 Floor 0.
- Mod levels are declared in the `mod_levels[]` table in `bstone_mod.cpp` (index, place name, floor label).
- If the map `episode*15 + 11` exists, the mission **starts there** (`get_start_level`).
- Files of a level, in `mod/bstone_mod/maps/` (details in `notes/MAPS.md`):
  - `map_<g>.flr`: the map.
  - `map_<g>_walls/page_<n>.raw`: wall textures for that level only.
  - `map_<g>_decals.txt`: drawings on the floor, one line `x y texture_name`.
  - `map_<g>_prompts.txt`: on-screen hints, one line `x y TEXT`. The text appears when the player looks at that wall tile from close by.
  - `map_<g>_dark.txt`: numbers of the dark areas (flashing red light, sirens, the player hides better).

| Index | Level | Generator |
|---|---|---|
| 11 | STAR Institute, outside (Floor 0) | `tools/artgen/gen_map.py` |
| 13 | STAR Institute, hangar | `tools/artgen/levels/gen_13_hangar.py` |
| 26 | Floating Fortress, docking bay | `tools/artgen/levels/gen_26_dock.py` |
| 41 | Underground, abandoned metro station (Floor 0) | `tools/artgen/levels/gen_41_metro.py` |
| 56 | Underground, freight yard (Floor 0) | `tools/artgen/levels/gen_56_freight.py` |
| 71 | Habitat II, cargo ship "Auriga" (Floor 0) | `tools/artgen/levels/gen_71_cargo.py` |
| 86 | Satellite Defense, hull (Floor 0) | `tools/artgen/levels/gen_86_hull.py` |
| 87, 88, 89 | Villa Goldfire: grounds and cellars, house, apartments and roof | `tools/artgen/levels/gen_87_villa_grounds.py`, `gen_88_villa_house.py`, `gen_89_villa_roof.py` |

## Environment variables for tests
Put them before the command, for example `BSTONE_MOD_GOD=1 bash scripts/play.sh`.

| Variable | Effect |
|---|---|
| `BSTONE_MOD_DEV=1` | developer area: F12 opens the menu to jump to any floor |
| `BSTONE_MOD_GOD=1` | invulnerable |
| `BSTONE_MOD_AUTOSTART=e` | starts mission `e` (0-5) at once |
| `BSTONE_MOD_START_LEVEL=g` | starts from the mod level with global index `g` |
| `BSTONE_MOD_GOTO=n`, `BSTONE_MOD_GOTO_DELAY=s` | jumps to floor `n` after `s` seconds |
| `BSTONE_MOD_LEVEL_SOAK=1` | goes through all the floors by itself (used by `soak.sh`) |
| `BSTONE_MOD_NO_SHOP=1` | no shop between floors |
| `BSTONE_MOD_NO_WEAPON=1` | hides the weapon (clean screenshots) |
| `BSTONE_MOD_NO_STEALTH=1` | enemies as in the original |
| `BSTONE_MOD_CLASSIC_VIEW=1` | old status bar |
| `BSTONE_MOD_DEBUG=file` | debug log in a file |
| `BSTONE_MOD_STEALTH_LOG=1` | logs the stealth decisions |
| `BSTONE_MOD_ACTOR_LOG=1` | writes position and direction of the enemies every 2 seconds |
| `BSTONE_MOD_WALL_CHECK=1` | writes "WALL" if an enemy ends up inside a wall |
| `BSTONE_MOD_SPAWN_TEST=swat/patrol/sci` | spawns an enemy in front of the player |
| `BSTONE_MOD_TRAITOR_TEST=0/1` | forces scientists to be allies (0) or traitors (1) |
| `BSTONE_MOD_STEALTH_TEST=1`, `BSTONE_MOD_DARK_TEST=1` | force an investigation or the dark |
| `BSTONE_MOD_SCI_TOUR=1` | teleports next to every informant scientist |
| `BSTONE_MOD_REPORT_TEST=1`, `BSTONE_MOD_DOSSIER_TEST=1` | force the report or a piece of the dossier |
| `BSTONE_MOD_ELEV_TEST=1` | opens the elevator panel after 3 seconds |
| `BSTONE_MOD_FLIGHT_TEST=n` | starts the flight minigame at once with theme `n` (0-4) |
| `BSTONE_MOD_FLIGHT_AUTO=1` | autopilot of the flight minigame (for tests) |
| `BSTONE_MOD_SKIP_INTRO=1` | skips briefings, trips and flight |
| `BSTONE_MOD_WORLD_TEST=1/2` | reaches the objectives of the new levels by itself / tests the saves (used by `objectives.sh` and `save-load.sh`) |
| `BSTONE_MOD_FLIGHT_DIFF=0..3` | forces the difficulty of the flight minigame (baby, easy, medium, hard) |

## Resources (`mod/bstone_mod/`)
| Folder | Content |
|---|---|
| `hd/` | HD interface: PNGs with power of 2 sides; one folder per weapon (`pistol/`, `knife/`, `rifle/`...) with the frames and `frames.txt`; `yoke/` is the flight yoke; `fl_*.png` floors and ceilings |
| `gfx/` | weapons and icons in the old style, 256 colours |
| `sprites/` | new sprites: id 900 and up, map codes 600 + index |
| `walls/` | wall textures that replace the original ones |
| `sfx/`, `music/` | sounds and music in OGG |
| `maps/` | mod levels |

## Tools
| Folder | Content |
|---|---|
| `tools/artgen/` | Python generators of maps (`gen_map.py`, `levels/gen_*.py`, `levelkit.py`, `meshkit.py`, `patrols.py`), textures and sprites. `paths.py` gives the repository paths. |
| `tools/blender/` | `fpw.py` (HD weapons and yoke) + `pack_weapons.py`; `props.py` (furniture and creatures); `kestrel.py` (shuttle), `hangar.py` (tall halls) with `meshbake.py`. They need `pip install bpy` |
| `tools/audio/`, `tools/voices/` | sound and voice generation (voices need the Kokoro model, which is not in the repository) |

## Mod creatures
They have `obclass = blakeobj` (never used by the game), the type in `ob->ammo` and a single state, `s_mod_actor`, registered in `states_list`: this way they are stored in the saves. The phase (still, chasing, attacking, hit, down) is in `ob->temp2`.

## Tests
| Command | What it tests |
|---|---|
| `bash scripts/test/soak.sh` | goes through all the missions, villa included: `SOAK OK` |
| `bash scripts/test/objectives.sh` | objectives of cargo ship, hull and villa up to the ending: `OBJECTIVES OK` |
| `bash scripts/test/save-load.sh` | saving and loading on the hull and in the hangar: `SAVES OK` |
| `bash scripts/test/elevators.sh` | villa elevators, with a real keyboard: `ELEVATORS OK` |
| `bash scripts/test/view.sh NAME LEVEL "x,y,dir"` | takes pictures of a level from a point |

## Furniture of the classic floors
`mod/bstone_mod/sprites/classic/sprite_<id>.vsp` replaces the original sprite with the same id: 42 pieces of furniture, made by `tools/blender/classic_props.py` with the original footprint. Maps, walls, floors, enemies, logic and secret passages of the classic floors are not touched. `BSTONE_MOD_CLASSIC_PROPS=1` brings back the 1993 drawings; `BSTONE_MOD_POS="x,y,angle"` puts Blake on a tile of a classic floor.

## Floor selection from the menu
`menu_floors()` lists the floors of a mission. A floor opens when it is reached (`bstone_mod_floors.txt` in the profile), when the mission is finished, or with the switch ALL FLOORS UNLOCKED (`gp_all_floors`). The villa stays closed while missions are missing. `equip_for_start_floor()` gives the weapons suited to the floor.
