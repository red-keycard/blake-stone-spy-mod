#!/bin/bash
# Prova gli ascensori della villa come un giocatore: cammina alla porta, SPAZIO, entra (tastiera vera, niente teletrasporto).
# Uso: bash scripts/test/elevators.sh        Deve stampare "ASCENSORI OK".
D="$(dirname "$0")"; ok=1
t() { # livello, partenza, indice atteso
	W=640 H=480 KEYS="w:2 space:0.4 w:2.5" AFTER=7 SHOTS=1 bash "$D/view.sh" "ascensore-$1" "$1" "$2" 2 > /dev/null 2>&1
	sleep 1
	if grep -q "passaggio\|indice $3" "$D/../../out/game.log"; then echo "  ok   da $1 a $3"; else echo "  MANCA da $1 a $3"; ok=0; fi
}
t 87 "58,8,0" 88
t 88 "4,5,0" 89
[ "$ok" = 1 ] && echo "ASCENSORI OK" || { echo "ASCENSORI FALLITI"; exit 1; }
