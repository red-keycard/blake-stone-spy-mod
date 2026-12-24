#!/bin/bash
# Installa (una volta sola) tutto quello che serve per compilare e provare la mod su Ubuntu.
# Uso: bash scripts/setup-pc.sh
set -e
PKGS=(
	git cmake g++ make pkg-config
	# librerie per la SDL2 interna (video X11/Wayland, audio, input)
	libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxi-dev libxss-dev libxfixes-dev
	libxkbcommon-dev libwayland-dev libdecor-0-dev libegl-dev libgl-dev libgles-dev
	libasound2-dev libpulse-dev libpipewire-0.3-dev libudev-dev libdbus-1-dev libibus-1.0-dev
	libopenal1
	# generatori di mappe e texture
	python3 python3-numpy python3-pil
	# prove automatiche (schermo virtuale, tasti, screenshot)
	xvfb xdotool imagemagick mesa-utils
)
echo "Pacchetti da installare: ${PKGS[*]}"
sudo apt-get update
sudo apt-get install -y "${PKGS[@]}"

echo
node_major=$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)
if [ "$node_major" -lt 22 ]; then
	echo "ATTENZIONE: Pi richiede Node.js 22 o superiore (trovato: $(node --version 2>/dev/null || echo nessuno))."
else
	echo "Node.js $(node --version): ok per Pi."
fi
echo "Fatto. Prossimo passo: bash scripts/build.sh"
