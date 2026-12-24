#!/bin/bash
# Looks at a mod level from a precise point, skipping briefings and trips.
# Usage: bash scripts/test/view.sh NAME LEVEL "x,y,dir" [seconds]     dir: 0 north, 1 east, 2 south, 3 west
# Regenerates the map with the player at that point and restores it at the end.
set -e
source "$(dirname "$0")/common.sh"
NAME=$1; LEVEL=$2; POS=$3
GEN=$(ls "$REPO"/tools/artgen/levels/gen_${LEVEL}_*.py)
MODD="$REPO/mod/bstone_mod"
[ -n "$POS" ] && env "TEST_START_$LEVEL=$POS" NO_VERIFY=1 python3 -I "$GEN" "$MODD" "$REPO/build/levels" > /dev/null
start_xvfb "${W:-1280}" "${H:-720}" 2> /dev/null
export BSTONE_MOD_AUTOSTART=$((LEVEL / 15)) BSTONE_MOD_START_LEVEL=$LEVEL BSTONE_MOD_SKIP_INTRO=1
[ -z "$NO_GOD" ] && export BSTONE_MOD_GOD=1
start_game "${W:-1280}" "${H:-720}" "${RENDERER:-gl_2_0}" 2> /dev/null
for _ in $(seq 1 120); do
	grep -q "floor state" "$GAME_LOG" 2> /dev/null && break
	key Return 0.08
	sleep 0.3
done
sleep "${4:-3}"
[ -n "$KEYS" ] && for k in $KEYS; do key "${k%%:*}" "${k##*:}"; done
[ -n "$AFTER" ] && sleep "$AFTER"
for i in $(seq 1 "${SHOTS:-1}"); do shot "$NAME$([ "${SHOTS:-1}" -gt 1 ] && echo "-$i")"; [ "${SHOTS:-1}" -gt 1 ] && sleep "${EVERY:-1}"; done
stop_game 2> /dev/null
[ -n "$POS" ] && python3 -I "$GEN" "$MODD" "$REPO/build/levels" > /dev/null
exit 0
