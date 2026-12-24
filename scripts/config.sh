#!/bin/bash
# Configurazione comune a tutti gli script. Si include con: source "$(dirname "$0")/config.sh"
# Ogni valore si puo' cambiare con una variabile d'ambiente prima di lanciare lo script.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${BUILD_DIR:-$REPO/build/release}"          # compilazione (fuori da git)
PLAY_DIR="${PLAY_DIR:-$REPO/build/play}"               # gioco pronto per le prove
OUT_DIR="${OUT_DIR:-$REPO/out}"                        # screenshot e log delle prove (fuori da git)
BSTONE_DATA_DIR="${BSTONE_DATA_DIR:-$HOME/.steam/debian-installation/steamapps/common/Blake Stone Aliens of Gold/Blake Stone - Aliens of Gold}"
INSTALL_DIR="${INSTALL_DIR:-$HOME/Giochi/bstone}"      # di gioco
JOBS="${JOBS:-2}"                                      # il PC ha 8 GB di RAM: non salire oltre 2
TEST_DISPLAY="${TEST_DISPLAY:-:99}"                    # schermo virtuale per le prove
export BSTONE_DATA_DIR
mkdir -p "$OUT_DIR"

die() { echo "ERRORE: $*" >&2; exit 1; }

check_data_dir() {
	[ -f "$BSTONE_DATA_DIR/VSWAP.BS6" ] || die "dati del gioco non trovati in: $BSTONE_DATA_DIR (imposta BSTONE_DATA_DIR)"
}
