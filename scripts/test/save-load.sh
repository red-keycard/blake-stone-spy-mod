#!/bin/bash
# Prova salvataggio e caricamento: scafo (86: ripetitori e ossigeno) e hangar (13: morse della nave).
# Uso: bash scripts/test/save-load.sh        Deve stampare "SALVATAGGI OK".
source "$(dirname "$0")/common.sh"
for L in 86 13; do
start_xvfb 640 480 2> /dev/null
export BSTONE_MOD_AUTOSTART=$((L / 15)) BSTONE_MOD_START_LEVEL=$L BSTONE_MOD_SKIP_INTRO=1 BSTONE_MOD_GOD=1 BSTONE_MOD_WORLD_TEST=2 BSTONE_MOD_NO_SHOP=1
start_game 640 480 "${RENDERER:-gl_2_0}" 2> /dev/null
for _ in $(seq 1 200); do grep -q "dopo il salvataggio" "$GAME_LOG" 2> /dev/null && break; grep -q "stato del piano" "$GAME_LOG" || key Return 0.08; sleep 0.3; done
sleep 1; key F3 0.1; sleep 2; key Up 0.1; sleep 1; shot save-load-menu-$L; key Return 0.1
for _ in $(seq 1 20); do sleep 1; grep -q "prova: caricato" "$GAME_LOG" && break; done
sleep 2; shot save-load-$L
stop_game 2> /dev/null
grep "prova:" "$GAME_LOG"
a=$(grep -o "salvato, .*" "$GAME_LOG" | sed 's/salvato, //; s/ossigeno.*//'); b=$(grep -o "caricato, .*" "$GAME_LOG" | sed 's/caricato, //; s/ossigeno.*//')
[ -n "$b" ] && [ "$a" = "$b" ] && echo "  livello $L ok" || { echo "SALVATAGGI FALLITI (livello $L)"; exit 1; }
sleep 2
done
echo "SALVATAGGI OK"
