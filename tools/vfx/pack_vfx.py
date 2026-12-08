"""Готовые покадровые эффекты (Unity Labs, CC0) → листы для боя: assets/fx/combat/<ключ>.png + index.json.

  python3 tools/vfx/pack_vfx.py [--src папка_с_tga]      # без --src — из art_source/vfx_src/unity_labs

Исходники (лист «колонки×строки» в имени, напр. Flame02_16x4) хранятся в art_source/vfx_src/unity_labs/ как PNG.
Огненные шары там на чёрном без прозрачности — прозрачность восстанавливается по яркости (чтобы на светлом
песке огонь не выцветал при обычном смешивании). Перекраска: пыль — песочная, плазма — зелёная, лазер — красный.
Каждый кадр обрезается по общей для всех кадров рамке и уменьшается под игру (size — бо́льшая сторона, px).
"""
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art_source/vfx_src/unity_labs"
OUT = ROOT / "assets/fx/combat"

# ключ: исходник, размер, шаг по кадрам, якорь (доля ширины, высоты), перекраска, сплющивание (w, h), петля
EFFECTS = {
    "fire": dict(src="Flame02_16x4", size=110, step=1, anchor=(0.5, 0.93), loop=True),
    "fire2": dict(src="Flame03_16x4", size=110, step=1, anchor=(0.5, 0.93), loop=True),
    "fireball": dict(src="FireBall04_8x8", size=72, step=2, anchor=(0.5, 0.5), black=True, dense=1.9, loop=True),
    "fireball_hot": dict(src="FireBall03_8x8", size=64, step=2, anchor=(0.5, 0.5), black=True, dense=1.4, loop=True),
    "muzzle": dict(src="FireBall03_8x8", size=72, step=4, anchor=(0.1, 0.5), black=True, squash=(1.0, 0.45),
                   frames=16, anchor_out=(0.115, 0.499)),   # 08.12: якорь — начало видимого пламени, не край кадра
                   # (при вытянутой вспышке очереди прозрачный отступ отрывал её от ствола)
    "plasma": dict(src="FireBall03_8x8", size=56, step=2, anchor=(0.5, 0.5), black=True, tint="plasma", loop=True),
    "plasma_splash": dict(src="Explosion00_5x5", size=96, step=1, anchor=(0.5, 0.55), tint="plasma"),
    "laser_hit": dict(src="FireBall03_8x8", size=48, step=4, anchor=(0.5, 0.5), black=True, tint="laser"),
    "dust": dict(src="Explosion01-nofire_5x5", size=72, step=1, anchor=(0.5, 0.7), tint="dust"),
    "smoke": dict(src="WispySmoke02_8x8", size=80, step=2, anchor=(0.5, 0.8), loop=True),
    "explosion_small": dict(src="Explosion00_5x5", size=96, step=1, anchor=(0.5, 0.6)),
}

RAMPS = {   # перекраска по яркости: (яркость 0..1, цвет)
    "plasma": [(0.0, (5, 40, 10)), (0.35, (30, 150, 40)), (0.65, (90, 235, 90)), (0.85, (190, 255, 170)),
               (1.0, (240, 255, 235))],
    "laser": [(0.0, (60, 5, 5)), (0.4, (200, 30, 25)), (0.7, (255, 90, 60)), (0.9, (255, 200, 170)),
              (1.0, (255, 245, 235))],
    "dust": [(0.0, (88, 74, 58)), (0.3, (140, 120, 92)), (0.6, (182, 160, 124)), (1.0, (214, 196, 160))],
}


def _ramp_lut(stops):
    lut = [[], [], []]
    for i in range(256):
        x = i / 255
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= x <= p1:
                k = (x - p0) / (p1 - p0) if p1 > p0 else 0
                for ch in range(3):
                    lut[ch].append(int(c0[ch] + (c1[ch] - c0[ch]) * k))
                break
    return lut


def unblack(img, dense=1.25):
    """Огонь на чёрном (сложение) → цвет с прозрачностью: альфа = ярчайший канал, цвет делится на альфу."""
    rgb = img.convert("RGB")
    r, g, b = rgb.split()
    a = ImageChops.lighter(ImageChops.lighter(r, g), b)
    a = a.point(lambda v: min(255, int(v * dense)))          # чуть плотнее: мягкие края не исчезают на песке
    # деление на альфу по пикселям (без numpy)
    pr, pg, pb, pa = r.load(), g.load(), b.load(), a.load()
    res = Image.new("RGBA", img.size)
    px = res.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            al = pa[x, y]
            if al < 2:
                px[x, y] = (0, 0, 0, 0)
                continue
            k = 255.0 / al
            px[x, y] = (min(255, int(pr[x, y] * k)), min(255, int(pg[x, y] * k)), min(255, int(pb[x, y] * k)), al)
    return res


