#!/bin/bash
# Screenshot del minigioco di volo (cloche con le mani, raffiche, difficolta').
# Uso: bash scripts/test/flight.sh NOME [DIFFICOLTA 0-3]
#   DIFFICOLTA: 0 baby, 1 easy, 2 medium (default), 3 hard
# Salva out/NOME-1.png ... out/NOME-10.png e stampa le righe di debug del volo.
set -e
source "$(dirname "$0")/common.sh"
NAME=${1:?uso: flight.sh NOME [DIFFICOLTA]}
DIFF=${2:-2}
start_xvfb 1920 1080
export BSTONE_MOD_AUTOSTART=0 BSTONE_MOD_START_LEVEL=11 BSTONE_MOD_GOD=1
export BSTONE_MOD_FLIGHT_TEST=0 BSTONE_MOD_FLIGHT_AUTO=1 BSTONE_MOD_FLIGHT_DIFF=$DIFF
start_game 1920 1080 "${RENDERER:-gl_2_0}"
sleep 8
# preme Invio (intro, viaggio, briefing) finche' il log non segna l'inizio del volo
for _ in $(seq 1 60); do
	if grep -q "mod\] volo: difficolta'" "$GAME_LOG" 2>/dev/null; then break; fi
	key Return 0.1
	sleep 0.6
done
grep "\[mod\] volo" "$GAME_LOG" || true
# dieci scatti da 0.5 s: la prima ondata parte dopo 6 s, cosi' si vedono navette e proiettili
for i in $(seq 1 10); do
	shot "$NAME-$i"
	sleep 0.5
done
stop_game
