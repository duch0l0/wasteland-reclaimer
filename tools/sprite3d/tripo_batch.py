"""Модели со скелетом для жителей городов пачкой: лист художника → views → Tripo (tripo_hero.py).

  python3 tools/sprite3d/tripo_batch.py fifteen baker [--dry-run]

Листы: art_source/cities/fifteen/<ключ>.png и ~/Загрузки/Жители первого акта/*/<Имя>.png (имя = "name" в cast).
Один человек под несколькими ключами (Искра и iskra_out, Эймос в Пятнадцатой и в Бейкере) — модель покупается
один раз, остальным ключам копируются rig.glb, hand_prop.json и manifest.json. Готовые (есть rig.glb) пропускаются.
≈85 кредитов за модель; перед запуском печатает, сколько моделей и кредитов.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = Path("~/Загрузки/Жители первого акта").expanduser()
ALIAS = {"Эймос Рид": "Дед Эймос Рид"}       # в Пятнадцатой похищенный дед — тот же человек


def sheets():
    out = {p.stem: p for p in ART.glob("*/*.png")}
    return out


def plan(cities):
    by_name = sheets()
    jobs = {}                                  # имя → [(город, ключ, лист)]
    lost = []
    for city in cities:
        cast = json.loads((ROOT / "data" / "city_art" / f"{city}.json").read_text())["cast"]
        for key, s in cast.items():
            if not isinstance(s, dict) or s.get("rig") != "biped" or s.get("kind") == "enemy":
                continue
            own = ROOT / "art_source" / "cities" / city / f"{key}.png"
            name = ALIAS.get(s["name"], s["name"])
            sheet = by_name.get(name) or (own if own.exists() else None)
            if sheet is None:
                lost.append(f"{city}/{key} ({s['name']})")
                continue
            jobs.setdefault(name, []).append((city, key, sheet))
    return jobs, lost


def home(city, key):
    return ROOT / "art_source" / "3d" / city / key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cities", nargs="+")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="купить не больше стольких моделей и остановиться")
    ap.add_argument("--shard", help="i/n — взять каждого n-го человека, начиная с i (несколько потоков сразу)")
    a = ap.parse_args()
    jobs, lost = plan(a.cities)
    if a.shard:
        i, n = map(int, a.shard.split("/"))
        jobs = {name: g for j, (name, g) in enumerate(jobs.items()) if j % n == i}
    todo = {n: g for n, g in jobs.items() if not any((home(c, k) / "rig.glb").exists() for c, k, _ in g)}
    print(f"людей {len(jobs)}, купить моделей {len(todo)} ≈ {len(todo) * 85} кредитов; без рисунка: {len(lost)}")
    for x in lost:
        print("  нет листа:", x)
    if a.dry_run:
        for n, g in todo.items():
            print(" ", n, "→", ", ".join(f"{c}/{k}" for c, k, _ in g))
        return
    py = sys.executable
    bought = 0
    for n, g in jobs.items():
        done = next(((c, k) for c, k, _ in g if (home(c, k) / "rig.glb").exists()), None)
        if not done and a.limit and bought >= a.limit:
            left = sum(1 for m, gg in jobs.items() if not any((home(c, k) / "rig.glb").exists() for c, k, _ in gg))
            print(f"ПАУЗА: куплено {bought}, осталось {left} моделей ≈ {left * 85} кредитов", flush=True)
            break
        if not done:
            c, k, sheet = g[0]
            if not (home(c, k) / "views" / "front.png").exists():
                subprocess.run([py, str(ROOT / "tools/sprite3d/split_views.py"), str(sheet), c, k])
                if not (home(c, k) / "views" / "front.png").exists():
                    print("НЕ ВЫШЛО (лист не разрезался):", n, c, k, flush=True)
                    continue
            r = subprocess.run([py, str(ROOT / "tools/sprite3d/tripo_hero.py"), c, k])
            if r.returncode or not (home(c, k) / "rig.glb").exists():
                print("НЕ ВЫШЛО:", n, c, k, flush=True)
                continue
            done = (c, k)
            bought += 1
            print("готово:", n, f"{c}/{k}", flush=True)
        src = home(*done)
        for c, k, _ in g:
            dst = home(c, k)
            if (c, k) != done and not (dst / "rig.glb").exists():
                dst.mkdir(parents=True, exist_ok=True)
                for f in ("rig.glb", "hand_prop.json", "manifest.json"):
                    if (src / f).exists():
                        shutil.copy2(src / f, dst / f)
                print("  копия:", f"{c}/{k}", "←", f"{done[0]}/{done[1]}", flush=True)


if __name__ == "__main__":
    main()
