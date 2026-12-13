#!/bin/bash
# Снимок сцены Godot: tools/godot/shot.sh out.png [x,y] [zoom] — сначала проверка скриптов без окна
cd "$(dirname "$0")/../../godot"
G=~/opt/godot/Godot_v4.8-stable_linux.x86_64
err=$(timeout 30 $G --headless --path . -- --shot=/dev/null 2>&1 | grep -A2 "SCRIPT ERROR\|Parse Error" | head -8)
[ -n "$err" ] && { echo "$err"; exit 1; }
args=(--shot="$(realpath -m "$1")")
[ -n "$2" ] && args+=(--at="$2")
[ -n "$3" ] && args+=(--zoom="$3")
args+=("${@:4}")
timeout 120 $G --path . -- "${args[@]}" 2>&1 | grep -E "SHOT|SCRIPT ERROR"
