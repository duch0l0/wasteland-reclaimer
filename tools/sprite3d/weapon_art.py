"""Картинки оружия для Tripo (профиль, наш рисованный стиль) → модели → _lib/weapons/<id>.glb.

  python3 tools/sprite3d/weapon_art.py images [id …]   — картинки (banana_pro, 15 кр.), стиль словами (образец-картинка переносил в кадр самого Рида)
  python3 tools/sprite3d/weapon_art.py models [id …]   — модели по картинкам (v3.1, 30 кр.)
Без id — весь список ACT1. Готовое не переделывается (есть файл — пропуск).
Папка: art_source/3d/_lib/weapons_src/<id>/ {image.png, model.glb}; нормировка под правило weapons.py — weapon_fit.py.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art_source/3d/_lib/weapons_src"
STYLE = ROOT / "art_source/3d/hero/reed/views/front.png"
TRIPO = os.path.expanduser("~/.local/bin/tripo")

ACT1 = {
    "pistol": "a crude homemade pipe pistol: a steel water pipe barrel, a coil spring, a wooden grip wrapped in electrical tape",
    "pistol10": "a worn military 10mm semi-automatic pistol, dark steel, scratched, well oiled",
    "grenade": "an improvised hand grenade made from a tin can with a fuse and wire binding",
    "bottle": "a Molotov cocktail: a glass bottle with fuel and a rag stuffed in the neck",
    "shotgun": "a worn pump-action shotgun with a wooden stock and pump, scratched dark steel",
    "assault_rifle": "a worn pre-war assault rifle with a wooden stock and a curved magazine",
    "knife": "a military combat knife with a dark blued blade and a ribbed handle",
    "machete": "a wide rusty machete with a wooden handle wrapped in cord",
    "sawedoff": "a double-barrel sawed-off shotgun, barrels cut short with a hacksaw, wooden grip taped",
    "smg": "a short compact submachine gun with a folding stock and a straight magazine, worn",
    "sniper": "a military bolt-action sniper rifle with a long scope and a wooden stock",
    "flamer": "a makeshift flamethrower: a gas cylinder tank, a rubber hose and a metal nozzle with a pilot flame burner",
    "laser_pistol": "a retro-futuristic laser pistol with a glowing red emitter lens, ribbed cooling fins and an energy cell, worn",
    "throw_knife": "a balanced throwing knife, one piece of steel, cord-wrapped grip",
    "spear": "a makeshift spear: a rebar shaft sharpened at the tip and wrapped with electrical tape for a grip",
    "pulse_grenade": "a retro-futuristic EMP pulse grenade: a metal cylinder with blue glowing rings and a pin",
}
PROMPT = ("Hand-painted game prop illustration in a gritty post-apocalyptic painterly style (visible oil brushwork, "
          "muted warm palette, rust, dust and scratches, like a concept-art painting, not a photo). "
          "A single object only: {desc}. Strictly orthographic SIDE VIEW, "
          "lying horizontally, {point}, the whole object in frame and centered, filling about 80% of the width. "
          "Nothing else: no hands, no people, no text, no floor shadow. Plain pure white background, even soft light.")


def env():
    e = dict(os.environ, TRIPO_REGION="ov")
    e["TRIPO_API_KEY"] = Path("~/.config/tripo/api_key").expanduser().read_text().strip()
    return e


def run(args, out):
    r = subprocess.run([TRIPO, *args, "-o", str(out), "--yes", "--json", "--no-open"], capture_output=True,
                       text=True, env=env())
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return {"error": (r.stdout + r.stderr)[-400:]}


def image(wid):
    d = SRC / wid
    if (d / "image.png").exists():
        return wid, "есть"
    d.mkdir(parents=True, exist_ok=True)
    point = "the grip on the left, the barrel / blade / tip pointing to the RIGHT" \
        if "grenade" not in wid and wid != "bottle" else "the top / fuse pointing to the RIGHT"
    res = run(["generate", "text-to-image", "--model", "banana_pro", PROMPT.format(desc=ACT1[wid], point=point)],
              d / "_tripo")
    files = list((d / "_tripo").rglob("generated_image.png"))
    if files:
        files[0].rename(d / "image.png")
        return wid, f"ok {res.get('credits_consumed')}"
    return wid, f"ОШИБКА {res}"


def model(wid):
    d = SRC / wid
    if (d / "model.glb").exists():
        return wid, "есть"
    if not (d / "approved").exists():          # картинку сначала смотрят глазами: модель — 30 кр.
        return wid, "картинка не одобрена (touch approved)"
    res = run(["make", str(d / "image.png"), "--model", "tripo-v3.1"], d / "_model")
    files = list((d / "_model").rglob("model.glb"))
    if files:
        files[0].rename(d / "model.glb")
        return wid, f"ok {res.get('credits_consumed')}"
    return wid, f"ОШИБКА {res}"


if __name__ == "__main__":
    step, ids = sys.argv[1], sys.argv[2:] or list(ACT1)
    fn = {"images": image, "models": model}[step]
    with ThreadPoolExecutor(2) as ex:
        for wid, msg in ex.map(fn, ids):
            print(wid, msg, flush=True)
