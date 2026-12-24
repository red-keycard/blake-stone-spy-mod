#!/bin/bash
# Compila il motore e prepara build/play (binario + link alle risorse della mod).
# Uso: bash scripts/build.sh            (compilazione incrementale)
#      CLEAN=1 bash scripts/build.sh    (da zero)
set -e
source "$(dirname "$0")/config.sh"
[ -n "$CLEAN" ] && rm -rf "$BUILD_DIR"
if [ ! -f "$BUILD_DIR/CMakeCache.txt" ]; then
	cmake -S "$REPO/engine" -B "$BUILD_DIR" \
		-DCMAKE_BUILD_TYPE=Release \
		-DBSTONE_INTERNAL_SDL2=ON \
		-DBSTONE_USE_STATIC_LINKING=ON \
		-DCMAKE_INSTALL_PREFIX="$BUILD_DIR/install" > "$OUT_DIR/cmake.log" 2>&1 \
		|| { tail -30 "$OUT_DIR/cmake.log"; die "configurazione cmake fallita (log: out/cmake.log)"; }
fi
if ! cmake --build "$BUILD_DIR" -j "$JOBS" > "$OUT_DIR/build.log" 2>&1; then
	grep -E "error|Error" "$OUT_DIR/build.log" | head -30
	die "compilazione fallita (log completo: out/build.log)"
fi
cmake --install "$BUILD_DIR" > /dev/null
mkdir -p "$PLAY_DIR"
cp -f "$BUILD_DIR/install/bstone" "$PLAY_DIR/bstone.new" && mv -f "$PLAY_DIR/bstone.new" "$PLAY_DIR/bstone"
ln -sfn "$REPO/mod/bstone_mod" "$PLAY_DIR/bstone_mod"
echo "COMPILAZIONE OK: $PLAY_DIR/bstone"
