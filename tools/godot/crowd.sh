#!/bin/bash
# Толпа героев по куску — ОБЯЗАТЕЛЬНО после каждого нового куска (см. godot/scripts/crowd.gd).
#   tools/godot/crowd.sh <локация> X,Y,W,H <выход без .png> [--seed=2 --crowdn=60 --crowdtime=24]
# → _stand.png (все вплотную к вещам), _walk1..3.png (все бегут) и отчёт «на занятом или застряли: 0».
cd "$(dirname "$0")/../../godot" || exit 1
timeout 280 ~/opt/godot/Godot_v4.8-stable_linux.x86_64 --path . -- --novsync --painted=res://painted/$1 --crowd=$2 --crowdout=$3 "${@:4}" 2>&1 |
  grep --line-buffered -E "ТОЛПА|SCRIPT ERROR|at:"
