#!/bin/bash
# Screenshots of the flight minigame (yoke with hands, bursts, difficulty).
# Usage: bash scripts/test/flight.sh NAME [DIFFICULTY 0-3]
#   DIFFICOLTA: 0 baby, 1 easy, 2 medium (default), 3 hard
# Saves out/NAME-1.png ... out/NAME-10.png and prints the debug lines of the flight.
set -e
source "$(dirname "$0")/common.sh"
NAME=${1:?usage: flight.sh NAME [DIFFICULTY]}
DIFF=${2:-2}
start_xvfb 1920 1080
export BSTONE_MOD_AUTOSTART=0 BSTONE_MOD_START_LEVEL=11 BSTONE_MOD_GOD=1
export BSTONE_MOD_FLIGHT_TEST=0 BSTONE_MOD_FLIGHT_AUTO=1 BSTONE_MOD_FLIGHT_DIFF=$DIFF
start_game 1920 1080 "${RENDERER:-gl_2_0}"
sleep 8
# presses Enter (intro, trip, briefing) until the log shows the start of the flight
for _ in $(seq 1 60); do
	if grep -q "mod\] flight: difficulty" "$GAME_LOG" 2>/dev/null; then break; fi
	key Return 0.1
	sleep 0.6
done
grep "\[mod\] flight" "$GAME_LOG" || true
# ten shots 0.5 s apart: the first wave starts after 6 s, so ships and bullets are visible
for i in $(seq 1 10); do
	shot "$NAME-$i"
	sleep 0.5
done
stop_game
