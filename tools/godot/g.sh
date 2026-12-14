#!/bin/bash
# Godot с потолком памяти: если не хватит, система закроет его, а не редактор рядом. GMEM=7G — потолок.
G=~/opt/godot/Godot_v4.8-stable_linux.x86_64
if systemd-run --user --scope -q true 2>/dev/null; then
	exec systemd-run --user --scope -q -p MemoryMax=${GMEM:-7G} -p MemorySwapMax=1G $G "$@"
fi
exec $G "$@"