def tint(img, kind):
    lum = img.convert("L")
    if kind == "dust":                                      # дым взрыва тёмный — пыль светлее
        lum = lum.point(lambda v: min(255, int(40 + v * 2.2)))
    lut = _ramp_lut(RAMPS[kind])
    rgb = Image.merge("RGB", [lum.point(lut[c]) for c in range(3)])
    a = img.getchannel("A")
    if kind == "dust":
        a = a.point(lambda v: int(v * 0.85))
    rgb.putalpha(a)
    return rgb


def cells(sheet, cols, rows):
    w, h = sheet.width // cols, sheet.height // rows
    return [sheet.crop((c * w, r * h, (c + 1) * w, (r + 1) * h)) for r in range(rows) for c in range(cols)]


def import_src(folder):
    """TGA из скачанных архивов → PNG в art_source/vfx_src/unity_labs (только нужные)."""
    SRC.mkdir(parents=True, exist_ok=True)
    need = {e["src"] for e in EFFECTS.values()}
    for p in Path(folder).rglob("*.tga"):
        if p.stem in need:
            Image.open(p).save(SRC / f"{p.stem}.png", optimize=True)
            print("исходник", p.stem)


def build(key, e):
    src = Image.open(SRC / f"{e['src']}.png")
    cols, rows = map(int, re.search(r"_(\d+)x(\d+)$", e["src"]).groups())
    fr = cells(src, cols, rows)[::e.get("step", 1)]
    if e.get("frames"):
        fr = fr[:e["frames"]]
    fr = [unblack(f, e.get("dense", 1.25)) if e.get("black") else f.convert("RGBA") for f in fr]
    if e.get("tint"):
        fr = [tint(f, e["tint"]) for f in fr]
    box = None
    for f in fr:
        bb = f.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
        if bb:
            box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]),
                                          max(box[3], bb[3]))
    W, H = fr[0].size
    ax, ay = e["anchor"]
    ax, ay = ax * W, ay * H
    if box:
        fr = [f.crop(box) for f in fr]
        ax, ay = ax - box[0], ay - box[1]
    sw, sh = e.get("squash", (1.0, 1.0))
    w0, h0 = fr[0].size
    k = e["size"] / max(w0 * sw, h0 * sh)
    tw, th = max(1, round(w0 * sw * k)), max(1, round(h0 * sh * k))
    fr = [f.resize((tw, th), Image.LANCZOS) for f in fr]
    ax, ay = ax * sw * k, ay * sh * k
    n = len(fr)
    gc = min(n, 8)
    gr = (n + gc - 1) // gc
    sheet = Image.new("RGBA", (gc * tw, gr * th))
    for i, f in enumerate(fr):
        sheet.paste(f, ((i % gc) * tw, (i // gc) * th))
    sheet.save(OUT / f"{key}.png", optimize=True)
    anchor = list(e["anchor_out"]) if "anchor_out" in e else [round(ax / tw, 3), round(ay / th, 3)]
    return {"w": tw, "h": th, "n": n, "cols": gc, "anchor": anchor,
            "loop": bool(e.get("loop")), "src": e["src"]}


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--src" in args:
        import_src(args[args.index("--src") + 1])
    keys = [a for a in args if a in EFFECTS] or list(EFFECTS)
    OUT.mkdir(parents=True, exist_ok=True)
    ip = OUT / "index.json"
    index = json.loads(ip.read_text()) if ip.exists() else {}
    for k in keys:
        index[k] = build(k, EFFECTS[k])
        print(k, index[k])
    ip.write_text(json.dumps(index, ensure_ascii=False, indent=1))
    lic = SRC / "LICENSE.txt"
    if not lic.exists():
        lic.write_text("Unity Labs Paris, «Free VFX Image Sequences & Flipbooks» (2016), лицензия CC0 1.0.\n"
                       "https://unity.com/blog/engine-platform/free-vfx-image-sequences-flipbooks\n")
    shutil.copy(lic, OUT / "LICENSE_unity_labs.txt")
