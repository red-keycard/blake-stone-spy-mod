#!/bin/bash
# Blake Stone Spy Mod - Linux installer. Installs for the current user only, no administrator password needed.
# Usage: bash this-file.run [--dir FOLDER] [--uninstall]
set -e
NAME="Blake Stone Spy Mod"
DIR="${XDG_DATA_HOME:-$HOME/.local/share}/blake-stone-spy-mod"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
REMOVE=0
while [ $# -gt 0 ]; do
	case "$1" in
		--dir) DIR="$2"; shift 2 ;;
		--uninstall) REMOVE=1; shift ;;
		*) echo "Usage: bash $0 [--dir FOLDER] [--uninstall]"; exit 1 ;;
	esac
done
if [ "$REMOVE" = 1 ]; then
	[ -f "$DIR/.spy-mod" ] || { echo "$NAME is not installed in: $DIR"; exit 1; }
	rm -rf "$DIR/bstone_mod" "$DIR/licenses"
	rm -f "$DIR/bstone-mod" "$DIR/run.sh" "$DIR/icon.png" "$DIR/datadir.txt" "$DIR/README.txt" "$DIR/.spy-mod" "$APPS/blake-stone-spy-mod.desktop"
	rmdir "$DIR" 2>/dev/null || true
	echo "$NAME removed. Saved games were kept."
	exit 0
fi
[ "$(uname -m)" = x86_64 ] || { echo "This version needs a 64-bit Intel/AMD PC."; exit 1; }
echo "Installing $NAME in: $DIR"
mkdir -p "$DIR" "$APPS"
line=$(awk '/^__ARCHIVE__$/ {print NR + 1; exit}' "$0")
tail -n +"$line" "$0" | tar xz --no-same-owner -C "$DIR"
touch "$DIR/.spy-mod"
if ! ldd "$DIR/bstone-mod" >/dev/null 2>&1 || ldd "$DIR/bstone-mod" 2>&1 | grep -q "not found"; then
	echo "WARNING: this Linux version is too old. Ubuntu 24.04, Debian 13, Fedora 39 or newer is needed."
fi
cat > "$APPS/blake-stone-spy-mod.desktop" <<EOT
[Desktop Entry]
Type=Application
Name=$NAME
Comment=Unofficial fan mod for Blake Stone: Aliens of Gold
Exec="$DIR/run.sh"
Path=$DIR
Icon=$DIR/icon.png
Terminal=false
Categories=Game;ActionGame;
EOT
"$DIR/run.sh" --find-data-only </dev/null 2>/dev/null || echo "Original game data not found yet: the folder will be asked at the first start."
echo
echo "Done. Start it from the applications menu ($NAME) or with: $DIR/run.sh"
exit 0
__ARCHIVE__
