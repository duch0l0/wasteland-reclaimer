"""Исключить из вклейки многоугольники (то, что целиком нарисует другой кусок): они остаются в заготовке как фон.

  .venv/bin/python -I tools/godot/zone_minus.py <кусок> "x,y x,y …;x,y …" [--k=1.36]
Координаты — px заготовки <кусок>_in.png, делённые на k (1.36 — если смотреть снимок шириной 2000).
"""
import os
import sys

import pygame

a = [v for v in sys.argv[1:] if not v.startswith("--")]
k = next((float(v[4:]) for v in sys.argv if v.startswith("--k=")), 1.36)
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "godot", "painted", ".src", a[0] + "_zone.png")
im = pygame.image.load(f)
for p in a[1].split(";"):
    pygame.draw.polygon(im, (0, 0, 0), [tuple(round(float(v) * k) for v in q.split(",")) for q in p.split()])
pygame.image.save(im, f)
