#!/bin/bash
# MAIN TEST: the game goes through all the floors of all the missions by itself.
# Must print "SOAK OK". Run it after EVERY change to the engine or the maps.
# Usage: bash scripts/test/soak.sh [STARTING_MISSION 0-5] [MAX_WAITS_OF_5s]
source "$(dirname "$0")/common.sh"
EP=${1:-0}
start_xvfb 640 480
export BSTONE_MOD_AUTOSTART=$EP BSTONE_MOD_LEVEL_SOAK=1 BSTONE_MOD_NO_SHOP=1
start_game 640 480 "${RENDERER:-gl_2_0}"
sleep 8
for _ in 1 2 3 4 5 6 7 8 9 10 11; do key Return 0.15; sleep 1.3; done
result="TIMEOUT"
for _ in $(seq 1 "${2:-110}"); do
	sleep 5
	if grep -q "soak: COMPLETED" "$GAME_LOG"; then result="OK"; break; fi
	if grep -q "^\[ERROR\] (/" "$GAME_LOG"; then result="CRASH"; break; fi  # engine exception (with source path)
	if ! game_running; then result="CLOSED"; break; fi
done
stop_game
grep "\[mod\] soak" "$GAME_LOG" | tail -2
if [ "$result" = OK ]; then
	echo "SOAK OK"
else
	grep -A3 "^\[ERROR\] (/" "$GAME_LOG" | head -8
	echo "SOAK FAILED: $result (log: out/game.log)"
	exit 1
fi
