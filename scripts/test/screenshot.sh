#!/bin/bash
# Starts a game on a floor and saves a screenshot in out/NAME.png (virtual screen test).
# Usage: bash scripts/test/screenshot.sh NAME [GLOBAL_LEVEL]
#   GLOBAL_LEVEL = episode*15 + floor (default 11 = Floor 0 of Mission 1)
#   Useful variables: BSTONE_MOD_GOTO=n (jump to floor n), BSTONE_MOD_NO_WEAPON=1, WAIT=extra seconds'
set -e
source "$(dirname "$0")/common.sh"
NAME=${1:?usage: screenshot.sh NAME [LEVEL]}
LEVEL=${2:-11}
start_xvfb 1920 1080
export BSTONE_MOD_AUTOSTART=$((LEVEL / 15)) BSTONE_MOD_START_LEVEL=$LEVEL BSTONE_MOD_GOD=1
start_game 1920 1080 "${RENDERER:-gl_2_0}"
sleep 10
# 40 presses: with 24 the game stops at the briefing ("Press Enter to begin") and never reaches the level.
for _ in $(seq 1 40); do key Return 0.15; sleep 1.2; done   # intro, trip, briefing, first message (Enter does nothing in game)
sleep "${WAIT:-6}"
game_running || { tail -20 "$GAME_LOG"; die "the game has closed (out/game.log)"; }
shot "$NAME"
stop_game
