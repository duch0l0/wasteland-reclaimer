"""Боевой интерфейс: маркеры клеток, шанс попадания, всплывающий урон,
трассеры выстрелов, нижняя панель с ОД и меню прицельной атаки."""
import math

import pygame

from .. import settings as S
from .. import vfx
from . import fx_styles
from ..combat import BODY_PARTS
from ..entities import sprite_of, visible_rect
from .common import fonts, panel, hotspot, close_button, digit_key, COLOR_HOVER



OUTLINE_PLAYER = (110, 230, 110)
OUTLINE_TARGET = (235, 80, 60)
OUTLINE_ACTING = (235, 190, 80)   # враг, который сейчас ходит
_OUTLINE_CACHE = {}


def highlights(combat):
    """Кого обвести: {боец: цвет}."""
    if not combat.active:
        return {}
    p = combat.game.player
    hl = {}
    cur = combat.current
    if cur is p and not combat.tweens:
        hl[p] = OUTLINE_PLAYER
    elif cur is not None and cur is not p:
        hl[cur] = OUTLINE_ACTING
    t = combat.target
    if t is not None and t.alive:
        hl[t] = OUTLINE_TARGET
    # во время удара, выстрела, вздрагивания контур не рисуем — иначе он обводит вспышку и дым
    return {e: c for e, c in hl.items() if not e.anim.busy}


def draw_outline(surf, frame, rect, color):
    """Обводка по контуру спрайта: силуэт цвета color, сдвинутый на 2 px во все стороны."""
    key = (id(frame), color)
    sil = _OUTLINE_CACHE.get(key)
    if sil is None:
        if len(_OUTLINE_CACHE) > 400:
            _OUTLINE_CACHE.clear()
        sil = pygame.mask.from_surface(frame, 60).to_surface(setcolor=(*color, 255), unsetcolor=(0, 0, 0, 0))
        _OUTLINE_CACHE[key] = sil
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        surf.blit(sil, (rect.x + dx, rect.y + dy))


