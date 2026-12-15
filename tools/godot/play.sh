#!/bin/bash
# Запуск Пятнадцатой в Godot: импорт новых моделей, потом окно игры.
#   play.sh                                        — нарисованный город
#   play.sh -- --painted=res://painted/cellars/…   — отдельная сцена (подвалы)
#   play.sh -- --painted=res://painted/laundry     — дом города: откроется город, герой у этого дома
# Одиночный кадр дома — черновик: поправки (двери, вывески, силуэты) записаны в fifteen.json, в нём их нет.
cd "$(dirname "$0")/../../godot" || exit 1
G=~/opt/godot/Godot_v4.8-stable_linux.x86_64
mapfile -d '' -t A < <(python3 - "$@" <<'P'
import json, os, sys
a = sys.argv[1:]
city = json.load(open("painted/fifteen.json"))
parts = {f["scene"] for f in city["frames"]} | {t for t in city["tiles"] if isinstance(t, str)}
k = next((i for i, v in enumerate(a) if v.startswith("--painted=")), None)
if k is None:
    a += ([] if "--" in a else ["--"]) + ["--painted=res://painted/fifteen"]
else:
    n = os.path.basename(a[k])
    if n in parts:
        a[k] = "--painted=res://painted/fifteen"
        s = json.load(open(f"painted/{n}.json")).get("start")
        if s and not any(v.startswith("--start=") for v in a):
            a.insert(k + 1, f"--start={s[0]},{s[1]}")
        print(f"«{n}» — часть города, открываю город", file=sys.stderr)
sys.stdout.write("\0".join(a) + "\0")
P
)
echo "Импорт новых моделей и текстур (первый раз — до пары минут)…"
$G --headless --path . --import > /tmp/wr_godot_import.log 2>&1 || { echo "Импорт упал, журнал: /tmp/wr_godot_import.log"; tail -20 /tmp/wr_godot_import.log; exit 1; }
echo "Открываю окно игры…"
$G --path . "${A[@]}" 2>&1 | tee /tmp/wr_godot_run.log | grep -E "ERROR|SCRIPT ERROR|at:"; exit 0
