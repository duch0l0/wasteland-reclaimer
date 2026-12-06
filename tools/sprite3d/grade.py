"""Цветокоррекция 3D-рендера под рисованный стиль («Двор у колодца»): у рендера Blender кожа как глина
и блестит, тени серые и мягкие, контура нет. Здесь — блики приглушены, тени глубже и теплее, лёгкая
S-кривая контраста, контур по краю силуэта и резкость (у портрета — сильнее, в два прохода).

  from grade import grade;  img = grade(img, portrait=True)     # PIL RGBA → RGBA
  python3 tools/sprite3d/grade.py in.png out.png [--portrait]
"""
import sys

from PIL import Image, ImageChops, ImageFilter


def _curve(v):
    x = v / 255
    if x > 0.78:                                   # блики: сжать (пластиковый блеск)
        x = 0.78 + (x - 0.78) * 0.45
    x = x + 0.16 * (x - 0.5) * (1 - abs(2 * x - 1))   # S-кривая: середина контрастнее
    return max(0, min(255, round(x * 255)))


def grade(img, portrait=False):
    img = img.convert("RGBA")
    a = img.getchannel("A")
    rgb = img.convert("RGB")
    rgb = rgb.point([_curve(i) for i in range(256)] * 3)
    # тени теплее и глубже: умножение на тёплый тон с весом по темноте
    lum = rgb.convert("L")
    dark = lum.point(lambda v: max(0, 150 - v) * 255 // 150)
    warm = Image.new("RGB", rgb.size, (176, 140, 110))
    rgb = Image.composite(ImageChops.multiply(rgb, warm), rgb, dark.point(lambda v: v * 6 // 10))
    # резкость в два прохода: мелкая (фактура ткани, морщины) и средняя (черты лица, складки)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.0, percent=110 if portrait else 70, threshold=1))
    if portrait:
        rgb = rgb.filter(ImageFilter.UnsharpMask(radius=3.0, percent=45, threshold=2))
    out = rgb.convert("RGBA")
    out.putalpha(a)
    if not portrait:                               # контур: край силуэта на 1 px темнее
        inner = a.filter(ImageFilter.MinFilter(3))
        edge = ImageChops.subtract(a, inner)
        dk = ImageChops.multiply(out.convert("RGB"), Image.new("RGB", out.size, (95, 78, 62))).convert("RGBA")
        dk.putalpha(a)
        out = Image.composite(dk, out, edge.point(lambda v: v * 7 // 10))
    return out


if __name__ == "__main__":
    grade(Image.open(sys.argv[1]), "--portrait" in sys.argv).save(sys.argv[2])
