"""Смотр движений Mixamo на герое: каждый клип из art_source/3d/_lib/mixamo — на Риде, одна сторона, гифка.

  python3 tools/sprite3d/mixamo_review.py [имя,имя|all] [--dir se] [--fps 15] [--jobs 6]

Оружие в руке — по имени клипа (PROP). Выход: docs/previews/mixamo/<клип>.gif (с подписью и временем,
чтобы выбрать кусок @с-по для --anim). Кадры — art_source/3d/hero/reed/_preview/mixamo (в git не идут).
Сами .fbx в git не кладём: лицензия Adobe разрешает их только внутри игры, не как файлы.
"""
import concurrent.futures as cf
import glob
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import build_city as B  # noqa: E402

LIB = B.LIB / "mixamo"
WORK = ROOT / "art_source/3d/hero/reed/_preview/mixamo"
OUT = ROOT / "docs/previews/mixamo"
PROP = {"shotgun_hip": "shotgun", "gunplay": "pistol10", "shooting_gun": "pistol10", "idle_pistol": "pistol10",
        "firing_rifle": "assault_rifle", "idle_rifle": "assault_rifle", "idle_2hand": "assault_rifle",
        "stabbing": "knife", "melee_": "machete", "heavy_swing": "sledge", "toss_grenade": "grenade"}


def prop_of(name):
    return next((w for k, w in PROP.items() if name.startswith(k)), None)


def render_one(name, direction, fps):
    spec = json.loads((ROOT / "data/city_art/hero.json").read_text())["cast"]["reed"]
    home, _, _, _ = B.plan("hero", "reed", dict(spec))
    w = prop_of(name)
    clip = "attack_mx" if w else "idle_mx"
    raw = WORK / "raw" / name
    args = ["--model", home / "rig.glb", "--height", B.height3d(spec), *B.style_args(spec), "--dirs", direction,
            "--fps", fps, "--out", raw, "--clip", f"{clip}:auto@{fps}", "--anim", f"{clip}={LIB / (name + '.fbx')}"]
    if w:
        args += ["--prop", B.LIB / "weapons" / f"{w}.glb"]
    B.blender("render.py", *args)
    return name, clip, raw


def assemble(name, clip, raw, direction, fps):
    from PIL import Image, ImageDraw
    from pack import load_cell
    fr = [load_cell(p) for p in sorted(glob.glob(f"{raw}/{clip}/{direction}/*.png"))]
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for i, f in enumerate(fr):
        bg = Image.new("RGB", f.size, (150, 132, 104))
        bg.paste(f, (0, 0), f)
        bg = bg.resize((bg.width * 2, bg.height * 2), Image.NEAREST)
        d = ImageDraw.Draw(bg)
        d.text((6, 4), f"{name}  {i / fps:4.2f} c", fill=(20, 15, 10))
        out.append(bg.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
    out[0].save(OUT / f"{name}.gif", save_all=True, append_images=out[1:], duration=int(1000 / fps), loop=0)
    return len(fr)


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    names = sorted(Path(p).stem for p in glob.glob(f"{LIB}/*.fbx"))
    if a and not a[0].startswith("--") and a[0] != "all":
        names = a[0].split(",")
    direction, fps, jobs = opt("--dir", "se"), int(opt("--fps", 15)), int(opt("--jobs", 6))
    with cf.ThreadPoolExecutor(jobs) as ex:
        for f in cf.as_completed([ex.submit(render_one, n, direction, fps) for n in names]):
            try:
                n, clip, raw = f.result()
                print(n, assemble(n, clip, raw, direction, fps), "кадров", flush=True)
            except Exception as e:      # один битый клип не останавливает смотр
                print("ОШИБКА", e, flush=True)
