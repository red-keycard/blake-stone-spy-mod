#!/bin/bash
# Starts the version just built (build/play) on screen, to try it by hand.
# Usage: bash scripts/play.sh [bstone options]   e.g. BSTONE_MOD_DEV=1 bash scripts/play.sh
source "$(dirname "$0")/config.sh"
check_data_dir
[ -x "$PLAY_DIR/bstone" ] || die "built game missing: run scripts/build.sh first"
cd "$PLAY_DIR" && exec ./bstone --data_dir "$BSTONE_DATA_DIR" "$@"
