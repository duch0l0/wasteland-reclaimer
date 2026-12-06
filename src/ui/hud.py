"""
Нижняя панель интерфейса — как в Fallout, всегда на экране:
слева зелёный лог событий, справа HP/XP, ход и ОД (в бою), кнопки.
"""
import os

import pygame

from .. import settings as S
from ..weapons import WEAPONS
from .common import fonts, font_tiny, wrap_text, button, hotspot, COLOR_HOVER, PANEL_H

LOG_W = S.SCREEN_W - 400  # слева лог, справа 400 px под состояние и кнопки
LOG_GREEN = (140, 220, 120)
DIM = (160, 150, 130)


def weapon_label(game, short=False):
    if getattr(game, "action", None) is not None and game.action.active:
        return game.action.status()   # экшен: «Автомат 23/30» / «перезарядка»
    w = WEAPONS[game.player.weapon]
    name = game.weapon_name()
    from .. import magazine
    cap = magazine.size(game.player.weapon)
    if cap:
        n, rest = magazine.loaded(game.player), game.inventory.count(w["ammo"])
        return f"{name} {n}/{cap}" if short else f"{name} {n}/{cap} (запас {rest})"
    if w.get("ammo"):
        n = game.inventory.count(w["ammo"])
        return f"{name} ({n})" if short else f"{name} (патроны: {n})"
    return name


def _bar(surf, rect, ratio, fg, bg, text):
    _, font_small = fonts()
    pygame.draw.rect(surf, bg, rect)
    pygame.draw.rect(surf, fg, (rect.x, rect.y, int(rect.w * max(0.0, min(1.0, ratio))), rect.h))
    pygame.draw.rect(surf, (20, 16, 12), rect, 1)
    surf.blit(font_small.render(text, True, S.COLOR_TEXT), (rect.x + 5, rect.y - 2))


# ---------------------------------------------------------------- новый футер
# Три блока на тёмном стекле: лог · оружие в руках (модель, магазин, режимы огня, ОД) · состояние и кнопки.
TXT, MUTE, OFF = (236, 230, 220), (165, 160, 150), (95, 92, 86)
ACC, GOOD, BAD = (240, 190, 90), (120, 195, 125), (225, 90, 70)
LINE = (255, 255, 255, 38)
LOG_COL = 380                    # ширина колонки лога (пересчитывается по нише шкуры)
WX, WW = 392, 522                # блок оружия (тоже)
SX = WX + WW + 14                # блок состояния
SKIN = "steel"                   # нарисованная рамка панели: tools/build_footer_skin.py
_SKIN = {}


def _skin():
    """(картинка, ниши [x0, y0, x1, y1] относительно панели) или (None, ниши по умолчанию)."""
    if "img" not in _SKIN:
        import json
        img, wells = None, [[10, 6, 380, PANEL_H - 6], [392, 6, 914, PANEL_H - 6], [928, 6, 1270, PANEL_H - 6]]
        try:
            img = pygame.image.load(f"assets/ui/footer_{SKIN}.png").convert_alpha()
            with open(f"assets/ui/footer_{SKIN}.json") as f:
                wells = json.load(f)["wells"]
        except Exception:
            img = None
        _SKIN.update(img=img, wells=wells)
    return _SKIN["img"], _SKIN["wells"]
MODEL_ART = {"assault": "assault_rifle", "pistol": "pistol", "pistol10": "pistol10", "sawedoff": "sawedoff",
             "shotgun": "shotgun", "smg": "smg", "sniper": "sniper", "knife": "knife", "machete": "machete",
             "flamer": "flamer", "laser_pistol": "laser_pistol", "spear": "spear", "throw_knife": "throw_knife"}
_ART = {}


def _f(size, bold=False):
    from .. import fonts as fontlib
    return fontlib.get("dejavusans", size, bold=bold)


def _glass(surf, rect, fill=(14, 13, 12), alpha=200, outline=LINE, r=6):
    rect = pygame.Rect(rect)
    g = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(g, (*fill, alpha), g.get_rect(), border_radius=r)
    pygame.draw.rect(g, outline if len(outline) == 4 else (*outline, 255), g.get_rect(), 1, border_radius=r)
    surf.blit(g, rect.topleft)


