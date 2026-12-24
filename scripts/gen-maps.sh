#!/bin/bash
# Regenerates the mod maps in mod/bstone_mod/maps.
# The generators copy the elevator block from the original levels: they are extracted from the game
# data into build/levels (outside git, never committed).
# Usage: bash scripts/gen-maps.sh
set -e
source "$(dirname "$0")/config.sh"
check_data_dir
LV="$REPO/build/levels"
if [ ! -f "$LV/level_1.flr" ]; then
	[ -x "$PLAY_DIR/bstone" ] || die "the built game is needed to extract the levels: scripts/build.sh"
	mkdir -p "$LV"
	(cd "$PLAY_DIR" && ./bstone --data_dir "$BSTONE_DATA_DIR" --extract_levels "$LV" > "$OUT_DIR/extract.log" 2>&1) || true
	[ -f "$LV/level_1.flr" ] || die "level extraction failed (out/extract.log)"
fi
MOD="$REPO/mod/bstone_mod"
python3 -I "$REPO/tools/artgen/gen_map.py" "$MOD" "$LV/level_1.flr"
for g in "$REPO"/tools/artgen/levels/gen_*.py; do
	[ -f "$g" ] && python3 -I "$g" "$MOD" "$LV"
done
echo "MAPS OK"
