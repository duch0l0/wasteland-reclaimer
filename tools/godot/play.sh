#!/bin/bash
# Запуск Пятнадцатой в Godot: сначала импорт новых моделей, потом окно игры
cd "$(dirname "$0")/../../godot" || exit 1
G=~/opt/godot/Godot_v4.8-stable_linux.x86_64
echo "Импорт новых моделей и текстур (первый раз — до пары минут)…"
$G --headless --path . --import > /tmp/wr_godot_import.log 2>&1 || { echo "Импорт упал, журнал: /tmp/wr_godot_import.log"; tail -20 /tmp/wr_godot_import.log; exit 1; }
echo "Открываю окно игры…"
$G --path . "$@" 2>&1 | tee /tmp/wr_godot_run.log | grep -E "ERROR|SCRIPT ERROR|at:"; exit 0
