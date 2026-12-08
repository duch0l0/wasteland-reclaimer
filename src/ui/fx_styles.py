"""Картинка лазера, плазмы, огнемёта и взрыва гранаты/ракеты (выбрано автором 07.12 по гифкам в игре:
лазер — толстый луч с бегущими импульсами, плазма — росчерк со следом, огнемёт — сплошной язык пламени,
граната — огненный шар без чёрного дыма).

Логику (время, отдачу, урон) не трогают: только рисуют выстрел sh из combat.shots или взрыв из combat.blasts.
"""
import math

import pygame

from .. import vfx


def _cu():
    from . import combat_ui
    return combat_ui


def _rnd(seed, i):
    x = math.sin(seed * 12.9898 + i * 78.233) * 43758.5453
    return x - math.floor(x)


def sparks(surf, p, q, seed, color=(255, 200, 120), n=9, speed=46, up=0.0, width=2, along=None):
    """Искры веером из точки: летят, падают, гаснут; along — основное направление (вектор), иначе во все стороны."""
    if q >= 1:
        return
    for i in range(n):
        if along is not None:
            ang = math.atan2(along.y, along.x) + (_rnd(seed, i) - 0.5) * 2.2
        else:
            ang = _rnd(seed, i) * 6.283
        sp = speed * (0.5 + _rnd(seed, i + 40))
        dx, dy = math.cos(ang) * sp, math.sin(ang) * sp * 0.7 - up
        x0 = p[0] + dx * q
        y0 = p[1] + dy * q + 40 * q * q
        tail = 0.12
        x1 = p[0] + dx * max(0.0, q - tail)
        y1 = p[1] + dy * max(0.0, q - tail) + 40 * max(0.0, q - tail) ** 2
        k = 1 - q
        col = (color[0], int(color[1] * (0.6 + 0.4 * k)), int(color[2] * k))
        pygame.draw.line(surf, col, (x1, y1), (x0, y0), width if k > 0.5 else 1)


