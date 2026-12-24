#!/bin/bash
# Prova gli obiettivi dei livelli della mod con le regole vere del gioco: Ufficiale e timone sul cargo,
# ripetitori e portello sullo scafo, scale della villa, scontro finale con Goldfire.
# Uso: bash scripts/test/objectives.sh        Deve stampare "OBIETTIVI OK".
source "$(dirname "$0")/common.sh"
ok=1
check() { if grep -q "$2" "$GAME_LOG"; then echo "  ok   $1"; else echo "  MANCA $1"; ok=0; fi; }
run() {
	run_once "$@"
	# a volte lo schermo virtuale non e' pronto e SDL non parte: un secondo tentativo
	grep -q "relative mode" "$GAME_LOG" && { ok=1; sleep 2; run_once "$@"; }
	grep -q "^\[ERROR\] (/" "$GAME_LOG" && { grep -A3 "^\[ERROR\] (/" "$GAME_LOG" | head -5; ok=0; }
	return 0
}
run_once() {	# livello, testo che chiude la prova, attesa massima in secondi
	start_xvfb 640 480 2> /dev/null
	export BSTONE_MOD_AUTOSTART=$(($1 / 15)) BSTONE_MOD_START_LEVEL=$1 BSTONE_MOD_SKIP_INTRO=1 BSTONE_MOD_GOD=1 BSTONE_MOD_WORLD_TEST=1 BSTONE_MOD_NO_SHOP=1
	start_game 640 480 "${RENDERER:-gl_2_0}" 2> /dev/null
	for _ in $(seq 1 200); do grep -q "stato del piano" "$GAME_LOG" 2> /dev/null && break; key Return 0.08; sleep 0.3; done
	for _ in $(seq 1 "$3"); do sleep 1; grep -q "$2" "$GAME_LOG" && break; grep -q "^\[ERROR\] (/" "$GAME_LOG" && break; game_running || break; done
	sleep 2
	stop_game 2> /dev/null
	cp "$GAME_LOG" "$OUT_DIR/objectives-$1.log"
}
echo "Hangar (13)"; run 13 "passaggio alla missione successiva" 90
check "portellone, morse e pompa" "comando 1062"; check "conto alla rovescia" "conto alla rovescia, TAKE-OFF"; check "decollo e volo" "navetta arrivata"
echo "Cargo (71)"; run 71 "piano 1 (indice 61)" 60
check "Ufficiale battuto, timone sbloccato" "timone sbloccato 1"; check "arrivo ad Habitat II, piano 1" "piano 1 (indice 61)"
echo "Scafo (86)"; run 86 "piano 1 (indice 76)" 60
check "tre ripetitori spenti, tessera rossa" "ripetitori spenti, tessera rossa 1"; check "arrivo a Satellite Defense, piano 1" "piano 1 (indice 76)"
echo "Villa Goldfire (87, 88, 89)"; run 87 "fine missione: episodio 5 piano 14" 120
check "dal parco alla casa" "piano 13 (indice 88)"; check "dalla casa al tetto" "piano 14 (indice 89)"; check "Goldfire trasformato e battuto" "Goldfire mutato, vita"; check "finale" "fine missione: episodio 5 piano 14"
[ "$ok" = 1 ] && echo "OBIETTIVI OK" || { echo "OBIETTIVI FALLITI (log in out/objectives-*.log)"; exit 1; }
