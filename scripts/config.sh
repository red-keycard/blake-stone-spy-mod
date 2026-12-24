#!/bin/bash
# Settings shared by all scripts. Include it with: source "$(dirname "$0")/config.sh"
# Every value can be changed with an environment variable before running the script.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${BUILD_DIR:-$REPO/build/release}"          # build (outside git)
PLAY_DIR="${PLAY_DIR:-$REPO/build/play}"               # game ready for tests
OUT_DIR="${OUT_DIR:-$REPO/out}"                        # test screenshots and logs (outside git)
BSTONE_DATA_DIR="${BSTONE_DATA_DIR:-$HOME/.steam/debian-installation/steamapps/common/Blake Stone Aliens of Gold/Blake Stone - Aliens of Gold}"
INSTALL_DIR="${INSTALL_DIR:-$HOME/Games/bstone}"       # installed game
JOBS="${JOBS:-2}"                                      # parallel build jobs
TEST_DISPLAY="${TEST_DISPLAY:-:99}"                    # virtual screen for tests
export BSTONE_DATA_DIR
mkdir -p "$OUT_DIR"

die() { echo "ERROR: $*" >&2; exit 1; }

check_data_dir() {
	[ -f "$BSTONE_DATA_DIR/VSWAP.BS6" ] || die "game data not found in: $BSTONE_DATA_DIR (set BSTONE_DATA_DIR)"
}
