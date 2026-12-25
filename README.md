# Blake Stone Spy Mod

**Website and downloads: [red-keycard.github.io/blake-stone-spy-mod](https://red-keycard.github.io/blake-stone-spy-mod/)**

Free, unofficial fan mod for **Blake Stone: Aliens of Gold** (1993), built on the open source port [BStone](https://github.com/bibendovsky/bstone). The game becomes a spy story: stealth, new levels, HD weapons, a flight sequence and a modern menu.

![The hangar](docs/img/hangar.jpg)

## Download

| System | File |
|---|---|
| Windows 10/11, 64-bit | [blake-stone-spy-mod-windows-setup.exe](https://github.com/red-keycard/blake-stone-spy-mod/releases/latest/download/blake-stone-spy-mod-windows-setup.exe) |
| Linux, 64-bit (Ubuntu 24.04, Debian 13, Fedora 39 or newer) | [blake-stone-spy-mod-linux.run](https://github.com/red-keycard/blake-stone-spy-mod/releases/latest/download/blake-stone-spy-mod-linux.run) |

**You need your own copy of the original game** (Steam or GOG). Its files are not included and are never modified. The installer looks for them and asks for the folder if it cannot find them.

- **Windows**: open the installer. The file is not signed, so Windows may ask for confirmation.
- **Linux**: `bash blake-stone-spy-mod-linux.run`. To remove it, run it again with `--uninstall`.

Checksums: [SHA256SUMS.txt](docs/download/SHA256SUMS.txt).

## What is new

- A new opening level for every mission: city street, docking bay, abandoned station, freight yard, cargo ship, satellite hull.
- The hangar mission, where you steal a ship, and Villa Goldfire, the final chapter.
- Stealth: patrols, cameras, alarms, informants and traitors.
- A story told from start to finish: new introduction, mission briefings, debriefs and ending.
- A torn dossier to rebuild. Every piece you find can be read at any time, and tells you something useful about Goldfire.
- Faster weapons with muzzle flashes, and a heavy pistol with strong recoil. A strip shows the next weapon when you switch; X draws the silenced pistol, G throws a grenade.
- New floor plan, elevator panel, shop and field manual, in the same modern style as the menu.
- Marks on the floor in front of secret passages. If you prefer to find them on your own: OPTIONS > EXTRAS > SHOW SECRET PASSAGES.
- Choose the mission and the floor from the menu. To open every floor: OPTIONS > EXTRAS > ALL FLOORS UNLOCKED.
- The original floors keep their 1993 maps, enemies and secrets.

| | |
|---|---|
| ![Street](docs/img/entrance.jpg) | ![Station](docs/img/metro.jpg) |
| ![Villa](docs/img/villa.jpg) | ![Menu](docs/img/menu.jpg) |
| ![Introduction](docs/img/story.jpg) | ![Dossier](docs/img/dossier.jpg) |

## Build from source

```bash
bash scripts/setup-pc.sh   # Ubuntu packages, once
bash scripts/build.sh      # result in build/play
```

Installers: `installer/make-packages.sh LINUX_INSTALL_DIR WINDOWS_INSTALL_DIR OUTPUT_DIR` (the Windows build uses MinGW-w64, the installer NSIS). Technical notes: `notes/`.

| Folder | Content |
|---|---|
| `engine/` | BStone 1.3.4 with the mod code (`bstone_mod*`) |
| `mod/bstone_mod/` | maps, textures, sprites, sounds, HD images |
| `tools/` | programs that generate the assets |
| `installer/` | installer sources |
| `docs/` | website |

## Licenses

- Code: GPL-2.0-or-later, see [engine/LICENSE.txt](engine/LICENSE.txt) for the engine and its libraries.
- Weapon and hand images: derived from "FPS Arms" by GDQuest, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), non-commercial use only.
- Rajdhani font: SIL Open Font License 1.1. Details in [CREDITS.txt](mod/bstone_mod/CREDITS.txt).

Not affiliated with or endorsed by the owners of Blake Stone. All trademarks belong to their owners.
