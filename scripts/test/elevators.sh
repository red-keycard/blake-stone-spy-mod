#!/bin/bash
# Tests the villa elevators like a player: walks to the door, SPACE, goes in (real keyboard, no teleport).
# Usage: bash scripts/test/elevators.sh        Must print "ELEVATORS OK".
D="$(dirname "$0")"; ok=1
t() { # level, start, expected index
	W=640 H=480 KEYS="w:2 space:0.4 w:2.5" AFTER=7 SHOTS=1 bash "$D/view.sh" "elevator-$1" "$1" "$2" 2 > /dev/null 2>&1
	sleep 1
	if grep -q "moving to\|index $3" "${OUT_DIR:-$D/../../out}/game.log"; then echo "  ok   from $1 to $3"; else echo "  MISSING from $1 to $3"; ok=0; fi
}
t 87 "58,8,0" 88
t 88 "4,5,0" 89
[ "$ok" = 1 ] && echo "ELEVATORS OK" || { echo "ELEVATORS FAILED"; exit 1; }
