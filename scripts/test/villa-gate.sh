#!/bin/bash
# Prova che Villa Goldfire si apra solo quando le sei missioni classiche sono finite.
# Uso: bash scripts/test/villa-gate.sh        Deve stampare "BLOCCO VILLA OK".
source "$(dirname "$0")/common.sh"
PROFILE="$OUT_DIR/profile"; mkdir -p "$PROFILE"
F="$PROFILE/bstone_mod_progress.txt"; [ -f "$F" ] && cp "$F" "$OUT_DIR/progress.bak"
ok=1
t() { # nome, missioni gia' finite (maschera), episodio, atteso (si/no)
	echo "MISSIONS $2" > "$F"
	start_xvfb 640 480 2> /dev/null
	unset BSTONE_MOD_START_LEVEL; export BSTONE_MOD_AUTOSTART=$3 BSTONE_MOD_GOD=1 BSTONE_MOD_SKIP_INTRO=1 BSTONE_MOD_WIN_TEST=1
	start_game 640 480 "${RENDERER:-gl_2_0}" 2> /dev/null
	for i in $(seq 1 140); do
		if [ -z "$s" ] && grep -q "fine missione" "$GAME_LOG"; then s=1; sleep 4; shot "villa-gate-$3-$2" > /dev/null; fi
		grep -q "indice 87" "$GAME_LOG" && break
		[ "$i" -gt 90 ] && [ "$4" = no ] && break
		key Return 0.08; sleep 0.3
	done
	stop_game 2> /dev/null; s=
	r=no; grep -q "indice 87" "$GAME_LOG" && r=si
	echo "  $1: villa $r (atteso $4), $(grep -o "missioni finite: .*" "$GAME_LOG" | tail -1)"; [ "$r" = "$4" ] || ok=0
}
t "missione 6 finita, mancano 2 e 4" 21 5 no
t "missione 6 finita per ultima" 31 5 si
t "missione 3 finita per ultima" 59 2 si
[ -f "$OUT_DIR/progress.bak" ] && mv "$OUT_DIR/progress.bak" "$F" || rm -f "$F"
[ "$ok" = 1 ] && echo "BLOCCO VILLA OK" || { echo "BLOCCO VILLA FALLITO"; exit 1; }
