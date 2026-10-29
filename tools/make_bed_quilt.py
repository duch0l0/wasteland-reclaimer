"""
Кровать Роуз с лоскутным одеялом (29.10, автор: «не понятно, что это» — одеяло было плоским прямоугольником
поверх всей кровати и закрывало подушки и спинки). Теперь одеяло — сама постель кровати: оливковое покрывало
спрайта перекрашивается в лоскуты, светотень и складки остаются от исходного рисунка; подушки, простыня и
резные спинки не трогаются.

  .venv/bin/python tools/make_bed_quilt.py
"""
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))
from src import props  # noqa: E402

PATCH = [(176, 72, 64), (70, 104, 150), (196, 160, 80), (92, 126, 76), (150, 84, 120), (200, 120, 70)]
SIDE = 7                                               # лоскут 7×7 px


def blanket(c):
    """Пиксель покрывала (163,160,125 и тени): R≈G, синего меньше; не белая простыня и не дерево (R≫G)."""
    r, g, b, a = c
    return a > 0 and abs(r - g) < 12 and r - b > 22 and 90 < r < 200   # серо-оливковый: R≈G, синего меньше


src = props.pack_image("pk:west/west_2_005")
out = src.copy()
w, h = src.get_size()
cells = [(x, y) for y in range(h) for x in range(w) if blanket(src.get_at((x, y)))]
y0 = min(y for _, y in cells)
x0 = min(x for x, _ in cells)
base = sum(max(src.get_at(p)[:3]) for p in cells) / len(cells)
for x, y in cells:
    c = src.get_at((x, y))
    k = max(c[:3]) / base                              # светотень исходного покрывала
    i, j = (x - x0) // SIDE, (y - y0) // SIDE
    pr = PATCH[(i * 2 + j * 3) % len(PATCH)]
    if (x - x0) % SIDE == 0 or (y - y0) % SIDE == 0:   # шов между лоскутами
        k *= 0.72
    out.set_at((x, y), tuple(min(255, int(v * k)) for v in pr) + (c[3],))
name = "x_bed_quilt"
pygame.image.save(out, os.path.join(props.PROPS_DIR, name + ".png"))
INDEX = os.path.join("assets", "town", "index.json")
index = json.load(open(INDEX, encoding="utf-8"))
index[name] = {"page": None, "rect": None, "size": [w, h], "made_by": "tools/make_bed_quilt.py"}
with open(INDEX, "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=1)
print(name, (w, h), "пикселей покрывала", len(cells))
