"""
Порог между полами (29.10, вокзал: «слишком резкий переход белой плитки и деревянного пола — плинтус»).
Тёмная дубовая планка с латунной кромкой по стыку двух полов в дверном проёме: x_threshold_v — для прохода
по горизонтали (стык вертикальный), x_threshold_h — для прохода по вертикали.

  .venv/bin/python tools/make_threshold.py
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

T = 48


def strip(w, h, vertical):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((74, 50, 34, 255))                                  # тёмный дуб
    n = h if vertical else w
    for i in range(0, n, 7):                                   # волокна
        r = (0, i, w, 1) if vertical else (i, 0, 1, h)
        pygame.draw.rect(s, (60, 40, 27, 255), r)
    edge = [(0, 0, 1, h), (w - 1, 0, 1, h)] if vertical else [(0, 0, w, 1), (0, h - 1, w, 1)]
    for r in edge:                                             # латунная кромка
        pygame.draw.rect(s, (176, 140, 70, 255), r)
    return s


INDEX = os.path.join("assets", "town", "index.json")
index = json.load(open(INDEX, encoding="utf-8"))
for name, img in (("x_threshold_v", strip(8, T, True)), ("x_threshold_h", strip(T, 8, False))):
    pygame.image.save(img, os.path.join(props.PROPS_DIR, name + ".png"))
    index[name] = {"page": None, "rect": None, "size": list(img.get_size()), "made_by": "tools/make_threshold.py"}
    print(name, img.get_size())
with open(INDEX, "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=1)
