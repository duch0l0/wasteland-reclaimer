"""Стереть мелочь, которую художник добавил от себя: овал закрывается соседней землёй с мягким краем.
  .venv/bin/python -I tools/godot/fixes/clone.py <вход.png> <выход.png> cx,cy,rx,ry,dx,dy …   (px картинки; dx,dy — откуда брать)"""
import sys

import pygame

im = pygame.image.load(sys.argv[1])
for a in sys.argv[3:]:
    cx, cy, rx, ry, dx, dy = map(int, a.split(","))
    src = im.copy()
    for y in range(max(0, cy - ry), min(im.get_height(), cy + ry)):
        for x in range(max(0, cx - rx), min(im.get_width(), cx + rx)):
            q = (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) ** .5
            if q < 1:
                t = min(1, (1 - q) / .25)
                p, s = im.get_at((x, y)), src.get_at((x + dx, y + dy))
                im.set_at((x, y), tuple(round(p[i] + (s[i] - p[i]) * t) for i in range(3)))
pygame.image.save(im, sys.argv[2])
