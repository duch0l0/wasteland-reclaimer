"""
Ковёр нужного размера из ковра набора 2×2 «девятью кусками»: углы с орнаментом как есть, кайма и середина
повторяются. Масштаб не трогаем — пиксели того же размера, что у остальной мебели.

  .venv/bin/python tools/make_rug.py
"""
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

T = 48
RUGS = {  # имя файла: (картинка набора, ширина и высота в клетках, кромка куска в пикселях)
    "x_rug_lounge": ("pk:lhotel/p2/10,12,2,2", 4, 2, 30),   # холл мотеля Бейкера: под креслами и столиком
    "x_rug_red_lounge": ("pk:west/west_2_060", 4, 2, 24),   # холл «Замка» Спрингера: под диваном, креслами и столиком
}


def nine(src, w, h, b):
    sw, sh = src.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    def tile(rect, dst):                                    # повтор куска по прямоугольнику dst
        piece = src.subsurface(rect)
        for x in range(dst.x, dst.right, piece.get_width()):
            for y in range(dst.y, dst.bottom, piece.get_height()):
                out.blit(piece, (x, y), (0, 0, min(piece.get_width(), dst.right - x), min(piece.get_height(), dst.bottom - y)))
    cw, ch = sw - 2 * b, sh - 2 * b
    tile((b, b, cw, ch), pygame.Rect(b, b, w - 2 * b, h - 2 * b))           # середина
    tile((b, 0, cw, b), pygame.Rect(b, 0, w - 2 * b, b))                    # кайма сверху
    tile((b, sh - b, cw, b), pygame.Rect(b, h - b, w - 2 * b, b))           # снизу
    tile((0, b, b, ch), pygame.Rect(0, b, b, h - 2 * b))                    # слева
    tile((sw - b, b, b, ch), pygame.Rect(w - b, b, b, h - 2 * b))           # справа
    for sx, sy, dx, dy in ((0, 0, 0, 0), (sw - b, 0, w - b, 0), (0, sh - b, 0, h - b), (sw - b, sh - b, w - b, h - b)):
        out.blit(src, (dx, dy), (sx, sy, b, b))                             # углы
    return out


import json  # noqa: E402

INDEX = os.path.join("assets", "town", "index.json")          # реестр размеров своих картинок (props.info)
index = json.load(open(INDEX, encoding="utf-8"))
for name, (img, cw, chh, b) in RUGS.items():
    src = props.pack_image(img)
    pygame.image.save(nine(src, cw * T, chh * T, b), os.path.join(props.PROPS_DIR, name + ".png"))
    index[name] = {"page": None, "rect": None, "size": [cw * T, chh * T], "made_by": "tools/make_rug.py"}
    print(name, cw, "×", chh)
with open(INDEX, "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=1)
