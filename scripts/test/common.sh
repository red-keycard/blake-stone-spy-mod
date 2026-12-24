#!/bin/bash
# Funzioni per le prove automatiche: schermo virtuale, avvio del gioco, tasti, screenshot.
# Si include con: source "$(dirname "$0")/common.sh"
source "$(dirname "${BASH_SOURCE[0]}")/../config.sh"
export DISPLAY="$TEST_DISPLAY"
GAME_LOG="$OUT_DIR/game.log"

for tool in Xvfb xdotool import; do
	command -v "$tool" > /dev/null || die "manca $tool: lancia scripts/setup-pc.sh"
done

stop_game() {
	pkill -9 -f "bstone --data_dir" 2> /dev/null || true
	sleep 0.5
}

# start_xvfb LARGHEZZA ALTEZZA
start_xvfb() {
	pkill -9 -f "Xvfb $TEST_DISPLAY" 2> /dev/null || true
	sleep 0.5
	rm -f "/tmp/.X${TEST_DISPLAY#:}-lock"
	Xvfb "$TEST_DISPLAY" -screen 0 "${1:-1920}x${2:-1080}x24" > "$OUT_DIR/xvfb.log" 2>&1 &
	sleep 1.5
}

# start_game LARGHEZZA ALTEZZA RENDERER [altre opzioni bstone]
# Le variabili BSTONE_MOD_* esportate prima vengono passate al gioco.
start_game() {
	local w=$1 h=$2 r=$3; shift 3
	check_data_dir
	[ -x "$PLAY_DIR/bstone" ] || die "manca il gioco compilato: scripts/build.sh"
	stop_game
	mkdir -p "$OUT_DIR/profile"
	(cd "$PLAY_DIR" && BSTONE_MOD_DEBUG="$OUT_DIR/mod-debug.log" setsid ./bstone --data_dir "$BSTONE_DATA_DIR" \
		--profile_dir "$OUT_DIR/profile" --vid_renderer "$r" --vid_width "$w" --vid_height "$h" \
		--vid_is_widescreen 1 --no_screens --cheats "$@" > "$GAME_LOG" 2>&1 < /dev/null &)
}

# key TASTO [secondi_premuto] [ripetizioni]
key() {
	local win
	win=$(xdotool search --name BStone 2> /dev/null | head -1)
	[ -n "$win" ] && xdotool windowfocus "$win" 2> /dev/null
	for _ in $(seq "${3:-1}"); do
		xdotool keydown "$1"; sleep "${2:-0.12}"; xdotool keyup "$1"; sleep 0.25
	done
}

# shot NOME  -> out/NOME.png
shot() {
	import -window root "$OUT_DIR/$1.png"
	echo "screenshot: out/$1.png"
}

game_running() { pgrep -f "bstone --data_dir" > /dev/null; }
