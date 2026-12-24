#!/bin/bash
# Tests that Villa Goldfire opens only when the six classic missions are finished.
# Usage: bash scripts/test/villa-gate.sh        Must print "VILLA GATE OK".
source "$(dirname "$0")/common.sh"
PROFILE="$OUT_DIR/profile"; mkdir -p "$PROFILE"
F="$PROFILE/bstone_mod_progress.txt"; [ -f "$F" ] && cp "$F" "$OUT_DIR/progress.bak"
ok=1
t() { # name, missions already finished (mask), episode, expected (yes/no)
	echo "MISSIONS $2" > "$F"
	start_xvfb 640 480 2> /dev/null
	unset BSTONE_MOD_START_LEVEL; export BSTONE_MOD_AUTOSTART=$3 BSTONE_MOD_GOD=1 BSTONE_MOD_SKIP_INTRO=1 BSTONE_MOD_WIN_TEST=1
	start_game 640 480 "${RENDERER:-gl_2_0}" 2> /dev/null
	for i in $(seq 1 140); do
		if [ -z "$s" ] && grep -q "end of mission" "$GAME_LOG"; then s=1; sleep 4; shot "villa-gate-$3-$2" > /dev/null; fi
		grep -q "index 87" "$GAME_LOG" && break
		[ "$i" -gt 90 ] && [ "$4" = no ] && break
		key Return 0.08; sleep 0.3
	done
	stop_game 2> /dev/null; s=
	r=no; grep -q "index 87" "$GAME_LOG" && r=yes
	echo "  $1: villa $r (expected $4), $(grep -o "missions finished: .*" "$GAME_LOG" | tail -1)"; [ "$r" = "$4" ] || ok=0
}
t "mission 6 finished, 2 and 4 missing" 21 5 no
t "mission 6 finished last" 31 5 yes
t "mission 3 finished last" 59 2 yes
[ -f "$OUT_DIR/progress.bak" ] && mv "$OUT_DIR/progress.bak" "$F" || rm -f "$F"
[ "$ok" = 1 ] && echo "VILLA GATE OK" || { echo "VILLA GATE FAILED"; exit 1; }
