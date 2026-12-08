"""Герой → 3D-модель со скелетом Mixamo через Tripo API (официальная утилита tripo-cli).

  python3 tools/sprite3d/tripo_hero.py CITY KEY [--views DIR] [--anims walk,idle,...] [--dry-run]

Каталог героя: art_source/3d/CITY/KEY/
  views/front.png [right.png back.png left.png]  — исходники (ТЗ: docs/art/3d_sources.md)
  manifest.json — номера задач Tripo по шагам. Шаг с номером не повторяется: денег дважды не берём.
  rig.glb       — облегчённая модель со скелетом (Mixamo, rig v1.0 — у него 90+ готовых движений)
  anim/<имя>.glb — купленные движения (покупаем у одного «донора», на остальных переносим в Blender)

Шаги и цена (кредит = $0.01, на 12.2026):
  model     multiview/image → модель H3.1 с текстурой ........ 30
  lowpoly   облегчение до 20 000 треугольников (v2.0) ......... 30
  rig       скелет v1.0, mixamo .............................. 25
  retarget  движение из библиотеки ......................... 10 за штуку
Ключ: ~/.config/tripo/api_key (в чат не вставлять). Регион ov (developers.tripo3d.ai).
"""
import argparse
import json
import os
import shutil
import subprocess
import time
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRIPO = os.path.expanduser("~/.local/bin/tripo")
KEY_FILE = Path("~/.config/tripo/api_key").expanduser()
PRICE = {"model": 30, "lowpoly": 30, "rig": 25, "retarget": 10}
# Короткие имена клипов игры → пресеты библиотеки Tripo (rig v1.0, biped)
PRESETS = {
    "idle": "preset:biped:idle", "walk": "preset:biped:walk", "run": "preset:biped:run",
    "relax": "preset:biped:standing_relax", "look": "preset:biped:look_around",
    "wait": "preset:biped:wait", "scratch": "preset:biped:scratch",
    "fold_arms": "preset:biped:fold_arms", "afraid": "preset:biped:afraid",
    "slash": "preset:biped:slash", "shoot": "preset:biped:shoot", "fire": "preset:biped:fire",
    "box": "preset:biped:box_01", "kick": "preset:biped:front_kick_01",
    "hurt": "preset:biped:hurt", "hit_head": "preset:biped:hit_to_head",
    "hit_body": "preset:biped:hit_to_body_01", "hit_side": "preset:biped:hit_to_side",
    "hit_stomach": "preset:biped:hit_to_stomach", "flee": "preset:biped:flee_01",
    "fall": "preset:biped:fall", "defeat": "preset:biped:defeat_02", "dig": "preset:biped:dig",
}


def env():
    e = dict(os.environ)
    if not KEY_FILE.exists():
        raise SystemExit(f"нет ключа Tripo: {KEY_FILE}")
    e.update(TRIPO_API_KEY=KEY_FILE.read_text().strip(), TRIPO_REGION="ov",
             TRIPO_CLIENT_APP="claude")
    return e


def run(args, out=None, task=True):
    """task=False — служебная команда (balance): без флагов скачивания."""
    cmd = [TRIPO, *args, "--json", "--yes", "--quiet", "--no-open"]
    if out:
        cmd += ["-o", str(out)]
    elif task:
        cmd += ["--no-download"]
    for wait in range(30):   # несколько потоков сразу: Tripo отвечает «concurrency limit» — ждём, не падаем
        r = subprocess.run(cmd, capture_output=True, text=True, env=env())
        if not (r.returncode and "concurrency" in (r.stderr + r.stdout).lower()):
            break
        time.sleep(60)
    if r.returncode:
        raise SystemExit(f"tripo {' '.join(args[:2])}: код {r.returncode}\n{r.stderr[-2000:]}")
    text = r.stdout.strip()
    try:
        return json.loads(text.splitlines()[-1] if "\n" in text and not text.startswith("{") else text)
    except json.JSONDecodeError:
        raise SystemExit(f"не разобрал ответ tripo:\n{text[-2000:]}")


def task_ids(obj, found=None):
    found = [] if found is None else found
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("task_id", "taskId") and isinstance(v, str):
                found.append(v)
            else:
                task_ids(v, found)
    elif isinstance(obj, list):
        for v in obj:
            task_ids(v, found)
    return found


def balance():
    return run(["balance"], task=False)


def first_glb(folder):
    got = sorted(Path(folder).rglob("*.glb"))
    return got[0] if got else None


LOWPOLY_MODEL = "v3.0"   # v2.0 срезал верх головы у 6 из 53 (06.12): модель целая, голову теряло облегчение


