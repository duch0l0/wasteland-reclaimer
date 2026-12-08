"""Настоящие модели оружия из Tripo вместо заглушек weapons.py.

  python3 tools/sprite3d/weapons_tripo.py hunting_rifle lmg boathook [--step concept|model|all] [--redo concept]

Шаги (номера задач — в manifest.json, оплаченный шаг не повторяется):
  concept  text-to-image: эскиз одного предмета сбоку на белом фоне ............ ≈5 кр.
  model    эскиз → модель с текстурой (tripo-v3.1, как у персонажей) ............. 30 кр.
Облегчение и разворот под правило движка (рукоять в 0, ствол −Y, верх +Z) — бесплатно, у себя в Blender
(weapon_fit.py). Папка: art_source/3d/_lib/weapons_src/<id>/{image.png, model.glb, manifest.json}.
id — как "icon" оружия в data/items.json.
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tripo_hero as T  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "art_source/3d/_lib/weapons_src"
STYLE = ("Game asset concept: ONE single object, full side view in profile, pointing to the right, centered, whole "
         "object visible with margin, plain pure white background, no hands, no people, no text, no logos. "
         "Retro-futuristic 1950s America after a nuclear war, like late-1990s isometric post-apocalyptic RPGs: "
         "scavenged, worn, scratched paint, rust, grime, realistic painterly render. Object: ")
WEAPONS = {   # оружие акта I, которого не было в weapon_art.py (там 16 стволов от 05.12)
    "hunting_rifle": "a long bolt-action hunting rifle with a worn walnut stock, a small rusty scope, a leather sling "
                     "and a few cartridges held to the stock with a rubber band.",
    "sledge": "a heavy two-handed sledgehammer: a VERY LONG straight wooden handle, about four times longer than "
              "the big rusty steel head, electrical tape wrapped at the grip end; seen fully from the side.",
    "sharp_scrap": "an improvised blade: a long flat strip of rusty car scrap metal ground to a crude point, the "
                   "handle end wrapped in dirty cloth and wire.",
    "cane": "an old man's simple walking stick: a straight dark wooden cane with a curved crook handle and a worn "
            "rubber tip.",
    "lmg": "a heavy pre-war belt-fed light machine gun with a bipod folded under the barrel, a perforated barrel "
           "shroud, a carrying handle, a box of ammo belt hanging from the side, olive drab paint worn off.",
    "boathook": "a long river boathook: a three-meter grey wooden pole with a rusty iron hook-and-spike head, "
                "a coil of rope tied below the head.",
}


def one(wid, steps, redo=()):
    home = OUT / wid
    home.mkdir(parents=True, exist_ok=True)
    mp = home / "manifest.json"
    m = json.loads(mp.read_text()) if mp.exists() else {}
    for s in redo:
        m.pop(s, None)
    spent = 0
    if "concept" in steps and "concept" not in m:
        tmp = home / "_c"
        res = T.run(["generate", "text-to-image", STYLE + WEAPONS[wid]], out=tmp)
        got = sorted(tmp.rglob("*.png")) + sorted(tmp.rglob("*.jpg"))
        if not got:
            return f"ОШИБКА эскиза {res}"
        shutil.copy(got[0], home / "image.png")      # имена как у weapon_art.py → weapon_fit.py
        shutil.rmtree(tmp, ignore_errors=True)
        m["concept"] = T.task_ids(res)[-1]
        spent += res.get("credits_consumed") or 0
        mp.write_text(json.dumps(m, indent=1))
    if "model" in steps and "model" not in m and (home / "image.png").exists():
        tmp = home / "_m"
        res = T.run(["make", str(home / "image.png"), "--model", "tripo-v3.1"], out=tmp)
        glb = T.first_glb(tmp)
        if not glb:
            return f"ОШИБКА модели {res}"
        shutil.move(str(glb), home / "model.glb")
        shutil.rmtree(tmp, ignore_errors=True)
        m["model"] = T.task_ids(res)[-1]
        spent += res.get("credits_consumed") or 0
        mp.write_text(json.dumps(m, indent=1))
    return f"готово, потрачено {spent}"


if __name__ == "__main__":
    args = sys.argv[1:]
    step = args[args.index("--step") + 1] if "--step" in args else "all"
    redo = args[args.index("--redo") + 1].split(",") if "--redo" in args else []
    keys = [a for a in args if not a.startswith("--") and a not in (step, ",".join(redo))] or list(WEAPONS)
    steps = ("concept", "model") if step == "all" else (step,)
    for k in keys:
        print(k, one(k, steps, redo), flush=True)
