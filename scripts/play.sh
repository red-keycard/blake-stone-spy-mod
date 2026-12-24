#!/bin/bash
# Avvia la versione appena compilata (build/play) a schermo, per provarla a mano.
# Uso: bash scripts/play.sh [opzioni bstone]   es. BSTONE_MOD_DEV=1 bash scripts/play.sh
source "$(dirname "$0")/config.sh"
check_data_dir
[ -x "$PLAY_DIR/bstone" ] || die "manca il gioco compilato: lancia prima scripts/build.sh"
cd "$PLAY_DIR" && exec ./bstone --data_dir "$BSTONE_DATA_DIR" "$@"
