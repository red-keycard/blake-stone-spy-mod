#!/bin/bash
# Tests the objectives of the mod levels with the real rules of the game: Officer and helm on the cargo ship,
# relays and hatch on the hull, villa stairs, final fight with Goldfire.
# Usage: bash scripts/test/objectives.sh        Must print "OBJECTIVES OK".
source "$(dirname "$0")/common.sh"
ok=1
check() { if grep -q "$2" "$GAME_LOG"; then echo "  ok   $1"; else echo "  MISSING $1"; ok=0; fi; }
run() {
	run_once "$@"
	# sometimes the virtual screen is not ready and SDL does not start: one more try
	grep -q "relative mode" "$GAME_LOG" && { ok=1; sleep 2; run_once "$@"; }
	grep -q "^\[ERROR\] (/" "$GAME_LOG" && { grep -A3 "^\[ERROR\] (/" "$GAME_LOG" | head -5; ok=0; }
	return 0
}
run_once() {	# level, text that ends the test, maximum wait in seconds
	start_xvfb 640 480 2> /dev/null
	export BSTONE_MOD_AUTOSTART=$(($1 / 15)) BSTONE_MOD_START_LEVEL=$1 BSTONE_MOD_SKIP_INTRO=1 BSTONE_MOD_GOD=1 BSTONE_MOD_WORLD_TEST=1 BSTONE_MOD_NO_SHOP=1
	start_game 640 480 "${RENDERER:-gl_2_0}" 2> /dev/null
	for _ in $(seq 1 200); do grep -q "floor state" "$GAME_LOG" 2> /dev/null && break; key Return 0.08; sleep 0.3; done
	for _ in $(seq 1 "$3"); do sleep 1; grep -q "$2" "$GAME_LOG" && break; grep -q "^\[ERROR\] (/" "$GAME_LOG" && break; game_running || break; done
	sleep 2
	stop_game 2> /dev/null
	cp "$GAME_LOG" "$OUT_DIR/objectives-$1.log"
}
echo "Hangar (13)"; run 13 "on to the next mission" 90
check "gate, clamps and pump" "control 1062"; check "countdown" "countdown, TAKE-OFF"; check "take-off and flight" "shuttle arrived"
echo "Cargo (71)"; run 71 "floor 1 (index 61)" 60
check "Officer beaten, helm unlocked" "helm unlocked 1"; check "arrival at Habitat II, floor 1" "floor 1 (index 61)"
echo "Hull (86)"; run 86 "floor 1 (index 76)" 60
check "three relays off, red card" "relays off, red card 1"; check "arrival at Satellite Defense, floor 1" "floor 1 (index 76)"
echo "Villa Goldfire (87, 88, 89)"; run 87 "end of mission: episode 5 floor 14" 120
check "from the grounds to the house" "floor 13 (index 88)"; check "from the house to the roof" "floor 14 (index 89)"; check "Goldfire transformed and beaten" "mutated Goldfire, life"; check "ending" "end of mission: episode 5 floor 14"
[ "$ok" = 1 ] && echo "OBJECTIVES OK" || { echo "OBJECTIVES FAILED (log in out/objectives-*.log)"; exit 1; }
