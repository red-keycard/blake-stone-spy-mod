#!/bin/bash
# Rigenera le mappe della mod in mod/bstone_mod/maps.
# I generatori copiano il blocco dell'ascensore dai livelli originali: li estraiamo dai dati
# del gioco in build/levels (fuori da git, non si committano mai).
# Uso: bash scripts/gen-maps.sh
set -e
source "$(dirname "$0")/config.sh"
check_data_dir
LV="$REPO/build/levels"
if [ ! -f "$LV/level_1.flr" ]; then
	[ -x "$PLAY_DIR/bstone" ] || die "serve il gioco compilato per estrarre i livelli: scripts/build.sh"
	mkdir -p "$LV"
	(cd "$PLAY_DIR" && ./bstone --data_dir "$BSTONE_DATA_DIR" --extract_levels "$LV" > "$OUT_DIR/extract.log" 2>&1) || true
	[ -f "$LV/level_1.flr" ] || die "estrazione dei livelli fallita (out/extract.log)"
fi
MOD="$REPO/mod/bstone_mod"
python3 -I "$REPO/tools/artgen/gen_map.py" "$MOD" "$LV/level_1.flr"
for g in "$REPO"/tools/artgen/levels/gen_*.py; do
	[ -f "$g" ] && python3 -I "$g" "$MOD" "$LV"
done
echo "MAPPE OK"
