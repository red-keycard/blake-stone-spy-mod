#!/bin/bash
# Installs (once) everything needed to build and test the mod on Ubuntu.
# Usage: bash scripts/setup-pc.sh
set -e
PKGS=(
	git cmake g++ make pkg-config
	# libraries for the internal SDL2 (X11/Wayland video, audio, input)
	libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxi-dev libxss-dev libxfixes-dev
	libxkbcommon-dev libwayland-dev libdecor-0-dev libegl-dev libgl-dev libgles-dev
	libasound2-dev libpulse-dev libpipewire-0.3-dev libudev-dev libdbus-1-dev libibus-1.0-dev
	libopenal1
	# map and texture generators
	python3 python3-numpy python3-pil
	# automatic tests (virtual screen, keys, screenshots)
	xvfb xdotool imagemagick mesa-utils
)
echo "Packages to install: ${PKGS[*]}"
sudo apt-get update
sudo apt-get install -y "${PKGS[@]}"

echo "Done. Next step: bash scripts/build.sh"