def _fit(font, text, w):
    if font.size(text)[0] <= w:
        return text
    while text and font.size(text + "…")[0] > w:
        text = text[:-1]
    return text + "…"


def weapon_art(game, key, box):
    """Картинка оружия в слот: рендер 3D-модели (assets/ui/weapons), иначе иконка предмета."""
    ck = (key, box, bool(getattr(game, "ring", None)))
    if ck not in _ART:
        img = None
        name = MODEL_ART.get(key)
        path = f"assets/ui/weapons/{name}.png" if name else None
        try:
            if getattr(game, "ring", None):
                img = pygame.image.load("assets/items/gloves.png").convert_alpha()
            elif path and os.path.isfile(path):
                img = pygame.image.load(path).convert_alpha()
            else:
                from .. import loader
                if key == "melee":
                    img = None                     # голые руки — место под оружие пустое
                else:
                    item = "заточенный лом" if key == "crowbar" and game.inventory.has("заточенный лом") else WEAPONS[key]["item"]
                    img = loader.item_icon(item, (72, 72), halo=False)
        except Exception:
            img = None
        if img is not None:
            k = min(box[0] / img.get_width(), box[1] / img.get_height(), 1.6)
            img = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
        _ART[ck] = img
    return _ART[ck]


def _modes_spec(game):
    """Кнопки режимов: (подпись, ОД, доступна, выбрана, клавиша клика или None)."""
    from .. import magazine as MAG
    p, c = game.player, game.combat
    w = WEAPONS[p.weapon]
    out = []
    if getattr(game, "ring", None) or not w["ranged"]:
        cost = c.attack_cost(p)
        out = [("Удар", cost, True, True, None), ("Прицел", cost + 1, True, False, pygame.K_q)]
    else:
        from ..weapons import shortfall
        short = shortfall(p, p.weapon) > 0          # не по руке: очередью не выстрелить
        cur = "single" if short and len(MAG.modes(p.weapon)) > 1 else MAG.mode(p)
        saved, aim_cost = p.fire_mode, None
        for m in MAG.modes(p.weapon):
            p.fire_mode = m
            cost = c.attack_cost(p) if not (m == "burst" and short) else w["ap"]
            if c.profile(p).get("aim", True):
                aim_cost = cost + 1
            burst_ok = not (m == "burst" and short and len(MAG.modes(p.weapon)) > 1)
            label = "Одиночный" if m == "single" else f"Очередь ×{w.get('burst', 1)}"
            out.append((label, cost, burst_ok, m == cur, None if m == cur else pygame.K_b))
        p.fire_mode = saved
        if aim_cost is not None:          # целиться можно хоть в каком-то режиме — кнопка есть всегда
            out.append(("Прицел", aim_cost, bool(c.profile(p).get("aim", True)), False, pygame.K_q))
        if MAG.size(p.weapon) and not MAG.loaded(p):
            out = [(l, a, False, sel, k) for l, a, _, sel, k in out]
    if c.active:
        out = [(l, a, ok and a <= p.ap, sel, k) for l, a, ok, sel, k in out]
    return out


