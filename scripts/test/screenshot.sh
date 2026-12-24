#!/bin/bash
# Avvia una partita in un piano e salva uno screenshot in out/NOME.png (prova a schermo virtuale).
# Uso: bash scripts/test/screenshot.sh NOME [LIVELLO_GLOBALE]
#   LIVELLO_GLOBALE = episodio*15 + piano (default 11 = Piano 0 della Missione 1)
#   Variabili utili: BSTONE_MOD_GOTO=n (salta al piano n), BSTONE_MOD_NO_WEAPON=1, WAIT=secondi in piu'
set -e
source "$(dirname "$0")/common.sh"
NAME=${1:?uso: screenshot.sh NOME [LIVELLO]}
LEVEL=${2:-11}
start_xvfb 1920 1080
export BSTONE_MOD_AUTOSTART=$((LEVEL / 15)) BSTONE_MOD_START_LEVEL=$LEVEL BSTONE_MOD_GOD=1
start_game 1920 1080 "${RENDERER:-gl_2_0}"
sleep 10
# 40 pressioni: con 24 il gioco si ferma sul briefing ("Press Enter to begin") e non arriva al livello.
for _ in $(seq 1 40); do key Return 0.15; sleep 1.2; done   # intro, viaggio, briefing, messaggio d'inizio (Invio in gioco non fa nulla)
sleep "${WAIT:-6}"
game_running || { tail -20 "$GAME_LOG"; die "il gioco si e' chiuso (out/game.log)"; }
shot "$NAME"
stop_game
