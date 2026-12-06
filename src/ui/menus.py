"""Всплывающие окна: диалог, крафт, рюкзак, торговля, выбор перка."""
import pygame

from .. import settings as S
from .. import items
from ..perks import PERKS_BY_ID
from .common import (fonts, wrap_text, panel, centered_box, draw_rows, hotspot,
                     close_button, button, digit_key, PANEL_H,
                     COLOR_TITLE, COLOR_DIM, COLOR_OK, COLOR_BAD, COLOR_HOVER)


def _clickable_block(surf, rect, key):
    """Кликабельный блок из нескольких строк (рецепт, перк): подсветка под курсором."""
    hover = hotspot(rect, key)
    if hover:
        pygame.draw.rect(surf, (70, 60, 40), rect, border_radius=3)
    return hover


PORTRAIT = 176   # портрет собеседника слева в окне диалога
HERO_PORTRAIT = 96
_PORTRAITS = {}


def _portrait(frame, size=PORTRAIT, dim=False):
    """Собеседник крупно, как «говорящая голова»: по пояс, на тёмном фоне с тёплым светом сзади."""
    key = (id(frame), size, dim)
    if key in _PORTRAITS:
        return _PORTRAITS[key]
    img = pygame.Surface((size, size), pygame.SRCALPHA)
    img.fill((20, 17, 14, 255))
    for i in range(size // 2 + 10, 0, -4):   # тёплое пятно света за фигурой
        k = 1 - i / (size / 2 + 10)
        pygame.draw.circle(img, (int(20 + 70 * k), int(17 + 46 * k), int(14 + 22 * k)), (size // 2, int(size * 0.62)), i)
    from . import portraits
    if portraits.is_full(frame):     # готовый портрет из 3D-модели — целиком
        img.blit(pygame.transform.smoothscale(frame, (size, size)), (0, 0))
    else:
        r = frame.get_bounding_rect(min_alpha=10)
        if r.w and r.h and r.h > r.w:   # человек — по пояс: верхние ~60% фигуры
            r.h = max(8, int(r.h * 0.6))
        fig = frame.subsurface(r) if r.w and r.h else frame
        k = min((size - 8) / fig.get_width(), (size * 1.02) / fig.get_height(), 6)
        big = pygame.transform.smoothscale(fig, (max(1, int(fig.get_width() * k)), max(1, int(fig.get_height() * k))))
        img.blit(big, big.get_rect(midbottom=(size // 2, size)))
    shade = pygame.Surface((size, size), pygame.SRCALPHA)     # виньетка по краям
    for i in range(10):
        pygame.draw.rect(shade, (0, 0, 0, 22 - 2 * i), shade.get_rect().inflate(-i * 2, -i * 2), 2)
    img.blit(shade, (0, 0))
    if dim:
        img.fill((150, 150, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)
    if len(_PORTRAITS) > 40:
        _PORTRAITS.clear()
    _PORTRAITS[key] = img
    return img


def draw_dialogue(surf, node, option_labels, speaker_name, portrait=None, hero=None):
    """portrait — кадр собеседника (стоя лицом вниз) или None; hero — кадр героя (портрет поменьше справа)."""
    from . import skin
    from .hud import _f, TXT, MUTE, ACC
    from .overlay import keycap
    body, opt_f, name_f = _f(16), _f(15), _f(18, True)
    line_h = 21
    box_w = S.SCREEN_W - 80
    pad = PORTRAIT + 36 if portrait is not None else 20
    right = HERO_PORTRAIT + 30 if hero is not None else 16
    text = node.get("text", "")
    if text.startswith(speaker_name + ":"):       # имя и так в заголовке
        text = text[len(speaker_name) + 1:].lstrip()
    text_lines = wrap_text(body, text, box_w - pad - right - 10)
    opt_lines = [wrap_text(opt_f, label, box_w - pad - right - 44) for label in option_labels]
    n_opt = sum(len(l) for l in opt_lines) if option_labels else 1
    box_h = 46 + len(text_lines) * line_h + 14 + n_opt * line_h + len(opt_lines) * 4 + 16
    if portrait is not None:
        box_h = max(box_h, PORTRAIT + 34)
    box = pygame.Rect(40, S.SCREEN_H - PANEL_H - box_h - 14, box_w, box_h)
    panel(surf, box, 235)
    if portrait is not None:
        pr = pygame.Rect(box.x + 14, box.y + 14, PORTRAIT, PORTRAIT)
        surf.blit(_portrait(portrait), pr)
        _frame_portrait(surf, pr)
    if hero is not None:
        hr = pygame.Rect(box.right - HERO_PORTRAIT - 16, box.bottom - HERO_PORTRAIT - 16, HERO_PORTRAIT, HERO_PORTRAIT)
        surf.blit(_portrait(hero, HERO_PORTRAIT, dim=True), hr)
        _frame_portrait(surf, hr)
    surf.blit(name_f.render(speaker_name, True, ACC), (box.x + pad, box.y + 10))
    y = box.y + 42
    for line in text_lines:
        surf.blit(body.render(line, True, TXT), (box.x + pad, y))
        y += line_h
    y += 8
    pygame.draw.line(surf, (120, 100, 70), (box.x + pad, y), (box.right - right - 10, y), 1)
    y += 8
    for i, lines in enumerate(opt_lines):
        row = pygame.Rect(box.x + pad - 8, y - 2, box.w - pad - right - 2, len(lines) * line_h + 4)
        hover = hotspot(row, digit_key(i))
        if hover:
            g = pygame.Surface(row.size, pygame.SRCALPHA)
            pygame.draw.rect(g, (240, 190, 90, 45), g.get_rect(), border_radius=4)
            surf.blit(g, row.topleft)
        col = ACC if hover else (226, 216, 196)
        keycap(surf, box.x + pad, y + 2, str(i + 1) if i < 9 else "0", ACC if hover else MUTE)
        for j, line in enumerate(lines):
            surf.blit(opt_f.render(line, True, col), (box.x + pad + 26, y))
            y += line_h
        y += 4
    if not option_labels:
        row = pygame.Rect(box.x + pad - 8, y - 2, 300, line_h + 4)
        hover = hotspot(row, pygame.K_SPACE)
        surf.blit(opt_f.render("любая клавиша или клик — закрыть", True, ACC if hover else MUTE), (box.x + pad, y))


def _frame_portrait(surf, r):
    """Медная рамка вокруг портрета (кольцо из нарисованной ячейки)."""
    from . import skin
    img = skin.nine(skin.SLOT, r.inflate(14, 14).size, center=False)
    if img is not None:
        surf.blit(img, r.inflate(14, 14).topleft)
    else:
        pygame.draw.rect(surf, (120, 100, 70), r.inflate(4, 4), 2)


def draw_craft_menu(surf, inventory):
    font, font_small = fonts()
    box_w = 640
    inner_w = box_w - 32
    blocks = []  # строки каждого рецепта отдельно — рецепт кликается целиком
    for i, (rid, recipe) in enumerate(inventory.recipes.items()):
        color = COLOR_OK if inventory.can_craft(rid) else COLOR_BAD
        need = ", ".join(f"{k} ×{v}" for k, v in recipe["ingredients"].items())
        rows = [(line, color, 0) for line in
                wrap_text(font_small, f"[{i + 1}] {recipe['name']}  —  нужно: {need}", inner_w)]
        rows += [(line, COLOR_DIM, 14) for line in wrap_text(font_small, recipe.get("desc", ""), inner_w - 14)]
        blocks.append(rows)

    line_h = 19
    box = centered_box(box_w, 74 + sum(len(b) * line_h + 6 for b in blocks) + 6)
    panel(surf, box)
    surf.blit(font.render("Крафт — клик по рецепту (Esc/C — закрыть)", True, COLOR_TITLE), (box.x + 16, box.y + 12))
    close_button(surf, box)
    res = ", ".join(f"{k}: {inventory.count(k)}" for k in ("лом", "химикаты", "ткань"))
    surf.blit(font_small.render("Ресурсы: " + res, True, S.COLOR_TEXT), (box.x + 16, box.y + 42))
    y = box.y + 72
    for i, rows in enumerate(blocks):
        h = len(rows) * line_h
        hover = _clickable_block(surf, pygame.Rect(box.x + 10, y - 2, box.w - 20, h + 2), digit_key(i))
        for text, color, dx in rows:
            surf.blit(font_small.render(text, True, COLOR_HOVER if hover and dx == 0 else color), (box.x + 16 + dx, y))
            y += line_h
        y += 6


def draw_trade(surf, game, portrait=None):
    """Лавка: слева торговец (портрет, касса), справа товар строками — иконка, цена, наличие;
    внизу — описание товара под курсором. portrait — кадр торговца (стоя лицом вниз) или None."""
    from . import skin
    from .. import loader
    from .hud import _f, _fit, TXT, MUTE, ACC, BAD, GOOD
    from .overlay import keycap
    tr = game.traders[game.trade["id"]]
    buying = game.trade["tab"] == "buy"
    box = pygame.Rect(0, 0, 900, 470)
    box.center = (S.SCREEN_W // 2, (S.SCREEN_H - PANEL_H) // 2)
    panel(surf, box, 240)
    close_button(surf, box)
    caps = loader.item_icon("крышки", (18, 18), halo=False)
    # ---- слева: торговец
    lx = box.x + 18
    pr = pygame.Rect(lx, box.y + 18, PORTRAIT, PORTRAIT)
    if portrait is not None:
        surf.blit(_portrait(portrait), pr)
    else:
        pygame.draw.rect(surf, (20, 17, 14), pr)
    _frame_portrait(surf, pr)
    y = pr.bottom + 14
    surf.blit(_f(18, True).render(_fit(_f(18, True), tr["name"], PORTRAIT + 10), True, ACC), (lx, y))
    y += 26
    surf.blit(_f(12).render("касса торговца", True, MUTE), (lx, y))
    surf.blit(caps, (lx, y + 18))
    surf.blit(_f(16, True).render(str(tr["cash"]), True, TXT), (lx + 24, y + 17))
    y += 50
    surf.blit(_f(12).render("ваши крышки", True, MUTE), (lx, y))
    surf.blit(caps, (lx, y + 18))
    surf.blit(_f(16, True).render(str(game.inventory.count("крышки")), True, TXT), (lx + 24, y + 17))
    y += 48
    notes = []
    if game.player.perk_rank("silver_tongue"):
        notes.append("Красноречие: −20%")
    for n in notes:
        surf.blit(_f(12).render(n, True, GOOD), (lx, y))
        y += 18
    # ---- справа: вкладки и товар
    rx = lx + PORTRAIT + 26
    rw = box.right - 30 - rx
    pygame.draw.line(surf, (110, 92, 66), (rx - 13, box.y + 18), (rx - 13, box.bottom - 18), 1)
    for i, (label, tab) in enumerate((("Купить", "buy"), ("Продать", "sell"))):
        tr_rect = pygame.Rect(rx + i * 132, box.y + 16, 124, 30)
        active = tab == game.trade["tab"]
        hover = hotspot(tr_rect, pygame.K_TAB) if not active else False
        g = pygame.Surface(tr_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(g, (240, 190, 90, 60 if active else 30 if hover else 0), g.get_rect(), border_radius=5)
        surf.blit(g, tr_rect.topleft)
        pygame.draw.rect(surf, ACC if active or hover else (110, 92, 66), tr_rect, 1, border_radius=5)
        t = _f(15, True).render(label, True, ACC if active else TXT if hover else MUTE)
        surf.blit(t, t.get_rect(center=tr_rect.center))
    hint = _f(11).render("Tab — переключить", True, MUTE)
    surf.blit(hint, (rx + 272, box.y + 24))
    head_y = box.y + 58
    hf = _f(11)
    surf.blit(hf.render("ТОВАР" if buying else "ВАШЕ", True, MUTE), (rx + 66, head_y))
    surf.blit(hf.render("в наличии", True, MUTE), (rx + rw - 210, head_y))
    surf.blit(hf.render("цена" if buying else "дадут", True, MUTE), (rx + rw - 70, head_y))
    y = head_y + 18
    all_rows = game.trade_rows()
    off = max(0, min(game.trade.get("off", 0), max(0, len(all_rows) - 10)))
    rows = all_rows[off:off + 10]
    row_h = 30
    hovered = None
    nf = _f(15)
    for i, (name, qty, price, have) in enumerate(rows):
        afford = game.inventory.has("крышки", price) if buying else tr["cash"] >= price
        row = pygame.Rect(rx, y, rw, row_h - 2)
        hover = hotspot(row, digit_key(i))
        if hover:
            hovered = name
        g = pygame.Surface(row.size, pygame.SRCALPHA)
        g.fill((240, 190, 90, 40) if hover else (0, 0, 0, 45 if i % 2 else 0))
        surf.blit(g, row.topleft)
        keycap(surf, rx + 6, y + 6, str((i + 1) % 10), ACC if hover else MUTE)
        cell = pygame.Rect(rx + 30, y, row_h - 2, row_h - 2)
        skin.slot(surf, cell, dim=True)
        ic = loader.item_icon(name, (22, 22), halo=False)
        surf.blit(ic, ic.get_rect(center=cell.center))
        label = name[:1].upper() + name[1:] + (f"  ×{qty}" if qty > 1 else "")
        col = ACC if hover else TXT if afford else (150, 140, 125)
        surf.blit(nf.render(_fit(nf, label, rw - 330), True, col), (rx + 66, y + 5))
        surf.blit(_f(13).render(str(have), True, MUTE), (rx + rw - 210, y + 7))
        pc = (GOOD if not buying else TXT) if afford else BAD
        pt = _f(15, True).render(str(price), True, pc)
        surf.blit(caps, (rx + rw - 70, y + 6))
        surf.blit(pt, (rx + rw - 48, y + 5))
        y += row_h
    if not rows:
        surf.blit(nf.render("Нечего " + ("купить." if buying else "продать."), True, MUTE), (rx + 66, y + 6))
    if len(all_rows) > 10:              # полоса прокрутки справа от списка
        track = pygame.Rect(rx + rw + 4, head_y + 18, 4, 10 * row_h - 2)
        pygame.draw.rect(surf, (60, 52, 42), track, border_radius=2)
        th = max(16, track.h * 10 // len(all_rows))
        ty = track.y + (track.h - th) * off // max(1, len(all_rows) - 10)
        pygame.draw.rect(surf, ACC, (track.x, ty, 4, th), border_radius=2)
        more = f"{off + 1}–{off + len(rows)} из {len(all_rows)} · колесо или ↑↓ — листать"
        surf.blit(_f(11).render(more, True, MUTE), (rx + rw - _f(11).size(more)[0], box.bottom - 30))
    # ---- описание товара под курсором
    desc_r = pygame.Rect(rx, box.bottom - 70, rw, 52)
    pygame.draw.line(surf, (110, 92, 66), (rx, desc_r.y - 6), (rx + rw, desc_r.y - 6), 1)
    if hovered:
        d = items.ITEMS.get(hovered, {}).get("desc", "") or "—"
        for k, line in enumerate(wrap_text(_f(13), d, rw)[:2]):
            surf.blit(_f(13).render(line, True, (205, 195, 175)), (rx, desc_r.y + k * 18))
    surf.blit(_f(11).render("Клик или цифра — сделка  ·  Esc — выход", True, MUTE), (rx, box.bottom - 30))


def draw_perk_menu(surf, choices, player):
    font, font_small = fonts()
    box_w = 620
    blocks = []
    for i, perk in enumerate(choices):
        rank = player.perk_rank(perk["id"])
        title = f"[{i + 1}] {perk['name']}" + (f" (ранг {rank + 1})" if perk["max_rank"] > 1 else "")
        if perk.get("kind") == "skill":
            title = f"[{i + 1}] {perk['name']}"
        blocks.append([(title, (230, 200, 110), 0)] +
                      [(line, (200, 190, 170), 18) for line in wrap_text(font_small, perk["desc"], box_w - 50)])
    line_h = 22
    box = centered_box(box_w, 64 + sum(len(b) * line_h + 8 for b in blocks))
    panel(surf, box, 245)
    what = "навык (+10)" if choices and choices[0].get("kind") == "skill" else "перк"
    surf.blit(font.render(f"Уровень {player.level_sys.level}! Выберите {what} (клик или 1–{len(choices)})", True,
                          (140, 220, 120)), (box.x + 16, box.y + 14))
    y = box.y + 52
    for i, rows in enumerate(blocks):
        hover = _clickable_block(surf, pygame.Rect(box.x + 10, y - 2, box.w - 20, len(rows) * line_h + 2), digit_key(i))
        for text, color, dx in rows:
            surf.blit(font_small.render(text, True, COLOR_HOVER if hover and dx == 0 else color), (box.x + 16 + dx, y))
            y += line_h
        y += 8
