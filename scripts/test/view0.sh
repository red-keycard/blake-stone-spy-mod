#!/bin/bash
# Come view.sh, ma per il livello 0 (generatore gen_map.py).  Uso: bash scripts/test/view0.sh NOME "x,y,dir" [secondi]
set -e
source "$(dirname "$0")/common.sh"
G="python3 -I $REPO/tools/artgen/gen_map.py $REPO/mod/bstone_mod $REPO/build/levels/level_1.flr"
[ -n "$2" ] && TEST_START="$2" $G > /dev/null
start_xvfb "${W:-1280}" "${H:-720}" 2> /dev/null
export BSTONE_MOD_AUTOSTART=0 BSTONE_MOD_START_LEVEL=11 BSTONE_MOD_SKIP_INTRO=1 BSTONE_MOD_GOD=1
start_game "${W:-1280}" "${H:-720}" "${RENDERER:-gl_2_0}" 2> /dev/null
for _ in $(seq 1 120); do grep -q "stato del piano" "$GAME_LOG" 2> /dev/null && break; key Return 0.08; sleep 0.3; done
sleep "${3:-3}"; shot "$1"; stop_game 2> /dev/null
[ -n "$2" ] && $G > /dev/null
exit 0
