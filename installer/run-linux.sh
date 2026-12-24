#!/bin/bash
# Starts the mod with the original game data found on this computer.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
CONF="datadir.txt"
MSG="The original game data (VSWAP.BS6 and the other .BS6 files) was not found.

You need your own copy of Blake Stone: Aliens of Gold (Steam or GOG). Choose the folder that contains the .BS6 files."

has_data() { [ -n "$1" ] && { [ -f "$1/VSWAP.BS6" ] || [ -f "$1/vswap.bs6" ]; }; }

find_data() {
	local root file roots=("$HOME/.steam" "$HOME/.local/share/Steam" "$HOME/.var/app/com.valvesoftware.Steam" "$HOME/snap/steam/common"
		"$HOME/GOG Games" "$HOME/Games" "$HOME/.wine/drive_c" "/media/$USER" "/run/media/$USER" "/mnt")
	for root in "${roots[@]}"; do
		[ -d "$root" ] || continue
		file="$(timeout 20 find -L "$root" -maxdepth 9 -iname 'vswap.bs6' -print -quit 2>/dev/null)"
		[ -n "$file" ] && { dirname "$file"; return 0; }
	done
	return 1
}

data="${BSTONE_DATA_DIR:-$(cat "$CONF" 2>/dev/null)}"
if ! has_data "$data"; then
	data="$(find_data)"
	while ! has_data "$data"; do
		if [ -n "$DISPLAY$WAYLAND_DISPLAY" ] && command -v zenity >/dev/null; then
			zenity --info --width=420 --title="Blake Stone Spy Mod" --text="$MSG" || exit 1
			data="$(zenity --file-selection --directory --title="Folder with the .BS6 files")" || exit 1
		elif [ -n "$DISPLAY$WAYLAND_DISPLAY" ] && command -v kdialog >/dev/null; then
			kdialog --title "Blake Stone Spy Mod" --msgbox "$MSG" || exit 1
			data="$(kdialog --getexistingdirectory "$HOME")" || exit 1
		elif [ -t 0 ]; then
			echo "$MSG"; read -r -p "Folder: " data || exit 1
		else
			echo "$MSG" >&2; exit 1
		fi
	done
	printf '%s\n' "$data" > "$CONF"
fi
[ "$1" = "--find-data-only" ] && { echo "Game data: $data"; exit 0; }
exec ./bstone-mod --data_dir "$data" "$@"