def _bar(surf, centerx, y, ratio, color, w=34, h=4):
    pygame.draw.rect(surf, (15, 12, 10), (centerx - w // 2 - 1, y - 1, w + 2, h + 2))
    pygame.draw.rect(surf, (60, 30, 28), (centerx - w // 2, y, w, h))
    pygame.draw.rect(surf, color, (centerx - w // 2, y, max(0, int(w * ratio)), h))


def health_bar_y(sprite_rect):
    return sprite_rect.top - 8


def _z(r, zoom):
    """Прямоугольник с холста мира -> на экран."""
    if zoom == 1:
        return r
    return pygame.Rect(round(r.x * zoom), round(r.y * zoom), round(r.w * zoom), round(r.h * zoom))


def draw_health_bars(surf, game, cam, zoom=1):
    """Полоски HP над головами: в бою — у всех бойцов (герой зелёный, враги красные),
    вне боя — только у раненых врагов."""
    combat = game.combat
    if combat.active:
        fighters = [f for f in combat.order if f.alive]
    else:
        fighters = [e for e in game.enemies if e.alive and e.hp < e.max_hp and not getattr(e, "hidden", False)]
    for f in fighters:
        if game.hidden_by_roof(f):
            continue
        r = _z(visible_rect(f, cam), zoom)
        color = (90, 210, 90) if f is game.player or getattr(f, "ally", False) else (215, 60, 50)
        _bar(surf, r.centerx, health_bar_y(r), f.hp / f.max_hp if f.max_hp else 0, color)


def draw_combat_markers(surf, combat, cam, zoom=1):
    """Шанс попадания (или почему атаковать нельзя) над целью."""
    _, font_small = fonts()
    p, t = combat.game.player, combat.target
    if t is None or not t.alive:
        return
    r = _z(visible_rect(t, cam), zoom)
    ok, reason = combat.can_attack(p, t)
    label, color = (f"{combat.hit_chance(p, t)}%", (240, 230, 200)) if ok else (reason, (170, 160, 140))
    txt = font_small.render(label, True, color)
    # справа от полоски HP цели: над головой места мало — там полоски соседей
    pos = txt.get_rect(midleft=(r.centerx + 21, health_bar_y(r) + 2))
    bg = pygame.Surface(pos.inflate(6, 2).size, pygame.SRCALPHA)
    bg.fill((15, 12, 10, 170))
    surf.blit(bg, pos.inflate(6, 2))
    surf.blit(txt, pos)


def draw_floaters(surf, floaters, cam, zoom=1):
    font, _ = fonts()
    for f in floaters:
        if f["t"] < 0:            # ещё не долетело
            continue
        txt = font.render(f["text"], True, f["color"])
        txt.set_alpha(max(0, 255 - int(255 * f["t"] / 1100)))
        surf.blit(txt, txt.get_rect(center=tuple(c * zoom for c in (lambda x, y: (x, y - f.get("rise", 0)))(*cam.p(f["pos"].x, f["pos"].y)))))


def draw_aim_menu(surf, combat):
    font, font_small = fonts()
    p, t = combat.game.player, combat.target
    box = pygame.Rect(S.SCREEN_W // 2 - 250, 70, 500, 60 + len(BODY_PARTS) * 26 + 14)
    panel(surf, box, 245)
    surf.blit(font.render(f"Прицельная атака ({combat.attack_cost(p, 1)} ОД)", True, (210, 190, 120)),
              (box.x + 16, box.y + 10))
    ok, reason = combat.can_attack(p, t) if t else (False, "нет цели")
    note = t.name if ok else f"{t.name if t else ''}: {reason}"
    if t is not None and t.armor:
        note += f" · панцирь гасит {t.armor} урона"
    surf.blit(font_small.render(note, True, (170, 160, 145)), (box.x + 16, box.y + 36))
    close_button(surf, box)
    y = box.y + 62
    for i, part in enumerate(BODY_PARTS):
        chance = combat.hit_chance(p, t, i) if t else 0
        crit = combat.crit_chance(p, i)
        weak = t is not None and t.armor and part["id"] in t.weak_parts
        row = pygame.Rect(box.x + 10, y - 3, box.w - 20, 24)
        hover = hotspot(row, digit_key(i))
        if hover:
            pygame.draw.rect(surf, (70, 60, 40), row, border_radius=3)
        color = COLOR_HOVER if hover else (140, 220, 140) if weak else (220, 210, 190)
        # шрифт пропорциональный — колонки выравниваем координатами, а не пробелами
        cols = [(f"[{i + 1}] {part['name']}", 0), (f"попасть {chance}%", 130), (f"крит {crit}%", 250)]
        if weak:
            cols.append(("без брони", 350))
        for text, dx in cols:
            surf.blit(font_small.render(text, True, color), (box.x + 16 + dx, y))
        y += 26


def draw_tracers(surf, tracers, cam):
    """Летящие пули: яркая головка и короткий гаснущий хвост."""
    from ..combat import Combat
    for tr in tracers:
        if tr["t"] < 0:
            continue
        d = tr["to"] - tr["from"]
        length = d.length()
        if not length:
            continue
        u = d / length
        k = min(1.0, tr["t"] / 1000 * Combat.BULLET_SPEED / length)
        pos = tr["from"] + d * k
        head = cam.p(pos.x, pos.y)
        if cam.iso:   # хвост пули — по направлению полёта на экране
            a, b = cam.p(*tr["from"]), cam.p(*tr["to"])
            if tr.get("muzzle"):   # экшен: пуля вылетает из дула и летит на высоте груди
                a = (a[0] + tr["muzzle"][0], a[1] + tr["muzzle"][1])
                b = (b[0], b[1] - tr["lift"])
                head = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            d2 = pygame.Vector2(b[0] - a[0], b[1] - a[1])
            u = d2.normalize() if d2.length() else u
        for ln, color, w in ((26, (120, 95, 60), 1), (14, (200, 160, 90), 2), (6, (255, 225, 140), 2)):
            tail = (head[0] - u.x * ln, head[1] - u.y * ln)  # хвост: дальний конец тусклее
            pygame.draw.line(surf, color, tail, head, w)
        pygame.draw.circle(surf, (255, 250, 220), head, 2)


def wrap_text(font, text, max_w, max_lines=4):
    """Перенос по словам в строки не шире max_w; больше max_lines — хвост уходит в многоточие."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if font.size(trial)[0] <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" ,.;:") + "…"
    return lines


def speech_ms(text):
    """Сколько держать облачко: чтение — около 14 знаков в секунду, не меньше двух секунд."""
    return max(2400, min(7500, 1500 + 70 * len(text)))


def draw_speech(surf, speech, cam, zoom=1, hint=False, avoid=None):
    """Реплика облачком над головой: тёмное стекло, имя говорящего сверху, 2–3 строки; хвостик
    показывает на говорящего. hint — золотая кайма (разговор, который стоит подслушать).
    avoid — прямоугольник (герой), который облачко старается не закрывать."""
    from .common import _font
    from .hud import _f
    font = _font(17)
    ent = speech["ent"]
    r = _z(visible_rect(ent, cam), zoom)
    sw, sh = surf.get_size()
    if r.right < 0 or r.left > sw or r.bottom < 0 or r.top > sh:
        return                       # говорящий вне экрана — облачко не «летит» за краем
    lines = wrap_text(font, speech["text"], 270)
    rendered = [font.render(ln, True, (238, 232, 220)) for ln in lines]
    name = getattr(ent, "name", "") or ""
    nt = _f(12, True).render(name[:1].upper() + name[1:], True, (240, 190, 90)) if name else None
    lh = rendered[0].get_height() + 1
    tw = max([t.get_width() for t in rendered] + [nt.get_width() if nt else 0])
    head = 16 if nt else 0
    box = pygame.Rect(0, 0, tw + 26, lh * len(rendered) + 14 + head)
    box.midbottom = (r.centerx, r.top - 14)
    box.left = max(4, min(box.left, sw - box.w - 4))
    below = box.top < 4              # над головой нет места — облачко под говорящим, хвостик вверх
    if below:
        box.top = r.bottom + 14
    if avoid is not None and ent is not None and box.colliderect(avoid) and not avoid.colliderect(r):
        for dx in (avoid.right + 8 - box.left, avoid.left - 8 - box.right):   # закрыло героя — в сторону
            moved = box.move(dx, 0)
            if 4 <= moved.left and moved.right <= sw - 4 and moved.left - 10 < r.centerx < moved.right + 10:
                box = moved
                break
    tx = max(14, min(box.w - 14, r.centerx - box.left))      # хвостик всегда показывает на говорящего
    alpha = min(255, speech["t"] // 2)
    bubble = pygame.Surface((box.w, box.h + 11), pygame.SRCALPHA)
    fill = (18, 16, 14, min(alpha, 230))
    gold = hint or speech.get("hint")
    border = (240, 190, 90, alpha) if gold else (255, 255, 255, min(alpha, 70))
    oy = 11 if below else 0
    pygame.draw.rect(bubble, fill, (0, oy, box.w, box.h), border_radius=9)
    if below:
        tail = [(tx - 7, oy + 1), (tx, 0), (tx + 7, oy + 1)]
    else:
        tail = [(tx - 7, box.h - 1), (tx, box.h + 10), (tx + 7, box.h - 1)]
    pygame.draw.polygon(bubble, fill, [tail[0], tail[2], tail[1]])
    pygame.draw.rect(bubble, border, (0, oy, box.w, box.h), 1 + bool(gold), border_radius=9)
    pygame.draw.lines(bubble, border, False, tail, 1 + bool(gold))
    if nt:
        nt.set_alpha(alpha)
        bubble.blit(nt, (13, oy + 6))
    for i, t in enumerate(rendered):
        t.set_alpha(alpha)
        bubble.blit(t, (13, oy + 6 + head + i * lh))
    surf.blit(bubble, (box.left, box.top - (oy and 11)))


def draw_throws(surf, combat, cam):
    """Летящая граната/бутылка — дугой, с тенью на земле."""
    for th in combat.throws:
        k = min(1.0, th["t"] / th["dur"])
        pos = th["from"].lerp(th["to"], k)
        if th["kind"] == "rocket":   # ракета — прямо, с огненным хвостом
            x, y = (int(c) for c in cam.p(pos.x, pos.y))
            tail = th["from"].lerp(th["to"], max(0.0, k - 0.08))
            tx, ty = (int(c) for c in cam.p(tail.x, tail.y))
            pygame.draw.line(surf, (255, 160, 50), (tx, ty), (x, y), 4)
            pygame.draw.circle(surf, (90, 95, 80), (x, y), 5)
            continue
        lift = 4 * 60 * k * (1 - k)
        x, y = (int(c) for c in cam.p(pos.x, pos.y))
        pygame.draw.ellipse(surf, (0, 0, 0), (x - 5, y - 2, 10, 5))
        color = {"grenade": (80, 100, 60), "plasma": (90, 230, 120), "pulse": (110, 170, 255)}.get(
            th["kind"], (150, 190, 110))
        pygame.draw.circle(surf, (20, 18, 14), (x, int(y - lift)), 6)
        pygame.draw.circle(surf, color, (x, int(y - lift)), 4)
        if th["kind"] == "molotov":
            pygame.draw.circle(surf, (255, 170, 60), (x + 3, int(y - lift) - 5), 3)


def draw_blasts(surf, combat, cam):
    """Взрыв покадрово (assets/fx/combat): граната и ракета — огненный шар с дымом, коктейль — огонь,
    плазма — зелёный всплеск. Нет кадров — простые круги."""
    from ..combat import BLAST_MS
    for b in combat.blasts:
        q = b["t"] / BLAST_MS
        x, y = cam.p(b["pos"].x, b["pos"].y)
        kind = b["kind"]
        if kind == "plasma":
            ok = vfx.draw(surf, "plasma_splash", (x, y), q=q, height=120)
        elif kind == "molotov":
            ok = vfx.draw(surf, "explosion_small", (x, y), q=min(0.99, q * 1.6), height=80)
            for j, (dx, dy) in enumerate(((-18, 6), (14, 10), (0, -4))):
                vfx.draw(surf, "fire" if j % 2 else "fire2", (x + dx, y + dy + 12), frame=b["t"] / 30 + j * 21,
                         height=60 * min(1.0, q * 5), alpha=255 * min(1.0, (1 - q) * 3))
        else:
            ok = fx_styles.blast(surf, b, x, y)
        if ok:
            if q < 0.12:
                _glow(surf, (x, y - 10), 60, (255, 200, 120), 1 - q / 0.12)
            continue
        k = min(1.0, q * 1.5)
        x, y = int(x), int(y)
        r = int(20 + 70 * k)
        layer = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        c = (r + 2, r + 2)
        a = max(0, int(255 * (1 - k)))
        fire = {"molotov": (255, 110, 30), "plasma": (110, 255, 120), "pulse": (120, 180, 255)}.get(
            kind, (255, 140, 40))
        pygame.draw.circle(layer, (70, 60, 50, a // 2), c, r)
        pygame.draw.circle(layer, (*fire, a), c, max(4, int(r * (0.8 - 0.5 * k))))
        surf.blit(layer, (x - c[0], y - c[1] - 10))


_DARK = {}


def draw_darkness(surf, center, dark=200, radius=420):
    """Под землёй светло только рядом с героем — фонарик, как в Fallout 3.
    dark — насколько темно вдали (0..255, у каждой карты своё)."""
    dark = 200 if dark is True else int(dark)
    size = surf.get_size()
    key = (size, radius, dark)
    if key not in _DARK:
        w, h = size
        mask = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)
        mask.fill((6, 5, 8, dark))
        for i in range(radius, 0, -6):
            a = int(dark * (i / radius) ** 1.6)
            pygame.draw.circle(mask, (6, 5, 8, a), (w, h), i)
        _DARK[key] = mask
    mask = _DARK[key]
    surf.blit(mask, (center[0] - mask.get_width() // 2, center[1] - mask.get_height() // 2))


# ------------------------------------------------------------ роли врагов (src/ai_roles.py)
ROLE_BADGE = {"medic": ("+", (70, 170, 90)), "commander": ("К", (200, 160, 40)), "sniper": ("С", (180, 50, 50)),
              "gunner": ("П", (170, 90, 40)), "grenadier": ("Г", (150, 110, 60)), "shield": ("Щ", (90, 110, 150)),
              "runner": ("!", (200, 120, 40)), "flanker": ("Ф", (120, 80, 150)), "cover": ("У", (110, 120, 110)),
              "ambush": ("З", (90, 90, 90))}


def draw_role_badges(surf, game, cam, zoom=1):
    """Значок роли слева от полоски HP и щит, если враг сейчас за укрытием от героя."""
    combat = game.combat
    if not combat.active:
        return
    _, font_small = fonts()
    me = game.player
    shooters = [e for e in combat.enemies_in_combat() if e.ai in ("ranged", "turret") and not getattr(e, "hidden", False)]
    covered = sum(1 for e in shooters if combat.in_cover(e, me))
    if covered and me.alive:                   # герой за укрытием: щит и от скольких стрелков прикрыт
        r = _z(visible_rect(me, cam), zoom)
        x, y = r.centerx - 26, health_bar_y(r) + 2
        pts = [(x - 6, y - 7), (x + 6, y - 7), (x + 6, y), (x, y + 7), (x - 6, y)]
        pygame.draw.polygon(surf, (20, 16, 12), [(px + 1, py + 1) for px, py in pts])
        pygame.draw.polygon(surf, (120, 200, 130), pts)
        if len(shooters) > 1:
            t = font_small.render(f"{covered}/{len(shooters)}", True, (200, 235, 200))
            surf.blit(t, t.get_rect(midright=(x - 9, y)))
    for f in combat.enemies_in_combat():
        if getattr(f, "hidden", False) or game.hidden_by_roof(f):
            continue
        r = _z(visible_rect(f, cam), zoom)
        y = health_bar_y(r) + 2
        x = r.centerx - 26
        role = getattr(f, "role", None)
        if role in ROLE_BADGE:
            glyph, col = ROLE_BADGE[role]
            pygame.draw.circle(surf, (20, 16, 12), (x, y), 8)
            pygame.draw.circle(surf, col, (x, y), 7)
            t = font_small.render(glyph, True, (250, 245, 230))
            surf.blit(t, t.get_rect(center=(x, y)))
            x -= 18
        if combat.in_cover(game.player, f):
            pts = [(x - 6, y - 7), (x + 6, y - 7), (x + 6, y), (x, y + 7), (x - 6, y)]
            pygame.draw.polygon(surf, (20, 16, 12), [(px + 1, py + 1) for px, py in pts])
            pygame.draw.polygon(surf, (170, 180, 190), pts)
        if getattr(f, "broken", False):
            t = font_small.render("бежит", True, (230, 200, 120))
            surf.blit(t, t.get_rect(midleft=(r.centerx + 22, y + 12)))


def draw_role_warnings(surf, combat, cam):
    """Предупреждения, на которые можно ответить: луч снайпера и сектор пулемётчика."""
    if not combat.active:
        return
    from .. import ai_roles
    from ..combat import tile_of
    T = S.TILE
    pulse = 0.6 + 0.4 * abs(((pygame.time.get_ticks() // 8) % 200) - 100) / 100
    for e in combat.enemies_in_combat():
        if getattr(e, "role", None) == "sniper" and getattr(e, "aiming", None) is not None and e.aiming.alive:
            a, b = cam.p(*e.rect.center), cam.p(*e.aiming.rect.center)
            pygame.draw.line(surf, (int(255 * pulse), 30, 30), a, b, 2)
            pygame.draw.circle(surf, (255, 40, 40), (int(b[0]), int(b[1])), 5, 1)
        if getattr(e, "role", None) == "gunner" and getattr(e, "overwatch", None):
            gx, gy = tile_of(e)
            rng = e.overwatch["range"]
            shade = pygame.Surface((T, T), pygame.SRCALPHA)
            shade.fill((230, 60, 40, int(55 * pulse)))
            for ty in range(gy - rng, gy + rng + 1):
                for tx in range(gx - rng, gx + rng + 1):
                    if ai_roles.in_sector(combat, e, (tx, ty)):
                        sx, sy = cam.p(tx * T, ty * T)
                        surf.blit(shade, (int(sx), int(sy)))


def draw_sparks(surf, combat, cam):
    for sp in combat.sparks:
        k = 1 - sp["t"] / sp["life"]
        x, y = cam.p(sp["pos"].x, sp["pos"].y)
        col = (255, int(200 + 55 * k), int(120 * k))
        tail = sp["vel"] * 18
        pygame.draw.line(surf, col, (x, y), (x - tail.x, y - tail.y), 2 if k > 0.5 else 1)


# ---------------------------------------------------------------- выстрелы и взмахи по профилю оружия
_GLOW = {}


def _glow_img(r, color):
    """Круглое свечение на чёрном: рисуется сложением (BLEND_ADD) — чёрное ничего не добавляет."""
    key = (r, color)
    img = _GLOW.get(key)
    if img is None:
        img = pygame.Surface((2 * r + 2, 2 * r + 2))
        for i in range(r, 0, -1):
            k = (1 - i / r) ** 1.6
            pygame.draw.circle(img, tuple(int(c * k) for c in color), (r + 1, r + 1), i)
        if len(_GLOW) > 400:
            _GLOW.clear()
        _GLOW[key] = img
    return img


def _glow(surf, pos, r, color, k=1.0):
    r = max(2, int(r))
    if k <= 0:
        return
    col = tuple(min(255, int(c * k)) for c in color)
    col = tuple(c // 8 * 8 for c in col)                     # шаг цвета — чтобы кэш не пух
    img = _glow_img(r, col)
    surf.blit(img, (int(pos[0]) - r - 1, int(pos[1]) - r - 1), special_flags=pygame.BLEND_ADD)


def _blob(surf, pos, r, color, alpha):
    """Плотное цветное пятно обычным смешиванием: на светлом песке сложение выцветает в белое."""
    r = max(1, int(r))
    alpha = max(0, min(255, int(alpha)))
    if not alpha:
        return
    sh = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
    pygame.draw.circle(sh, (*color, alpha), (r, r), r)
    surf.blit(sh, (int(pos[0]) - r, int(pos[1]) - r))


def _line(surf, color, a, b, w, alpha=255, outline=True):
    """Линия с тёмной подложкой — читается и на песке, и на асфальте."""
    box = pygame.Rect(min(a[0], b[0]) - w - 2, min(a[1], b[1]) - w - 2, abs(a[0] - b[0]) + 2 * w + 5,
                      abs(a[1] - b[1]) + 2 * w + 5)
    lay = pygame.Surface(box.size, pygame.SRCALPHA)
    pa, pb = (a[0] - box.x, a[1] - box.y), (b[0] - box.x, b[1] - box.y)
    if outline:
        pygame.draw.line(lay, (30, 22, 16, int(alpha * 0.55)), pa, pb, w + 2)
    pygame.draw.line(lay, (*color, int(alpha)), pa, pb, w)
    surf.blit(lay, box.topleft)


def _puff(surf, pos, u, seed, color=(150, 130, 100)):
    """Облачко пыли там, куда ушла пуля: расползается и тает."""
    rnd = (seed * 9301 + 49297) % 1
    for i in range(4):
        a = rnd * 6.28 + i * 1.7
        off = (math.cos(a) * 5 * u, math.sin(a) * 3 * u - 6 * u)
        rad = int(3 + 7 * u)
        sh = pygame.Surface((2 * rad, 2 * rad), pygame.SRCALPHA)
        pygame.draw.circle(sh, (*color, int(150 * (1 - u))), (rad, rad), rad)
        surf.blit(sh, (pos[0] + off[0] - rad, pos[1] + off[1] - rad))


_BEAM = {}


def _beam_img(length, color):
    """Луч лазера: полоса с мягким свечением поперёк (ядро почти белое), обычное смешивание — видно и на песке."""
    key = (length // 4 * 4, color)
    img = _BEAM.get(key)
    if img is None:
        h = 22
        col = pygame.Surface((1, h), pygame.SRCALPHA)
        for y in range(h):
            d = abs(y - (h - 1) / 2)
            glow = math.exp(-(d / 4.2) ** 2)
            core = math.exp(-(d / 1.3) ** 2)
            c = tuple(int(cc + (255 - cc) * core * 0.9) for cc in color)
            col.set_at((0, y), (*c, int(255 * min(1.0, glow * 0.75 + core))))
        img = pygame.transform.scale(col, (max(2, key[0]), h))
        if len(_BEAM) > 200:
            _BEAM.clear()
        _BEAM[key] = img
    return img


def _draw_beam(surf, a, b, color, alpha):
    d = b - a
    ln = int(d.length())
    if ln < 2:
        return
    img = _beam_img(ln, color)
    ang = math.degrees(math.atan2(d.y, d.x))
    rot = pygame.transform.rotate(img, -ang)
    rot.set_alpha(int(alpha))
    mid = (a + b) / 2
    surf.blit(rot, (int(mid.x - rot.get_width() / 2), int(mid.y - rot.get_height() / 2)))


def draw_shots(surf, combat, cam):
    """Как в Fallout: пуля невидима — вспышка у ствола и попадание; лучи лазера, сгустки плазмы и струя
    огнемёта — видны. Картинка — покадровые эффекты (src/vfx.py, assets/fx/combat), у ближнего боя — след взмаха."""
    for sh in getattr(combat, "shots", ()):
        t = sh["t"]
        if t < 0:
            continue
        kind, travel, after = sh["kind"], sh["travel"], sh["after"]
        a = pygame.Vector2(cam.p(*sh["from"]))
        b = pygame.Vector2(cam.p(*sh["to"]))
        if sh.get("mz") and sh.get("ent") is not None and hasattr(cam, "foot"):   # 3D: от дула в кадре
            if sh.get("mzs"):                       # дуло текущего кадра — вспышка не отстаёт от ствола при отдаче
                sh["mz"] = sh["mzs"][min(len(sh["mzs"]) - 1, sh["mzi"] + int(t / sh["mzms"]))]
            fx_, fy_ = cam.foot(sh["ent"])
            a = pygame.Vector2(fx_ + sh["mz"][0], fy_ + sh["mz"][1])
        d = b - a
        u = d.normalize() if d.length() else pygame.Vector2(1, 0)
        perp = pygame.Vector2(-u.y, u.x)
        deg = math.degrees(math.atan2(u.y, u.x))
        seed = sh.get("seed", 0.5)
        flash = sh.get("flash", 0)
        muzzle = a + u * 4
        if sh.get("barrel") is not None or (sh.get("mz") and sh["mz"][2] is not None):
            bdeg = sh["barrel"] if sh.get("barrel") is not None else sh["mz"][2]
            # точка дула из кадров 3D — уже срез ствола; толчок вперёд нужен только старым спрайтам
            push = 0 if sh.get("mz") else 2
            muzzle = a + pygame.Vector2(math.cos(math.radians(bdeg)), math.sin(math.radians(bdeg))) * push
        else:
            bdeg = deg                                               # вспышка — по стволу, а не на цель
        if flash and t < 90 and sh.get("burst") is None:           # вспышка у ствола (одиночный выстрел)
            q = t / 90
            if kind == "plasma":
                vfx.draw(surf, "plasma", muzzle + u * 4, frame=t / 16, height=flash * 2.2, alpha=255 * (1 - q))
            elif kind == "laser":
                vfx.draw(surf, "laser_hit", muzzle + u * 2, q=0.15 + q * 0.6, height=flash * 1.6)
            elif sh.get("burst") is None:
                st = 1.5 if kind == "pellets" else 1.0
                vfx.draw(surf, "muzzle", muzzle, q=q, height=flash * 2.0, angle=bdeg, stretch=st)
                _glow(surf, muzzle + u * flash * 0.8, flash * 1.4, (255, 190, 90), 0.5 * (1 - q))
        bi = sh.get("burst")
        if bi is not None and flash and t < 55:                      # очередь: короткие вспышки, длинная/короткая
            q = t / 55
            long_ = (bi + int(seed * 2)) % 2 == 0
            jit = (seed - 0.5) * 14
            vfx.draw(surf, "muzzle", muzzle, q=0.1 + q * 0.6, height=flash * (2.1 if long_ else 1.7),
                     angle=bdeg + jit, stretch=1.5 if long_ else 0.9)
            _glow(surf, muzzle + u * flash * 0.8, flash * 1.3, (255, 190, 90), 0.5 * (1 - q))
        if kind == "bullet":
            if sh.get("miss") and travel <= t < travel + after:     # пуля ушла в землю за целью: пыль
                vfx.draw(surf, "dust", b, q=(t - travel) / after, height=30, flip=seed > 0.5)
        elif kind == "pellets":
            if travel <= t < travel + after:
                q = (t - travel) / after
                for i in range(5 if sh.get("miss") else 3):
                    j = math.sin(seed * 50 + i * 2.3)
                    p = b + perp * (j * 22) + u * (math.cos(seed * 70 + i * 1.9) * 10)
                    qi = q * 1.15 - i * 0.04
                    if sh.get("miss"):
                        vfx.draw(surf, "dust", p, q=qi, height=18 + 4 * (i % 2), flip=i % 2 == 0)
        elif kind == "laser":
            fx_styles.laser(surf, sh, a, b, u, t)
        elif kind == "plasma":
            fx_styles.plasma(surf, sh, a, b, u, t)
        elif kind == "flame":
            fx_styles.flame(surf, sh, a, b, u, t)
        elif kind == "thrown":                                       # нож / копьё летит, вращаясь
            if t < travel:
                q = t / max(1, travel)
                p = a + d * q - pygame.Vector2(0, 40 * q * (1 - q))     # дуга броска
                ln = sh.get("len", 10)
                spin = t / 45 if ln < 15 else math.atan2(u.y, u.x)      # копьё летит остриём вперёд
                v = pygame.Vector2(math.cos(spin), math.sin(spin)) * ln / 2
                col = (205, 210, 220) if ln < 15 else (150, 115, 75)
                _line(surf, col, p - v, p + v, 3 if ln < 15 else 4)
                if ln >= 15:
                    _line(surf, (215, 220, 225), p + v * 0.6, p + v * 1.15, 4)
        elif kind.startswith("swing_"):
            _draw_swing(surf, kind, b, u, t / after, seed)


def _draw_swing(surf, kind, b, u, q, seed):
    """След взмаха: серп у цели; у тяжёлого — пыль от удара."""
    if q >= 1:
        return
    heavy = kind == "swing_heavy"
    rad = 34 if heavy else 26
    col = {"swing_blade": (240, 246, 255), "swing_blunt": (215, 190, 150),
           "swing_heavy": (235, 205, 150)}[kind]
    base = math.atan2(u.y, u.x)
    span = 2.4 if heavy else 2.0
    sweep = min(1.0, q / 0.35)                               # серп «прорисовывается» за взмахом
    outer, inner = [], []
    n = 14
    for i in range(n + 1):
        kk = i / n * sweep
        ang = base - math.pi / 2 - span / 2 + span * kk
        thick = (0.10 + 0.32 * math.sin(math.pi * kk)) * rad * (1.3 if heavy else 1.0)
        c = pygame.Vector2(math.cos(ang), math.sin(ang) * 0.6)
        outer.append(b + c * rad)
        inner.append(b + c * (rad - thick))
    pts = outer + inner[::-1]
    if len(pts) >= 3:
        box = pygame.Rect(b.x - rad - 6, b.y - rad - 6, 2 * rad + 12, 2 * rad + 12)
        lay = pygame.Surface(box.size, pygame.SRCALPHA)
        loc = [(p_.x - box.x, p_.y - box.y) for p_ in pts]
        fade = 1 - max(0.0, (q - 0.35) / 0.65)
        pygame.draw.polygon(lay, (35, 26, 18, int(150 * fade)), loc, 0)
        lay2 = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.polygon(lay2, (*col, int(235 * fade)), loc, 0)
        surf.blit(lay, (box.x + 1, box.y + 2))              # тёмная подложка чуть ниже — объём
        surf.blit(lay2, box.topleft)
        if kind == "swing_blade" and q < 0.45:
            _glow(surf, outer[-1], 7, (255, 255, 255), 1.2 * (1 - q / 0.45))
    if heavy:
        vfx.draw(surf, "dust", (b.x, b.y + 30), q=q, height=34, flip=seed > 0.5)
        if q < 0.5:
            _glow(surf, b, 18, (255, 220, 160), 0.8 * (1 - q / 0.5))