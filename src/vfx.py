"""Покадровые эффекты боя из assets/fx/combat (листы собирает tools/vfx/pack_vfx.py; Unity Labs, CC0).

  vfx.draw(surf, "fire", pos, frame=t / 33, height=70)                  # огонь на цели, петля
  vfx.draw(surf, "muzzle", pos, q=t / 70, height=22, angle=deg)          # вспышка, разовая, повёрнута по стволу

pos — точка якоря (у огня — основание, у вспышки — дуло). q — доля 0..1 разового эффекта, frame — номер кадра
(для петли берётся по модулю). height — высота на экране в px (ширина — по пропорциям). Повороты и масштабы
кэшируются с шагом, чтобы не пересчитывать каждый кадр. Нет файлов — эффект молча не рисуется.
"""
import json
import math
from pathlib import Path

import pygame

DIR = Path("assets/fx/combat")
_INDEX = None
_FRAMES = {}
_CACHE = {}


def index():
    global _INDEX
    if _INDEX is None:
        p = DIR / "index.json"
        _INDEX = json.loads(p.read_text()) if p.exists() else {}
    return _INDEX


def frames(key):
    fr = _FRAMES.get(key)
    if fr is None:
        e = index().get(key)
        if not e:
            return None
        sheet = pygame.image.load(str(DIR / f"{key}.png"))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert_alpha()
        w, h, cols = e["w"], e["h"], e["cols"]
        fr = [sheet.subsurface((i % cols * w, i // cols * h, w, h)).copy() for i in range(e["n"])]
        _FRAMES[key] = fr
    return fr


def count(key):
    e = index().get(key)
    return e["n"] if e else 0


def _img(key, i, hq, ang, sx):
    ck = (key, i, hq, ang, sx)
    img = _CACHE.get(ck)
    if img is None:
        src = frames(key)[i]
        e = index()[key]
        h = hq / 2
        w = max(1, round(e["w"] * h / e["h"] * sx / 8))
        img = pygame.transform.smoothscale(src, (w, max(1, round(h))))
        if ang:
            img = pygame.transform.rotate(img, -ang)
        if len(_CACHE) > 4000:
            _CACHE.clear()
        _CACHE[ck] = img
    return img


def draw(surf, key, pos, q=None, frame=None, height=None, angle=0.0, alpha=255, stretch=1.0, flip=False):
    """Кадр эффекта с якорем в pos. angle — градусы, по часовой от «вправо» (экранная Y вниз).
    stretch — вытянуть по длине (вспышка дробовика длиннее). Возвращает False, если рисовать нечего."""
    fr = frames(key)
    if not fr or alpha <= 0:
        return False
    e = index()[key]
    n = len(fr)
    if frame is not None:
        i = int(frame) % n if e["loop"] else min(n - 1, max(0, int(frame)))
    else:
        if q is None or q >= 1 or q < 0:
            return False
        i = min(n - 1, int(q * n))
    h = height or e["h"]
    hq = max(2, int(round(h * 2)))                          # высота с шагом 0.5 px
    ang = int(round(angle / 6.0)) * 6 % 360                  # поворот с шагом 6°
    sx = max(1, int(round(stretch * 8)))
    img = _img(key, i, hq, ang, sx)
    if flip:
        img = pygame.transform.flip(img, True, False)
    # якорь: точка (ax, ay) исходного кадра → после масштаба и поворота
    sw = e["w"] * (hq / 2) / e["h"] * sx / 8
    shh = hq / 2
    ax, ay = e["anchor"]
    if flip:
        ax = 1 - ax
    vx, vy = (ax - 0.5) * sw, (ay - 0.5) * shh               # от центра кадра
    if ang:
        r = math.radians(ang)
        vx, vy = vx * math.cos(r) - vy * math.sin(r), vx * math.sin(r) + vy * math.cos(r)
    cx, cy = pos[0] - vx, pos[1] - vy
    if alpha < 255:
        img.set_alpha(int(alpha))
        surf.blit(img, (int(cx - img.get_width() / 2), int(cy - img.get_height() / 2)))
        img.set_alpha(255)          # не None: None сбрасывает смешивание, и кадр из кэша ляжет чёрным квадратом
    else:
        surf.blit(img, (int(cx - img.get_width() / 2), int(cy - img.get_height() / 2)))
    return True
