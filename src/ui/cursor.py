"""Подсказка у курсора, как в Fallout: путь не рисуется — только клетка под мышью.
В бою рамка клетки янтарная, если до неё хватает ОД, и красная с крестиком, если нет;
цена в ОД — в плашке у курсора (src/ui/overlay.py)."""
import pygame

from .. import settings as S
from .common import fonts

T = S.TILE
OK = (240, 190, 90)          # дойдёт в этот ход
FAR = (215, 80, 60)          # не хватит ОД


def _tile_poly(cam, x, y, inset=0):
    return [cam.p(x * T + a, y * T + b) for a, b in ((inset, inset), (T - inset, inset), (T - inset, T - inset), (inset, T - inset))]


def draw_cursor_hint(surf, hint, cam, text_surf=None, reach=None):
    """Клетка — на холсте мира (surf), подпись — у курсора на экране (text_surf).
    reach — на сколько шагов хватает ОД (в бою), иначе None."""
    if not hint:
        return
    text, color, path, tile = hint
    surf_world, surf = surf, text_surf or surf
    if tile:
        if path is not None and reach is not None:
            color = OK if len(path) <= reach else FAR
        col = color or (230, 220, 190)
        layer = pygame.Surface(surf_world.get_size(), pygame.SRCALPHA)
        poly = _tile_poly(cam, *tile, inset=2)
        pygame.draw.polygon(layer, (*col, 38), poly)
        pygame.draw.polygon(layer, (0, 0, 0, 110), [(x + 1, y + 1) for x, y in poly], 3)
        pygame.draw.polygon(layer, (*col, 230), poly, 2)
        if col == FAR:                         # не дойти — крестик в клетке
            a, b = _tile_poly(cam, *tile, inset=10)[0], _tile_poly(cam, *tile, inset=10)[2]
            c, d = _tile_poly(cam, *tile, inset=10)[1], _tile_poly(cam, *tile, inset=10)[3]
            for p0, p1 in ((a, b), (c, d)):
                pygame.draw.line(layer, (0, 0, 0, 120), (p0[0] + 1, p0[1] + 1), (p1[0] + 1, p1[1] + 1), 4)
                pygame.draw.line(layer, (*FAR, 235), p0, p1, 2)
        surf_world.blit(layer, (0, 0))
    if text:
        _, font_small = fonts()
        mx, my = pygame.mouse.get_pos()
        txt = font_small.render(text, True, color)
        box = txt.get_rect(topleft=(mx + 16, my + 12)).inflate(10, 4)
        if box.right > S.SCREEN_W - 4:  # у правого края — подпись слева от курсора
            box.right = mx - 8
        bg = pygame.Surface(box.size, pygame.SRCALPHA)
        bg.fill((15, 12, 10, 200))
        surf.blit(bg, box)
        surf.blit(txt, txt.get_rect(center=box.center))
