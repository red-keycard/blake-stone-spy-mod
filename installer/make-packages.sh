#!/bin/bash
# Builds the installers. Usage: make-packages.sh LINUX_INSTALL_DIR WINDOWS_INSTALL_DIR OUTPUT_DIR
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; MOD="$HERE/../mod/bstone_mod"; OUT="$(realpath -m "$3")"; mkdir -p "$OUT"
W="$(mktemp -d)"
common() {
	mkdir -p "$1/licenses"; cp -r "$MOD" "$1/"
	cp "$HERE/README.txt" "$1/"; cp "$HERE/../engine/LICENSE.txt" "$1/licenses/engine-LICENSE.txt"
	cp "$HERE"/OFL-Rajdhani.txt "$1/licenses/"
	find "$1" -exec touch -d '2026-01-01 00:00:00 UTC' {} +
}
common "$W/l"; common "$W/w"
cp "$1/bstone" "$W/l/bstone-mod"; strip "$W/l/bstone-mod"; cp "$HERE/run-linux.sh" "$W/l/run.sh"; cp "$HERE/icon.png" "$W/l/"; chmod 755 "$W/l/bstone-mod" "$W/l/run.sh"
cp "$2/bstone.exe" "$W/w/bstone-mod.exe"; x86_64-w64-mingw32-strip "$W/w/bstone-mod.exe"; cp "$HERE/icon.ico" "$W/w/"
{ cat "$HERE/linux-header.sh"; tar c --owner=0 --group=0 --numeric-owner --mtime='2026-01-01 UTC' -C "$W/l" . | gzip -9n; } > "$OUT/blake-stone-spy-mod-linux.run"
chmod 755 "$OUT/blake-stone-spy-mod-linux.run"
( cd "$HERE" && makensis -V2 -DSRC="$W/w" -DOUT="$OUT/blake-stone-spy-mod-windows-setup.exe" windows.nsi )
( cd "$OUT" && sha256sum blake-stone-spy-mod-* > SHA256SUMS.txt )