def hero(city, key, views=None, anims=(), dry=False, force=(), rig="biped"):
    """rig: biped (Mixamo v1.0) | quadruped | hexapod | aquatic | avian | others — скелет Tripo;
    none — без скелета (роботы, турель): облегчённая модель кладётся в model.glb и двигается целиком."""
    home = ROOT / "art_source/3d" / city / key
    (home / "views").mkdir(parents=True, exist_ok=True)
    if views:
        for p in Path(views).glob("*.png"):
            if p.stem in ("front", "right", "back", "left"):
                shutil.copy(p, home / "views" / p.name)
    mpath = home / "manifest.json"
    m = json.loads(mpath.read_text()) if mpath.exists() else {"retarget": {}}
    for f in force:
        m.pop(f, None)
    order = [v for v in ("front", "right", "back", "left") if (home / "views" / f"{v}.png").exists()]
    if "front" not in order:
        raise SystemExit(f"{home/'views'}: нужен как минимум front.png")
    todo = [s for s in ("model", "lowpoly") + (() if rig == "none" else ("rig",)) if s not in m]
    todo += [f"retarget:{a}" for a in anims if a not in m["retarget"]]
    cost = sum(PRICE[s.split(":")[0]] for s in todo)
    print(f"{key}: шаги {todo or 'все сделаны'}, ≈{cost} кредитов (${cost/100:.2f})")
    if dry or not todo:
        return m
    bal = balance()
    have = bal.get("balance", 0) if isinstance(bal, dict) else 0
    if have < cost:
        raise SystemExit(f"на балансе {have}, нужно ≈{cost}: пополнить developers.tripo3d.ai/billing")

    def save():
        mpath.write_text(json.dumps(m, ensure_ascii=False, indent=1))

    if "model" not in m:
        files = [str(home / "views" / f"{v}.png") for v in order]
        res = run(["make", *files, "--model", "tripo-v3.1"])
        m["model"] = task_ids(res)[-1]
        save()
    if "lowpoly" not in m:
        tmp = home / "_low"
        res = run(["mesh", "decimate", m["model"], "--model", LOWPOLY_MODEL, "--face-limit", "20000"],
                  out=tmp if rig == "none" else None)
        m["lowpoly"] = task_ids(res)[-1]
        glb = first_glb(tmp) if rig == "none" else None
        if glb:
            shutil.move(str(glb), home / "model.glb")
        shutil.rmtree(tmp, ignore_errors=True)
        save()
    if rig != "none" and "rig" not in m:
        tmp = home / "_rig"
        how = ["--model", "v1.0", "--rig-type", "biped", "--spec", "mixamo"] if rig == "biped" else \
            ["--rig-type", rig]          # модель скелета Tripo выберет сама: v2.5 для quadruped, v3.0 для прочих
        res = run(["anim", "rig", m["lowpoly"], *how, "--out-format", "glb"], out=tmp)
        m["rig_type"] = rig
        m["rig"] = task_ids(res)[-1]
        glb = first_glb(tmp)
        if glb:
            shutil.move(str(glb), home / "rig.glb")
        shutil.rmtree(tmp, ignore_errors=True)
        save()
    left = [a for a in anims if a not in m["retarget"]]
    for i in range(0, len(left), 5):  # не больше 5 движений за задачу
        batch = left[i:i + 5]
        tmp = home / "_anim"
        res = run(["anim", "retarget", m["rig"], "--animation", *[PRESETS[a] for a in batch],
                   "--out-format", "glb", "--animate-in-place"], out=tmp)
        tid = task_ids(res)[-1]
        glbs = sorted(tmp.rglob("*.glb"))
        (home / "anim").mkdir(exist_ok=True)
        if len(glbs) == 1:  # одним файлом со всеми клипами
            shutil.move(str(glbs[0]), home / "anim" / ("+".join(batch) + ".glb"))
        else:
            for a, g in zip(batch, glbs):
                shutil.move(str(g), home / "anim" / f"{a}.glb")
        for a in batch:
            m["retarget"][a] = tid
        shutil.rmtree(tmp, ignore_errors=True)
        save()
    return m


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("city")
    ap.add_argument("key")
    ap.add_argument("--views", help="папка с front/right/back[/left].png")
    ap.add_argument("--anims", default="", help="через запятую: " + ",".join(PRESETS))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--rig", default="biped", help="biped|quadruped|hexapod|aquatic|avian|others|none")
    ap.add_argument("--redo", default="", help="переделать шаги (платно!): model,lowpoly,rig")
    a = ap.parse_args()
    anims = [x for x in a.anims.split(",") if x]
    bad = [x for x in anims if x not in PRESETS]
    if bad:
        sys.exit(f"неизвестные движения: {bad}")
    hero(a.city, a.key, a.views, anims, a.dry_run, [x for x in a.redo.split(",") if x], a.rig)
