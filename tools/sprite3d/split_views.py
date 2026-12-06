"""Лист «четыре вида в ряд» → views/ героя для tripo_hero.py.

  python3 tools/sprite3d/split_views.py SHEET.png GROUP KEY      — один лист
  python3 tools/sprite3d/split_views.py --all DIR GROUP           — все листы папки (ключ = имя файла)

Лист: прозрачный (или белый) фон, слева направо — спереди, сзади, слева (смотрит влево), справа (смотрит вправо),
как в art_source/bestiary_four_views/. Фигуры находим по просветам между столбцами.
Выход: art_source/3d/GROUP/KEY/views/{front,back,left,right}.png — квадрат 1024, фигура по центру, низом
к общей линии земли, белое поле (как у Мо). Масштаб у всех видов один: рост не скачет между ракурсами.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ORDER = ("front", "back", "left", "right")
ORDER3 = ("front", "right", "back")   # листы жителей от художника (Загрузки/Жители первого акта): перед, профиль, спина
SIDE = 1024
FILL = .86          # фигура по высоте — такая доля квадрата


def mask(im):
    """Где фигура: по альфе, а если фон непрозрачный — всё, что не залито от краёв листа."""
    if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 250:
        return im.getchannel("A").point(lambda v: 255 if v > 24 else 0)
    # непрозрачный фон (сгенерированные листы — серые): заливка от краёв листа, а не порог по яркости —
    # иначе седина и светлая ткань, близкие к фону, выпадали бы дырами
    from PIL import ImageDraw
    rgb = im.convert("RGB")
    w, h = rgb.size
    key = (255, 0, 255)
    seeds = [(x, y) for x in range(0, w, max(1, w // 40)) for y in (1, h - 2)] + \
            [(x, y) for y in range(0, h, max(1, h // 40)) for x in (1, w - 2)]
    for p in seeds:
        if rgb.getpixel(p) != key:
            ImageDraw.floodfill(rgb, p, key, thresh=24)
    from PIL import ImageChops
    return ImageChops.difference(rgb, Image.new("RGB", rgb.size, key)).convert("L").point(lambda v: 255 if v else 0)


def columns(m, min_gap=6):
    """Отрезки столбцов с фигурами: [(x0, x1)]."""
    w, h = m.size
    px = m.load()
    busy = [any(px[x, y] for y in range(0, h, 2)) for x in range(w)]
    runs, start, gap = [], None, 0
    for x, b in enumerate(busy + [False] * min_gap):
        if b:
            if start is None:
                start = x
            gap = 0
        elif start is not None:
            gap += 1
            if gap >= min_gap:
                runs.append((start, x - gap + 1))
                start, gap = None, 0
    return [r for r in runs if r[1] - r[0] > w * .03]     # отбросить соринки


def split(sheet, group, key):
    src = Image.open(sheet).convert("RGBA")
    g = mask(src)
    im = Image.new("RGB", src.size, (255, 255, 255))
    im.paste(src, mask=g)                                  # на белое поле, как у Мо (фон — по маске)
    runs = columns(g)
    if len(runs) not in (3, 4):
        return f"{sheet.name}: фигур {len(runs)}, а не 3 или 4 — пропущен"
    boxes = []
    for x0, x1 in runs:
        bb = g.crop((x0, 0, x1, im.height)).getbbox()
        boxes.append((x0, bb[1], x1, bb[3]))
    tall = max(b[3] - b[1] for b in boxes)
    k = SIDE * FILL / tall
    ground = int(SIDE * (1 + FILL) / 2)                     # общая линия ступней
    out = ROOT / "art_source" / "3d" / group / key / "views"
    out.mkdir(parents=True, exist_ok=True)
    for name, (x0, y0, x1, y1) in zip(ORDER if len(runs) == 4 else ORDER3, boxes):
        fig = im.crop((x0, y0, x1, y1))
        fig = fig.resize((max(1, round(fig.width * k)), max(1, round(fig.height * k))), Image.LANCZOS)
        sq = Image.new("RGB", (SIDE, SIDE), (255, 255, 255))
        sq.paste(fig, ((SIDE - fig.width) // 2, ground - fig.height))
        sq.save(out / f"{name}.png")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("group")
    ap.add_argument("key", nargs="?")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    sheets = sorted(Path(a.src).glob("*.png")) if a.all else [Path(a.src)]
    bad = []
    for s in sheets:
        err = split(s, a.group, s.stem if a.all else a.key)
        if err:
            bad.append(err)
    print(f"готово {len(sheets) - len(bad)} из {len(sheets)}")
    for b in bad:
        print(" ", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