def _draw_weapon(surf, game, top, bottom):
    from .. import magazine as MAG
    p, c = game.player, game.combat
    w = WEAPONS[p.weapon]
    X = WX
    from ..ui.common import drag_source, drop_target
    from ..weapons import weapon_for_item
    slot = pygame.Rect(X + 6, top + 2, 170, 70)
    if p.weapon != "melee":
        drag_source(slot, ("weapon",), WEAPONS[p.weapon].get("item"))
    drop_target(pygame.Rect(X, top, WW, bottom - top), lambda pl: pl[0] == "item" and weapon_for_item(pl[1]) is not None,
                lambda pl: game.switch_weapon(weapon_for_item(pl[1])))
    art = weapon_art(game, p.weapon, (160, 60))
    if art:
        surf.blit(art, (X + 12 + (160 - art.get_width()) // 2, top + 4 + (56 - art.get_height()) // 2))
    elif p.weapon == "melee":
        from ..weapons import available
        hint = "перетащите оружие сюда" if len(available(game.inventory)) > 1 else "оружия нет"
        t = _f(10).render(hint, True, (110, 98, 80))
        surf.blit(t, t.get_rect(center=(X + 12 + 80, top + 4 + 28)))
    tx = X + 184
    if getattr(game, "action", None) is not None and game.action.active:
        surf.blit(_f(17, True).render(game.action.status(), True, TXT), (tx, top + 6))
        return
    name = game.weapon_name()
    surf.blit(_f(17, True).render(_fit(_f(17, True), name, 250), True, TXT), (tx, top + 1))
    cap = MAG.size(p.weapon)
    if cap:
        n, rest = MAG.loaded(p), MAG.spare(game)
        if not n and not rest:
            info, col = "нет патронов · F — другое оружие", BAD
        elif not n:
            info, col = f"магазин пуст · E ({S.AP_RELOAD} ОД) · запас {rest}", BAD
        else:
            info, col = f"{n}/{cap}  ·  запас {rest}  ·  урон {w.get('damage', 0)}", MUTE
    elif w.get("ammo"):
        info, col = f"{w['ammo']}: {MAG.spare(game)}", MUTE
    else:
        info, col = f"урон +{w.get('damage', 0)}" if w.get("damage") else "рукопашная", MUTE
    surf.blit(_f(13).render(_fit(_f(13), info, 250), True, col), (tx, top + 22))
    # следующее по F
    from ..weapons import available
    guns = available(game.inventory)
    if len(guns) > 1 and p.weapon in guns:
        nxt = guns[(guns.index(p.weapon) + 1) % len(guns)]
        r = pygame.Rect(X + WW - 78, top + 2, 70, 36)
        hov = hotspot(r, pygame.K_f)
        _glass(surf, r, alpha=150, outline=(255, 255, 255, 90) if hov else LINE)
        mini = weapon_art(game, nxt, (44, 22))
        if mini:
            surf.blit(mini, (r.x + 6, r.y + 4))
        surf.blit(_f(10, True).render("F", True, MUTE), (r.right - 12, r.y + 3))
        surf.blit(_f(9).render(_fit(_f(9), WEAPONS[nxt]["name"], 62), True, MUTE), (r.x + 5, r.y + 25))
    # режимы
    spec = _modes_spec(game)
    y, avail = top + 41, WW - 184 - 8
    bw = (avail - 5 * (len(spec) - 1)) / max(1, len(spec))
    hover_cost = sel_cost = None
    for i, (label, ap, ok, sel, key) in enumerate(spec):
        r = pygame.Rect(int(tx + i * (bw + 5)), y, int(bw), 22)
        hov = hotspot(r, key) if (key and ok) else False
        if hov:
            hover_cost = ap
        elif sel and ok and hover_cost is None:
            sel_cost = ap
        col = ACC if sel and ok else (TXT if hov else (MUTE if ok else OFF))
        _glass(surf, r, fill=(70, 55, 25) if sel and ok else (30, 28, 26), alpha=210,
               outline=ACC if sel and ok else ((255, 255, 255, 90) if hov else LINE), r=5)
        surf.blit(_f(10, True).render(label, True, col), (r.x + 7, r.y + 5))
        a = _f(12, True).render(str(ap), True, col)
        surf.blit(a, (r.right - 15 - a.get_width(), r.y + 3))
        surf.blit(_f(8).render("ОД", True, col), (r.right - 14, r.y + 8))
    # подсказка клавиш
    keys = []
    if len(MAG.modes(p.weapon)) > 1 and w["ranged"]:
        keys.append("B — режим")
    if any(l == "Прицел" for l, *_ in spec):
        keys.append("Q — прицел")
    if cap and c.active:
        keys.append("E — перезарядка")
    from ..weapons import available
    if len(available(game.inventory)) > 1:
        keys.append("F — оружие")
    if p.weapon != "melee":
        keys.append("H — убрать")
    while len(keys) > 1 and _f(11).size("   ".join(keys))[0] > WW - 192:
        keys.pop(-2)                  # не влезает — сначала теряем второстепенные
    surf.blit(_f(11).render("   ".join(keys), True, MUTE), (tx, bottom - 16))
    # ОД
    if c.active:
        mine = c.current is p
        surf.blit(_f(11, True).render("ОД", True, MUTE), (X + 12, bottom - 16))
        cost = hover_cost if hover_cost is not None else (sel_cost or 0)
        for i in range(p.max_ap):
            r = pygame.Rect(X + 36 + i * 13, bottom - 16, 8, 13)
            if mine and i < p.ap - cost:
                pygame.draw.rect(surf, ACC, r, border_radius=2)
            elif mine and i < p.ap:
                pygame.draw.rect(surf, (120, 90, 40), r, border_radius=2)
                pygame.draw.rect(surf, ACC, r, 1, border_radius=2)
            else:
                pygame.draw.rect(surf, (60, 57, 52), r, border_radius=2)
        if p.free_steps > 0 and mine:
            surf.blit(_f(11).render(f"+{p.free_steps} шага", True, GOOD), (X + 40 + p.max_ap * 13, bottom - 16))


def _bar2(surf, rect, ratio, col, label, value):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, (55, 52, 48), rect, border_radius=3)
    pygame.draw.rect(surf, col, (rect.x, rect.y, int(rect.w * max(0.0, min(1.0, ratio))), rect.h), border_radius=3)
    surf.blit(_f(10, True).render(label, True, (250, 245, 235)), (rect.x + 6, rect.y))
    v = _f(10, True).render(value, True, (250, 245, 235))
    surf.blit(v, (rect.right - v.get_width() - 4, rect.y))


def draw_panel(surf, game):
    combat, p = game.combat, game.player
    global LOG_COL, WX, WW, SX
    box = pygame.Rect(0, S.SCREEN_H - PANEL_H, S.SCREEN_W, PANEL_H)
    img, wells = _skin()
    if img:
        surf.blit(img, box.topleft)
    else:
        pygame.draw.rect(surf, (16, 15, 14), box)
        pygame.draw.line(surf, (150, 120, 65), box.topleft, box.topright, 1)
    (lx0, ly0, lx1, ly1), (wx0, wy0, wx1, wy1), (sx0, sy0, sx1, sy1) = wells
    LOG_COL, WX, WW, SX = lx1 - lx0 - 12, wx0 - 6, wx1 - wx0 + 12, sx0 + 6
    top, bottom = box.y + wy0 - 1, box.y + wy1 + 1

    # ---- лог
    font = _f(13)
    lines = []
    for line in game.log_lines[-6:]:
        lines.extend(wrap_text(font, line, LOG_COL - 8))
    n = 3
    for i, line in enumerate(lines[-n:]):
        col = TXT if i == len(lines[-n:]) - 1 else MUTE
        if line.startswith(("Новое задание", "Задание", "Получено")):
            col = GOOD
        surf.blit(font.render(line, True, col), (lx0 + 7, box.y + ly0 + 3 + i * 18))
    if combat.active:
        hint = "ЛКМ — атака/шаг · Tab — цель · G — бросок · R — конец хода"
    else:
        hint = "ЛКМ — идти, говорить · ПКМ — действия · K — карманы · J — журнал"
    parts = hint.split(" · ")
    while len(parts) > 1 and _f(10).size(" · ".join(parts))[0] > LOG_COL - 6:
        parts.pop()
    surf.blit(_f(10).render(" · ".join(parts), True, (130, 124, 114)), (lx0 + 7, box.y + ly1 - 15))

    # ---- оружие
    _draw_weapon(surf, game, top, bottom)

    # ---- состояние
    x0, right = SX, box.x + sx1 - 6
    top, bottom = box.y + sy0 + 1, box.y + sy1 - 1
    lv = p.level_sys
    if combat.active:
        cur = combat.current
        title = ("ХОД ДЭКСА" if getattr(game, "merc_mode", False) else "ВАШ ХОД") if cur is p else \
            f"Ход: {cur.name}" if cur else ""
        tcol = ACC if cur is p else BAD
        corner = f"раунд {combat.round}"
    else:
        title, tcol, corner = game.loc.name, TXT, f"ур. {lv.level}"
        if getattr(game, "merc_mode", False):
            title = f"Дэкс · {title}"
    c = _f(12).render(corner, True, MUTE)
    surf.blit(c, (right - c.get_width(), top + 3))
    tf = _f(15, True)
    surf.blit(tf.render(_fit(tf, title, right - x0 - c.get_width() - 10), True, tcol), (x0, top))
    bw = right - x0
    rad_note = f" · РАД {p.rads}" if p.rads else ""
    hp_rect = pygame.Rect(x0, top + 19, bw, 12)
    _bar2(surf, hp_rect, p.hp / p.max_hp if p.max_hp else 0, BAD, "ЗДОРОВЬЕ" + rad_note, f"{p.hp}/{p.hp_cap}")
    if p.rads:
        eaten = int(hp_rect.w * (p.max_hp - p.hp_cap) / p.max_hp)
        rad = pygame.Surface((eaten, hp_rect.h), pygame.SRCALPHA)
        rad.fill((110, 200, 60, 150))
        surf.blit(rad, (hp_rect.right - eaten, hp_rect.y))
    if getattr(game, "merc_mode", False):
        _bar2(surf, (x0, top + 33, bw, 12), 0, (90, 135, 185), "НАЁМНИК ПО КОНТРАКТУ", "")
    else:
        _bar2(surf, (x0, top + 33, bw, 12), lv.xp / lv.xp_needed, (90, 135, 185), "ОПЫТ", f"{lv.xp}/{lv.xp_needed}")
    f12 = _f(12)
    surf.blit(f12.render(f"Крышки {game.inventory.count('крышки')}", True, MUTE), (x0, top + 46))
    if hasattr(game, "clock_text"):
        night = game.is_night()
        ct = f12.render(("☾ " if night else "") + game.clock_text(), True, (170, 175, 210) if night else MUTE)
        surf.blit(ct, (right - ct.get_width(), top + 46))
    enabled = not game.modal_open()
    if combat.active:
        specs = [("Рюкзак", pygame.K_i, 1, enabled), ("Крафт", pygame.K_c, 1, enabled), ("Журнал", pygame.K_j, 1, enabled),
                 ("Конец хода · R", pygame.K_r, 1.7, enabled and combat.player_can_act())]
    else:
        specs = [("Рюкзак", pygame.K_i, 1, enabled), ("Крафт", pygame.K_c, 1, enabled), ("Журнал", pygame.K_j, 1, enabled),
                 ("Карта", pygame.K_m, 1, enabled)]
    unit = (bw - 4 * (len(specs) - 1)) / sum(s_[2] for s_ in specs)
    x = x0
    for label, key, wt, on in specs:
        r = pygame.Rect(int(x), bottom - 20, int(unit * wt), 20)
        hov = hotspot(r, key) if on else False
        end = key == pygame.K_r
        _glass(surf, r, fill=(70, 55, 25) if end and on else (40, 38, 36), alpha=255 if end else 200,
               outline=ACC if end and on else ((255, 255, 255, 110) if hov else LINE), r=4)
        col = (ACC if end else (COLOR_HOVER if hov else TXT)) if on else OFF
        t = _f(11).render(_fit(_f(11), label, r.w - 6), True, col)
        surf.blit(t, t.get_rect(center=r.center))
        x += unit * wt + 4


def draw_log_overlay(surf, log_lines, n=4):
    """Лог поверх карты мира."""
    _, font_small = fonts()
    parts = [p for line in log_lines[-n:] for p in wrap_text(font_small, line, S.SCREEN_W // 2)]
    if not parts:
        return
    w = max(font_small.size(p)[0] for p in parts) + 20
    back = pygame.Surface((w, len(parts) * 18 + 12), pygame.SRCALPHA)
    back.fill((26, 18, 10, 150))    # тёмная подложка: на светлой карте текст иначе теряется
    surf.blit(back, (0, 0))
    y = 6
    for part in parts:
        surf.blit(font_small.render(part, True, (245, 235, 210)), (10, y))
        y += 18
