#!/bin/bash
# PROVA PRINCIPALE: il gioco attraversa da solo tutti i piani di tutte le missioni.
# Deve stampare "SOAK OK". Va lanciata dopo OGNI modifica al motore o alle mappe.
# Uso: bash scripts/test/soak.sh [MISSIONE_DI_PARTENZA 0-5] [MAX_ATTESE_DA_5s]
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
	if grep -q "soak: COMPLETATO" "$GAME_LOG"; then result="OK"; break; fi
	if grep -q "^\[ERROR\] (/" "$GAME_LOG"; then result="CRASH"; break; fi  # eccezione del motore (con percorso del sorgente)
	if ! game_running; then result="USCITO"; break; fi
done
stop_game
grep "\[mod\] soak" "$GAME_LOG" | tail -2
if [ "$result" = OK ]; then
	echo "SOAK OK"
else
	grep -A3 "^\[ERROR\] (/" "$GAME_LOG" | head -8
	echo "SOAK FALLITO: $result (log: out/game.log)"
	exit 1
fi
