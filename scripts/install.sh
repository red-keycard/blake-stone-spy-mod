#!/bin/bash
# Installs the built version in the game folder (INSTALL_DIR, default ~/Games/bstone)
# and creates the launchers in the applications menu. Never touches the Steam data.
set -e
source "$(dirname "$0")/config.sh"
check_data_dir
[ -x "$PLAY_DIR/bstone" ] || die "built game missing: run scripts/build.sh first"
mkdir -p "$INSTALL_DIR/bstone_mod"
# copies to a temporary file and then renames: works even while the game is open
cp -f "$PLAY_DIR/bstone" "$INSTALL_DIR/bstone-mod.new" && mv -f "$INSTALL_DIR/bstone-mod.new" "$INSTALL_DIR/bstone-mod"
cp -rf "$REPO/mod/bstone_mod/." "$INSTALL_DIR/bstone_mod/"
for kind in mod dev; do
	launcher="$INSTALL_DIR/start-blake-stone-$kind.sh"
	extra=""; [ "$kind" = dev ] && extra="export BSTONE_MOD_DEV=1"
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
write_desktop blake-stone-bstone-mod.desktop "Blake Stone (mod)" "$INSTALL_DIR/start-blake-stone-mod.sh"
write_desktop blake-stone-bstone-dev.desktop "Blake Stone (mod - dev)" "$INSTALL_DIR/start-blake-stone-dev.sh"
echo "INSTALLED in $INSTALL_DIR ($(md5sum "$INSTALL_DIR/bstone-mod" | cut -c1-12))"
