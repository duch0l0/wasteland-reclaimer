"""Меню действий по ПКМ (src/game/ctxmenu.py): тёмное стекло у курсора, пункты с клавишами-цифрами."""
import pygame

from .. import settings as S
from .common import hotspot, PANEL_H, COLOR_HOVER
from .hud import _f, _fit, _glass, TXT, MUTE, ACC
from .overlay import keycap, accent


def draw_ctx_menu(surf, game):
    menu = game.ctx_menu
    tf, rf = _f(14, True), _f(13)
    w = max(220, max(rf.size(label)[0] for label, _ in menu["items"]) + 64, tf.size(menu["title"])[0] + 32)
    w = min(w, 380)
    h = 38 + 24 * len(menu["items"]) + 6
    x = menu["pos"][0] + 14
    if x + w > S.SCREEN_W - 8:                  # у правого края — меню слева от курсора
        x = menu["pos"][0] - 14 - w
    y = min(menu["pos"][1] - 10, S.SCREEN_H - PANEL_H - h - 8)
    box = pygame.Rect(max(8, x), max(8, y), w, h)
    _glass(surf, box, alpha=235, r=8)
    accent(surf, box, ACC)
    title = menu["title"][:1].upper() + menu["title"][1:]
    surf.blit(tf.render(_fit(tf, title, w - 28), True, TXT), (box.x + 14, box.y + 9))
    pygame.draw.line(surf, (255, 255, 255, 40), (box.x + 12, box.y + 32), (box.right - 12, box.y + 32))
    yy = box.y + 38
    for i, (label, _) in enumerate(menu["items"]):
        row = pygame.Rect(box.x + 7, yy - 2, box.w - 14, 22)
        pick = lambda i=i: game.ctx_choose(i)
        pick.ctx = True
        hover = hotspot(row, pick)
        if hover:
            g = pygame.Surface(row.size, pygame.SRCALPHA)
            pygame.draw.rect(g, (240, 190, 90, 50), g.get_rect(), border_radius=4)
            surf.blit(g, row.topleft)
        col = ACC if hover else TXT
        kw = keycap(surf, box.x + 14, yy + 2, str(i + 1), ACC if hover else MUTE)
        surf.blit(rf.render(_fit(rf, label, w - kw - 34), True, col), (box.x + 20 + kw, yy + 1))
        yy += 24
