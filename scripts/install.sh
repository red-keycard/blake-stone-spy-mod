#!/bin/bash
# Installa la versione compilata nella cartella di gioco (INSTALL_DIR, default ~/Giochi/bstone)
# e crea i lanciatori nel menu applicazioni. Non tocca mai i dati Steam.
set -e
source "$(dirname "$0")/config.sh"
check_data_dir
[ -x "$PLAY_DIR/bstone" ] || die "manca il gioco compilato: lancia prima scripts/build.sh"
mkdir -p "$INSTALL_DIR/bstone_mod"
# copia in un file temporaneo e poi rinomina: funziona anche se il gioco e' aperto
cp -f "$PLAY_DIR/bstone" "$INSTALL_DIR/bstone-mod.new" && mv -f "$INSTALL_DIR/bstone-mod.new" "$INSTALL_DIR/bstone-mod"
cp -rf "$REPO/mod/bstone_mod/." "$INSTALL_DIR/bstone_mod/"
for kind in mod sviluppo; do
	launcher="$INSTALL_DIR/avvia-blake-stone-$kind.sh"
	extra=""; [ "$kind" = sviluppo ] && extra="export BSTONE_MOD_DEV=1"
	cat > "$launcher" <<EOT
#!/bin/bash
cd "\$(dirname "\$0")"
$extra
exec ./bstone-mod --data_dir "$BSTONE_DATA_DIR" "\$@"
EOT
	chmod +x "$launcher"
done
apps="$HOME/.local/share/applications"; mkdir -p "$apps"
write_desktop() {
	cat > "$apps/$1" <<EOT
[Desktop Entry]
Type=Application
Name=$2
Exec="$3"
Path=$INSTALL_DIR
Terminal=false
Categories=Game;
EOT
}
write_desktop blake-stone-bstone-mod.desktop "Blake Stone (mod)" "$INSTALL_DIR/avvia-blake-stone-mod.sh"
write_desktop blake-stone-bstone-dev.desktop "Blake Stone (mod - sviluppo)" "$INSTALL_DIR/avvia-blake-stone-sviluppo.sh"
echo "INSTALLATO in $INSTALL_DIR ($(md5sum "$INSTALL_DIR/bstone-mod" | cut -c1-12))"
