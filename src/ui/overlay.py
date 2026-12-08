"""Оверлеи поверх мира в стиле нижней панели (тёмное стекло, янтарный акцент):

  target_card  — карточка цели (наведённый враг или цель боя): сверху по центру; если цель
                 сама у верхнего края — над панелью, чтобы карточка её не закрывала;
  hint_card    — подсказка у курсора: «Что это» + [ЛКМ] главное действие · [ПКМ] ещё…;
                 ставится сбоку от курсора и уходит на другую сторону, если закрыла бы героя
                 или вылезла за край/на панель.
"""
import pygame

from .. import settings as S
from .common import PANEL_H
from .hud import _f, _fit, _glass, TXT, MUTE, ACC, BAD, GOOD, LINE

CARD_W = 360


def keycap(surf, x, y, key, col):
    """Клавиша в рамке; возвращает ширину."""
    t = _f(10, True).render(key, True, col)
    w = t.get_width() + 8
    pygame.draw.rect(surf, col, (x, y, w, 15), 1, border_radius=3)
    surf.blit(t, (x + 4, y + 1))
    return w


def accent(surf, rect, col):
    pygame.draw.rect(surf, col, (rect.x, rect.y + 6, 3, rect.h - 12), border_radius=1)


def condition(ent):
    r = ent.hp / ent.max_hp if ent.max_hp else 0
    if r >= 1:
        return "невредим", MUTE
    if r > 0.66:
        return "легко ранен", MUTE
    if r > 0.33:
        return "ранен", (230, 160, 80)
    return "тяжело ранен", BAD


