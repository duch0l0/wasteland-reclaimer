"""Портреты из нарисованных исходников (art_source/3d/CITY/KEY/views/front.png — картинка, по которой строилась
3D-модель): голова и плечи вырезаются, белый фон убирается. Это наш рисованный стиль — без «воска» 3D-рендера.

  python3 tools/portraits_painted.py [CITY …]     → assets/portraits/CITY/KEY.png (256², прозрачный фон)

Кадр: от макушки на 40% роста фигуры, по центру головы (центр непрозрачных пикселей верхней части фигуры).
Рид — art_source/3d/hero/reed/views/front.png → assets/portraits/hero/reed.png.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SKIP = {"bestiary", "props", "_lib"}
SIZE = 256


def cut_background(im):
    """Белый/серый фон листа → прозрачность: заливка от краёв (фигуру внутри не трогаем)."""
    im = im.convert("RGBA")
    w, h = im.size
    seeds = [(x, y) for x in range(0, w, w // 8) for y in (0, h - 1)] + [(x, y) for y in range(0, h, h // 8) for x in (0, w - 1)]
    for s in seeds:
        r, g, b, a = im.getpixel(s)
        if a and min(r, g, b) > 170 and max(r, g, b) - min(r, g, b) < 30:
            ImageDraw.floodfill(im, s, (0, 0, 0, 0), thresh=38)
    a = im.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    im.putalpha(a)
    return im


def portrait(src):
    im = cut_background(Image.open(src))
    a = im.getchannel("A")
    box = a.point(lambda v: 255 if v > 60 else 0).getbbox()
    if not box:
        return None
    x0, top, x1, bot = box
    fh = bot - top
    band = a.crop((x0, top, x1, top + int(fh * 0.12))).point(lambda v: 255 if v > 60 else 0)
    cols = [sum(1 for y in range(band.height) if band.getpixel((x, y))) for x in range(band.width)]
    tot = sum(cols) or 1
    hx = x0 + sum(i * c for i, c in enumerate(cols)) / tot      # центр головы
    side = int(fh * 0.40)
    left = int(hx - side / 2)
    up = top - int(fh * 0.03)
    crop = Image.new("RGBA", (side, side))
    crop.paste(im.crop((left, up, left + side, up + side)), (0, 0))
    return crop.resize((SIZE, SIZE), Image.LANCZOS)


def main():
    cities = sys.argv[1:]
    fronts = sorted(p for p in (ROOT / "art_source/3d").glob("*/*/views/front.png")
                    if p.parts[-4] not in SKIP and (not cities or p.parts[-4] in cities))
    for f in fronts:
        city, key = f.parts[-4], f.parts[-3]
        if city == "hero":
            out = ROOT / "assets/portraits/hero" / f"{key}.png"
        else:
            out = ROOT / "assets/portraits" / city / f"{key}.png"
        img = portrait(f)
        if img is None:
            print("пусто", city, key)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        img.save(out)
    print("портретов:", len(fronts))


if __name__ == "__main__":
    main()
