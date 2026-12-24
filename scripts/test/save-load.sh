#!/bin/bash
# Tests saving and loading: hull (86: relays and oxygen) and hangar (13: ship clamps).
# Usage: bash scripts/test/save-load.sh        Must print "SAVES OK".
source "$(dirname "$0")/common.sh"
for L in 86 13; do
start_xvfb 640 480 2> /dev/null
export BSTONE_MOD_AUTOSTART=$((L / 15)) BSTONE_MOD_START_LEVEL=$L BSTONE_MOD_SKIP_INTRO=1 BSTONE_MOD_GOD=1 BSTONE_MOD_WORLD_TEST=2 BSTONE_MOD_NO_SHOP=1
start_game 640 480 "${RENDERER:-gl_2_0}" 2> /dev/null
for _ in $(seq 1 200); do grep -q "after the save" "$GAME_LOG" 2> /dev/null && break; grep -q "floor state" "$GAME_LOG" || key Return 0.08; sleep 0.3; done
sleep 1; key F3 0.1; sleep 2; key Up 0.1; sleep 1; shot save-load-menu-$L; key Return 0.1
for _ in $(seq 1 20); do sleep 1; grep -q "test: loaded" "$GAME_LOG" && break; done
sleep 2; shot save-load-$L
stop_game 2> /dev/null
grep "test:" "$GAME_LOG"
a=$(grep -o "saved, .*" "$GAME_LOG" | sed 's/saved, //; s/oxygen.*//'); b=$(grep -o "loaded, .*" "$GAME_LOG" | sed 's/loaded, //; s/oxygen.*//')
[ -n "$b" ] && [ "$a" = "$b" ] && echo "  level $L ok" || { echo "SAVES FAILED (level $L)"; exit 1; }
sleep 2
done
echo "SAVES OK"