def target_card(surf, game, screen_rect=None):
    """Карточка цели. screen_rect — где цель на экране (чтобы не закрыть её)."""
    from ..ai_roles import ROLE_NAMES
    from ..game.mouse import threat_name
    c, p = game.combat, game.player
    t = getattr(game, "_card_target", None)
    if t is None or not t.alive:
        return
    x = S.SCREEN_W // 2 - CARD_W // 2
    y = 8
    if screen_rect is not None and screen_rect.top < 8 + 78 + 12 and abs(screen_rect.centerx - S.SCREEN_W // 2) < CARD_W // 2 + 40:
        y = S.SCREEN_H - PANEL_H - 78 - 8          # цель у верхнего края — карточка над панелью
    rect = pygame.Rect(x, y, CARD_W, 70)
    hostile = getattr(t, "hostile", True)
    _glass(surf, rect, alpha=215, r=8)
    accent(surf, rect, BAD if hostile else ACC)
    name = threat_name(t, p)
    nf = _f(15, True)
    surf.blit(nf.render(_fit(nf, name[:1].upper() + name[1:], 170), True, TXT), (x + 14, y + 6))
    kind = ROLE_NAMES.get(getattr(t, "role", None)) or ("стрелок" if getattr(t, "ai", "") in ("ranged", "turret") else "рукопашник")
    surf.blit(_f(12).render(kind, True, MUTE), (x + 14 + min(170, nf.size(name)[0]) + 8, y + 9))
    word, wcol = condition(t)
    wt = _f(12).render(word, True, wcol)
    surf.blit(wt, (rect.right - 14 - wt.get_width(), y + 8))
    bar = pygame.Rect(x + 14, y + 30, CARD_W - 28, 8)
    pygame.draw.rect(surf, (55, 52, 48), bar, border_radius=3)
    pygame.draw.rect(surf, BAD if hostile else GOOD, (bar.x, bar.y, int(bar.w * max(0, t.hp) / max(1, t.max_hp)), bar.h),
                     border_radius=3)
    parts = []
    if c.active and t in c.enemies_in_combat():
        ok, reason = c.can_attack(p, t)
        if ok:
            from .. import magazine as MAG
            from ..weapons import WEAPONS
            w = WEAPONS[p.weapon]
            mode = ("очередь" if MAG.mode(p) == "burst" and c.profile(p).get("burst", 1) > 1 else
                    "одиночный" if w["ranged"] else "удар")
            parts.append(f"{mode}: попадание {c.hit_chance(p, t)}%")
            if c.in_cover(p, t):
                parts.append("в укрытии")
        else:
            parts.append(reason)
    elif not c.active:
        parts.append("враждебен" if hostile else "нейтрален")
    if getattr(t, "armor", 0):
        parts.append(f"броня гасит {t.armor}")
    surf.blit(_f(12).render(_fit(_f(12), "  ·  ".join(parts), CARD_W - 28), True, MUTE), (x + 14, y + 46))


def _split_hint(text):
    """«Обыскать: ящик · ПКМ — действия» → (заголовок, действие, есть ли ПКМ)."""
    parts = [s.strip() for s in text.split(" · ")]
    more = any(s.startswith("ПКМ") for s in parts)
    parts = [s for s in parts if not s.startswith("ПКМ")]
    head = parts[0] if parts else text
    extra = " · ".join(parts[1:])
    if ": " in head:
        verb, what = head.split(": ", 1)
        return what[:1].upper() + what[1:], verb, extra, more
    return head, None, extra, more


def hint_card(surf, text, color, avoid=None):
    """Подсказка у курсора. avoid — прямоугольник (герой), который нельзя закрывать."""
    mx, my = pygame.mouse.get_pos()
    title, verb, extra, more = _split_hint(text)
    if not more and ("%" in text or "ОД" in text) and ": " in text:
        title, verb, extra = text.split(": ", 1)[1], None, ""   # бой: у прицела — только шанс и цена
    col = color or TXT
    tf, sf = _f(13, True), _f(12)
    if verb is None and not more:            # короткая метка (шаги, шанс попадания) — одной строкой
        t = tf.render(title + (f" · {extra}" if extra else ""), True, col)
        rect = pygame.Rect(0, 0, t.get_width() + 18, 22)
        lines = None
    else:
        act = (sf.size(verb)[0] + 44 if verb else 0) + (sf.size("ещё…")[0] + 40 if more else 0)
        w = max(tf.size(title)[0], act, sf.size(extra)[0]) + 26
        rect = pygame.Rect(0, 0, min(320, w), 44 + (16 if extra else 0))
        lines = True
    spots = [(mx + 18, my + 14), (mx - 18 - rect.w, my + 14), (mx + 18, my - 14 - rect.h), (mx - 18 - rect.w, my - 14 - rect.h)]
    limit = pygame.Rect(4, 4, S.SCREEN_W - 8, S.SCREEN_H - PANEL_H - 8)
    best = None
    for sx, sy in spots:
        rect.topleft = (sx, sy)
        if not limit.contains(rect):
            continue
        if avoid is not None and rect.colliderect(avoid):
            best = best or rect.copy()
            continue
        best = rect.copy()
        break
    if best is None:
        rect.topleft = spots[0]
        rect.clamp_ip(limit)
        best = rect
    rect = best
    _glass(surf, rect, alpha=225, r=7)
    if lines is None:
        surf.blit(t, (rect.x + 9, rect.y + 3))
        return
    accent(surf, rect, ACC)
    surf.blit(tf.render(_fit(tf, title, rect.w - 22), True, TXT), (rect.x + 12, rect.y + 5))
    y = rect.y + 24
    x = rect.x + 12
    if verb:
        x += keycap(surf, x, y, "ЛКМ", col) + 5
        vt = sf.render(verb, True, col)
        surf.blit(vt, (x, y))
        x += vt.get_width() + 12
    if more:
        x += keycap(surf, x, y, "ПКМ", MUTE) + 5
        surf.blit(sf.render("ещё…", True, MUTE), (x, y))
    if extra:
        surf.blit(sf.render(_fit(sf, extra, rect.w - 22), True, MUTE), (rect.x + 12, rect.y + 42))
