"""Гифки смертей и попаданий на герое: все клипы, что получит двуногий (build_city.DEATHS, hit, hit_heavy)
плюс варианты попадания по персонажам (VARIANTS: сбоку), одна сторона.

  python3 tools/sprite3d/deaths_preview.py render [--dirs se]     # Blender (на сервере): кадры + grade
  python3 tools/sprite3d/deaths_preview.py gif [--dirs se]        # гифки с подписью + общий лист

Кадры — art_source/3d/hero/reed/_preview/deaths (в git не идут); выход — docs/previews/deaths/<клип>.gif
и docs/previews/deaths/_all.png (лист: по ряду на клип).
"""
import glob
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
WORK = ROOT / "art_source/3d/hero/reed/_preview/deaths"
OUT = ROOT / "docs/previews/deaths"
EXTRA = {"hit_side": "mx_hit_side"}          # варианты попадания, которых у Рида нет (он — основной)
TITLE = {"hit": "попадание", "hit_heavy": "сильное попадание", "hit_side": "попадание сбоку (вариант)",
         "die": "смерть", "die_v1": "смерть: в голову", "die_v2": "смерть: навзничь", "die_v3": "смерть: на спину",
         "die_head": "крит: голова", "die_arm": "крит: рука", "die_half": "крит: пополам",
         "die_half_burst": "крит: пополам (очередь)", "die_riddled": "крит: изрешечён", "die_fire": "крит: огонь",
         "die_explosion": "крит: взрыв", "die_laser": "крит: лазер", "die_plasma": "крит: плазма",
         "die_side_l": "крит: вбок влево", "die_side_r": "крит: вбок вправо"}


def clips():
    import build_city as B
    return ["hit", "hit_heavy", *EXTRA, *B.DEATHS]


def render(dirs):
    import build_city as B
    from pack import load_cell
    spec = json.loads((ROOT / "data/city_art/hero.json").read_text())["cast"]["reed"]
    home, args, _, _ = B.plan("hero", "reed", dict(spec))
    for name, src in EXTRA.items():          # кусок и стойка — как у варианта в сборке врагов
        f, span = B.MIXAMO[src]
        args += ["--clip", f"{name}:auto@{B.FPS}",
                 "--anim", f"{name}={B.LIB / 'mixamo' / (f + '.fbx')}:{src}@{span.format(stance='idle')}"]
    common = ["--model", home / "rig.glb", "--height", B.height3d(spec)] + B.style_args(spec)
    raw = WORK / "raw"
    shutil.rmtree(raw, ignore_errors=True)
    shutil.rmtree(WORK / "cells", ignore_errors=True)
    B.render_parallel(common + ["--dirs", dirs, "--gore", "--fps", B.FPS], args, clips(), raw, 6, False)
    for p in glob.glob(f"{raw}/*/*/*.png"):
        q = WORK / "cells" / Path(p).relative_to(raw)
        q.parent.mkdir(parents=True, exist_ok=True)
        load_cell(p).save(q)


def gif(direction):
    from PIL import Image, ImageDraw, ImageFont
    try:                                      # шрифт по умолчанию — без кириллицы (квадратики)
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in clips():
        fs = sorted(glob.glob(f"{WORK}/cells/{name}/{direction}/*.png"))
        if not fs:
            print("нет кадров:", name)
            continue
        out = []
        for i, p in enumerate(fs):
            f = Image.open(p).convert("RGBA")
            bg = Image.new("RGB", f.size, (150, 132, 104))
            bg.paste(f, (0, 0), f)
            bg = bg.resize((bg.width * 2, bg.height * 2), Image.NEAREST)
            ImageDraw.Draw(bg).text((6, 4), f"{TITLE.get(name, name)}  {i / 30:4.2f} c", fill=(20, 15, 10), font=font)
            out.append(bg)
        hold = [out[-1]] * 20                 # смерть — полежать на последнем кадре
        q = [im.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in out + hold]
        q[0].save(OUT / f"{name}.gif", save_all=True, append_images=q[1:], duration=33, loop=0)
        pick = [out[min(len(out) - 1, round(k * (len(out) - 1) / 7))] for k in range(8)]
        w, h = pick[0].width // 2, pick[0].height // 2
        row = Image.new("RGB", (w * 8, h))
        for k, im in enumerate(pick):
            row.paste(im.resize((w, h)), (k * w, 0))
        rows.append(row)
        print(name, len(fs), "кадров")
    if rows:
        sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)))
        y = 0
        for r in rows:
            sheet.paste(r, (0, y))
            y += r.height
        sheet.save(OUT / "_all.png")


if __name__ == "__main__":
    a = sys.argv[1:]
    d = a[a.index("--dirs") + 1] if "--dirs" in a else "se"
    render(d) if a and a[0] == "render" else gif(d.split(",")[0])