# ---------------------------------------------------------------- лазер
def laser(surf, sh, a, b, u, t):
    cu = _cu()
    after = sh["after"]
    seed = sh.get("seed", 0.5)
    col = tuple(sh.get("color") or (255, 40, 30))
    # толстый луч, по нему бегут импульсы; на цели прожиг и искры
    if t < after:
        k = (1 - t / after) ** 1.1
        cu._draw_beam(surf, a + u * 6, b, col, 255 * k)
        ln = (b - a).length()
        for j in range(int(ln // 26) + 1):     # бегущие светлые сгустки
            s = (j * 26 + t * 0.9) % max(1, ln)
            p = a + u * s
            pygame.draw.ellipse(surf, (255, 235, 225), (p.x - 4, p.y - 2, 8, 4))
        vfx.draw(surf, "laser_hit", b, q=t / after, height=30)
    sparks(surf, b, min(1.0, t / 360), seed, (255, 110, 70), n=12, speed=56)


# ---------------------------------------------------------------- плазма
def plasma(surf, sh, a, b, u, t):
    cu = _cu()
    travel, after = sh["travel"], sh["after"]
    seed = sh.get("seed", 0.5)
    green = (120, 255, 110)
    deg = math.degrees(math.atan2(u.y, u.x))
    d = b - a
    if t < travel:
        p = a + d * (t / max(1, travel))
        # вытянутый росчерк со следом
        tail0 = a + d * max(0.0, (t - 35) / max(1, travel))
        cu._line(surf, (60, 200, 70), tail0, p, 5, 150)
        cu._line(surf, (200, 255, 190), tail0 + (p - tail0) * 0.5, p, 2, 220, outline=False)
        vfx.draw(surf, "plasma", p, frame=t / 20, height=16, angle=deg, stretch=2.4)
        cu._glow(surf, p, 12, green, 0.6)
    elif t < travel + after:
        q = (t - travel) / after
        # всплеск без дыма + капли + лужица свечения
        if q < 0.35:
            vfx.draw(surf, "plasma", b, frame=t / 20, height=20 + 46 * q / 0.35, alpha=255 * (1 - q / 0.35))
        sparks(surf, b, q, seed, (150, 255, 140), n=12, speed=44, up=20, width=3)
        cu._blob(surf, (b.x, b.y + 30), 12 * (0.6 + q), (90, 230, 90), 110 * (1 - q))
        cu._glow(surf, b, 22, green, 1 - q)


# ---------------------------------------------------------------- огнемёт
def flame(surf, sh, a, b, u, t):
    cu = _cu()
    travel, after = sh["travel"], sh["after"]
    seed = sh.get("seed", 0.5)
    d = b - a
    ln = d.length()
    deg = math.degrees(math.atan2(u.y, u.x))
    fade = 1.0 if t < travel else max(0.0, 1 - (t - travel) / after)
    jet = 1.0 if t < travel + 300 else max(0.0, 1 - (t - travel - 300) / 220)
    reach = min(1.0, t / max(1, travel + 80))
    nozzle = a + u * 8
    if jet > 0:                                    # сплошной язык пламени, основание у сопла, конец — на цели
        L = ln * reach * 1.45                       # верх кадра — дым, сам язык ≈ 70 % высоты
        for j, (key, off, wid) in enumerate((("fire", -4, 0.42), ("fire2", 5, 0.36), ("fire", 0, 0.3))):
            vfx.draw(surf, key, nozzle, frame=t / 28 + j * 23 + seed * 40, height=max(6, L),
                     angle=deg + 90 + off * (1 - reach * 0.5), stretch=wid, alpha=255 * jet)
        vfx.draw(surf, "fireball_hot", nozzle + u * 6, frame=t / 30, height=18, alpha=230 * jet)
    if t >= travel * 0.7:                          # огонь на цели
        grow = min(1.0, (t - travel * 0.7) / 140)
        hgt = 112 * (0.4 + 0.6 * grow)
        vfx.draw(surf, "fire", b + pygame.Vector2(-6, 14), frame=t / 30 + seed * 64, height=hgt, alpha=255 * fade)
        vfx.draw(surf, "fire2", b + pygame.Vector2(8, 16), frame=t / 30 + 20, height=hgt * 0.8, alpha=230 * fade)
        if fade < 0.8:
            vfx.draw(surf, "smoke", b + pygame.Vector2(0, -20), frame=t / 40, height=70,
                     alpha=150 * (1 - fade) * fade * 2)
    if jet > 0:
        cu._glow(surf, nozzle, 16, (255, 170, 70), 0.6 * jet)


# ---------------------------------------------------------------- взрыв гранаты / ракеты
def _debris(surf, p, q, seed, n=10):
    for i in range(n):
        ang = -math.pi * (0.1 + 0.8 * _rnd(seed, i))
        sp = 70 + 60 * _rnd(seed, i + 9)
        x = p[0] + math.cos(ang) * sp * q
        y = p[1] + math.sin(ang) * sp * q * 1.4 + 160 * q * q
        if y > p[1] + 14:
            continue
        s = 2 + int(2 * _rnd(seed, i + 20))
        pygame.draw.rect(surf, (45, 36, 28), (x, y, s, s))


def blast(surf, b, x, y):
    """Взрыв гранаты/ракеты. Возвращает True, если нарисовал."""
    from ..combat import BLAST_MS
    cu = _cu()
    q = b["t"] / BLAST_MS
    seed = (b["pos"].x * 0.013 + b["pos"].y * 0.007) % 1
    ground = (x, y + 18)
    # пыльное кольцо по земле
    r = 20 + 80 * min(1.0, q * 2.2)
    ring = pygame.Surface((int(r * 2), int(r * 0.8)), pygame.SRCALPHA)
    pygame.draw.ellipse(ring, (170, 150, 115, int(130 * max(0.0, 1 - q * 2))), ring.get_rect(), max(2, int(10 * (1 - q))))
    surf.blit(ring, (ground[0] - r, ground[1] - r * 0.4))
    # огненный шар без чёрного дыма
    if q < 0.55:
        k = q / 0.55
        vfx.draw(surf, "fireball_hot", (x, y - 10 - 20 * k), frame=b["t"] / 30, height=40 + 70 * min(1.0, k * 3),
                 alpha=255 * (1 - k ** 2))
        vfx.draw(surf, "fireball", (x, y - 16 - 30 * k), frame=b["t"] / 30 + 9, height=60 + 60 * k,
                 alpha=220 * (1 - k))
    vfx.draw(surf, "dust", ground, q=q, height=90, alpha=200)
    if q < 0.1:
        cu._glow(surf, (x, y - 10), 70, (255, 210, 140), 1 - q / 0.1)
    _debris(surf, (x, y), min(1.0, q * 1.6), seed)
    return True
