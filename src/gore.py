"""
Кровь и ошмётки при попаданиях.

Частица летит в мировых координатах: позиция на земле (x, y) и высота z над
ней; гравитация тянет z вниз. Упав, капля становится пятном на полу
локации (level.stains) и остаётся там — как в Fallout, где после боя
видно, где он был.

  удар в ближнем бою — несколько брызг;
  выстрел — больше крови и кусочки плоти;
  крит или смертельный выстрел — ошмётки с уровня головы, осколки кости.
"""
import math
import random
from functools import lru_cache
from pathlib import Path

import pygame

from . import creature_battle as battle
from .settings import TILE

GRAVITY = 900          # px/с² — падение по высоте
MAX_STAINS = 400       # пятен на локацию; старые исчезают
MAX_POOLS = 60

# косметика (брызги и ошмётки) — свой генератор: число и разлёт частиц не должны
# сдвигать глобальный поток random, от которого зависят бой, лут и квесты
_rng = random.Random()


BLOOD = [(150, 14, 12), (178, 22, 18), (120, 8, 8), (200, 30, 24)]
FLESH = [(170, 60, 60), (140, 40, 45), (196, 96, 90)]
BONE = [(230, 220, 200), (210, 200, 180)]


BLOOD_DIR = Path("assets/fx/blood")


@lru_cache(maxsize=None)
def _decals(kind):
    """Рисованные пятна крови (tools/sprite3d/blood_decals.py): pool — лужи, splat — брызги."""
    out = []
    for f in sorted(BLOOD_DIR.glob(f"{kind}_*.png")):
        im = pygame.image.load(str(f))
        out.append(im.convert_alpha() if pygame.display.get_surface() else im)
    return out


@lru_cache(maxsize=512)
def decal(kind, seed, width, color):
    """Пятно шириной width (шаг 2 px — для кэша), выбор и зеркало — по месту; не-красная кровь — перекрашена."""
    ims = _decals(kind)
    if not ims:
        return None
    im = ims[seed % len(ims)]
    if seed // len(ims) % 2:
        im = pygame.transform.flip(im, True, False)
    w = max(2, width)
    im = pygame.transform.smoothscale(im, (w, max(1, round(im.get_height() * w / im.get_width()))))
    if color[1] > color[0]:                       # зелёная/жёлтая кровь насекомых: серое × свой цвет
        im = pygame.transform.grayscale(im)
        im.fill((min(255, color[0] * 2), min(255, color[1] * 2), min(255, color[2] * 2)),
                special_flags=pygame.BLEND_RGB_MULT)
    return im


def pool_lobes(x, y):
    """Натёки лужи (смещение в долях радиуса, размер) — по месту, чтобы не дрожали от кадра к кадру."""
    r = random.Random(x * 7919 + y)
    return [(0, 0, 1.0)] + [(r.uniform(-.6, .6), r.uniform(-.5, .5), r.uniform(.35, .6)) for _ in range(4)]


class Gore:
    def __init__(self):
        self.parts = []

    def hit(self, level, target_rect, from_pos, kind="melee", crit=False, kill=False, delay_ms=140, target=None):
        """Брызги от попадания: летят от нападавшего (from_pos) через цель."""
        cx, ground = target_rect.centerx, target_rect.bottom - 4
        away = pygame.Vector2(cx - from_pos[0], ground - from_pos[1])
        away = away.normalize() if away.length() else pygame.Vector2(1, 0)
        chest_h, head_h = 38, 60   # высоты груди и головы над землёй, px (спрайт 2× масштаба)

        actor = battle.actor_id(target)
        blood = [battle.blood(actor)] if actor else BLOOD
        flesh = blood if actor in ("radroach","beetle") else FLESH
        if actor:
            height = target.anim.frames_by_action["idle_down"][0].get_bounding_rect().height
            chest_h, head_h = height*.48, height*.74
            if getattr(level, "iso", False):
                ground = target_rect.bottom - TILE//2 + 2

        def spray(n, h, speed, colors, size, spread=0.9, up=(40, 160)):
            for _ in range(n):
                ang = math.atan2(away.y, away.x) + _rng.uniform(-spread, spread)
                v = _rng.uniform(*speed)
                self.parts.append({
                    "x": cx + _rng.uniform(-6, 6), "y": ground + _rng.uniform(-3, 3), "z": h + _rng.uniform(-6, 6),
                    "vx": math.cos(ang) * v, "vy": math.sin(ang) * v * 0.6, "vz": _rng.uniform(*up),
                    "color": _rng.choice(colors), "size": _rng.choice(size), "delay": delay_ms,
                    "level": level})

        if kind == "melee":
            spray(9 if not crit else 16, chest_h, (40, 120), blood, (2, 2, 3))
        else:
            spray(20, chest_h, (80, 220), blood, (2, 3, 3), spread=0.6)
        if actor not in ("radroach", "beetle"):        # накапало под ноги: пятно растёт за секунду
            self.pool(level, cx + away.x * 10, ground + away.y * 6, 16 if crit else 11, delay_ms + 150, blood[0], 400,
                      kind="splat")
            spray(4, chest_h, (60, 170), flesh, (3, 4))
            if crit or kill:  # ошмётки с головы
                spray(12, head_h, (90, 240), blood, (2, 3, 4), spread=1.1, up=(80, 240))
                spray(6, head_h, (70, 200), flesh, (3, 4, 5), spread=1.2, up=(100, 260))
                spray(3, head_h, (60, 180), BONE, (2, 3), spread=1.3, up=(120, 260))

    def dislodge(self, level, target):
        actor = battle.actor_id(target)
        if not actor:
            return
        height = target.anim.frames_by_action["idle_down"][0].get_bounding_rect().height
        ground = target.rect.bottom - (TILE//2-2 if getattr(level, "iso", False) else 4)
        action = getattr(target, "death_action", "die")
        # 08.12: у 3D-наборов разрыв — в первом кадре клипа: куски и фонтан — в миг удара, вместе с уроном
        # (+160 мс шло от рисованных спрайтов — автор: «куски и крит подогнать под урон, чтобы было цельно»)
        start = getattr(target, "death_delay", 0) + (0 if battle.has_clip(actor, "die_v1") else 160)
        away = self._away(target, action)
        for item in battle.pieces(actor, action, target.anim.direction):
            index, delay, zf, fast = item if isinstance(item, tuple) else (item, 0, .55, False)
            angle = self._angle(away, .55)
            # крупный кусок (голова, рука) — подлетает и падает в 1,5–2 клетках; половину тела сносит с ног:
            # валится рядом, не на ноги (медленнее было — кусок висел на теле, будто не оторван)
            heavy = isinstance(index, int) and index >= 8      # строки 8+ — верхняя половина (по направлению)
            speed = _rng.uniform(100, 200) if fast else _rng.uniform(120, 160) if heavy else _rng.uniform(75, 120)
            self.parts.append(dict(level=level, x=target.rect.centerx, y=ground, z=height*zf,
                                   vx=math.cos(angle)*speed, vy=math.sin(angle)*speed*.65,
                                   vz=_rng.uniform(80, 200) if fast else _rng.uniform(70, 100) if heavy
                                   else _rng.uniform(95, 150), actor=actor,
                                   piece=index, spin=_rng.randrange(260), size=6, color=battle.blood(actor),
                                   delay=start + delay))
        if action in battle.POOLS and actor not in ("radroach", "beetle"):   # лужа растекается под телом
            r = battle.POOLS[action] * height / 100
            # тело ложится от стрелка: середина туловища — в ~0.38 роста от ступней в ту сторону
            ox, oy = (math.cos(away) * height * .38, math.sin(away) * height * .22) if away is not None else (0, 0)
            self.pool(level, target.rect.centerx + ox, ground + oy, r, start + 250, battle.blood(actor))
        if action in battle.BURSTS:      # разрыв: фонтан крови и мелкая плоть во все стороны
            self.burst(level, target.rect.centerx, ground, height * battle.BURSTS[action], start,
                       battle.blood(actor), away=away)
        if action == "die_riddled":      # очередь: каждая пуля — свой всплеск
            for t in (-80, 10, 100, 190, 290):
                self.burst(level, target.rect.centerx, ground, height * .6, start + t, battle.blood(actor), n=8, away=away)

    @staticmethod
    def _away(target, action):
        """Направление «от стрелка» (радианы, экран) или None — во все стороны (взрыв, неизвестно откуда)."""
        src = getattr(target, "death_from", None)
        if src is None or action == "die_explosion":
            return None
        dx, dy = target.rect.centerx - src[0], target.rect.centery - src[1]
        return math.atan2(dy, dx) if dx or dy else None

    @staticmethod
    def _angle(away, spread):
        """Конус от стрелка; каждый седьмой — назад, к стрелку (брызги входного отверстия)."""
        if away is None:
            return _rng.uniform(0, math.tau)
        if _rng.random() < .14:
            return away + math.pi + _rng.uniform(-spread, spread)
        return away + _rng.gauss(0, spread * .6)

    @staticmethod
    def pool(level, x, y, r, delay_ms, color, grow_ms=2500, kind="pool"):
        """Лужа крови: растёт из точки до радиуса r за grow_ms (быстро, потом медленно) и остаётся."""
        if not isinstance(getattr(level, "pools", None), list):
            level.pools = []
        level.pools.append((int(x), int(y), r, pygame.time.get_ticks() + delay_ms, grow_ms, color, kind))
        del level.pools[:-MAX_POOLS]

    def burst(self, level, x, ground, z, delay, color, n=30, away=None):
        tones = [color] + BLOOD
        for i in range(n):
            ang = self._angle(away, .7)
            v = _rng.uniform(40, 210)
            flesh = i % 4 == 0
            self.parts.append({"x": x + _rng.uniform(-5, 5), "y": ground + _rng.uniform(-3, 3),
                               "z": z + _rng.uniform(-6, 6), "vx": math.cos(ang) * v, "vy": math.sin(ang) * v * .6,
                               "vz": _rng.uniform(60, 260), "color": _rng.choice(FLESH if flesh else tones),
                               "size": _rng.choice((3, 4, 5) if flesh else (2, 3, 3, 4)), "delay": delay,
                               "level": level})

    def update(self, dt_ms):
        dt = dt_ms / 1000
        alive = []
        for p in self.parts:
            if p["delay"] > 0:
                p["delay"] -= dt_ms
                alive.append(p)
                continue
            if "piece" in p:
                p["spin"] += dt_ms
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vz"] -= GRAVITY * dt
            p["z"] += p["vz"] * dt
            if p["z"] <= 0:  # упала — пятно на полу
                self._stain(p)
            else:
                alive.append(p)
        self.parts = alive

    def _stain(self, p):
        level = p["level"]
        if "piece" in p:
            if not hasattr(level, "remains"):
                level.remains = []
            level.remains.append((int(p["x"]),int(p["y"]),p["actor"],p["piece"],pygame.time.get_ticks()))
            del level.remains[:-MAX_STAINS]
            if p["actor"] not in ("radroach", "beetle") and isinstance(p["piece"], int) and p["piece"] in (0, 1, 2, 7):
                self.pool(level, p["x"], p["y"], 12, 150, p.get("color") or BLOOD[0], 1800)   # натекло из куска
            return
        if not isinstance(getattr(level, "stains", None), list):
            level.stains = []
        grow = 2 if p["color"] in BLOOD else 1
        level.stains.append((int(p["x"]), int(p["y"]), p["size"] + grow, p["color"]))
        if len(level.stains) > MAX_STAINS:
            del level.stains[: len(level.stains) - MAX_STAINS]

    # ------------------------------------------------------------ отрисовка
    @staticmethod
    def draw_ground(surf, level, cam):
        """Пятна на полу — под персонажами."""
        w, h = surf.get_size()
        now = pygame.time.get_ticks()
        for x, y, r, born, grow, color, *kind in getattr(level, "pools", ()):
            if now < born:
                continue
            k = min(1.0, (now - born) / grow)
            k = 1 - (1 - k) ** 2.2                    # растекается быстро, потом медленно
            sx, sy = cam.p(x, y)
            rr = max(1, int(r * k))
            im = decal(kind[0] if kind else "pool", (x * 7919 + y * 31) & 0xffff, rr // 1 * 2, tuple(color))
            if im is not None:                        # рисованная лужа: растёт от середины
                if -rr * 2 < sx < w + rr * 2 and -rr < sy < h + rr:
                    surf.blit(im, im.get_rect(center=(sx, sy)))
                continue
            if -rr < sx < w + rr and -rr < sy < h + rr:
                dark = (color[0] * 3 // 5, color[1] // 2, color[2] // 2)
                fresh = (color[0] * 4 // 5, color[1] * 2 // 3, color[2] * 2 // 3)
                for dx, dy, f in pool_lobes(x, y):    # неровный край: несколько натёков разной величины
                    lr = max(1, int(rr * f))
                    cx, cy = sx + int(dx * rr), sy + int(dy * rr * .5)
                    pygame.draw.ellipse(surf, dark, (cx - lr, cy - lr // 2, lr * 2, lr))
                if rr > 4:                            # середина свежее, край темнее и засох
                    ri = int(rr * .62)
                    pygame.draw.ellipse(surf, fresh, (sx - ri + rr // 8, sy - ri // 2, ri * 2, ri))
        for x, y, size, color in getattr(level, "stains", ()):
            sx, sy = cam.p(x, y)
            if -24 < sx < w + 24 and -16 < sy < h + 16:
                seed = (x * 131 + y * 17) & 0xffff
                im = decal("splat", seed, size * 4 + seed % 3 * 2, tuple(color)) if size >= 3 else None
                if im is not None:                    # крупная капля — рисованный брызг
                    surf.blit(im, im.get_rect(center=(sx, sy)))
                    continue
                c = (color[0] * 9 // 20, color[1] * 2 // 5, color[2] * 2 // 5)  # мелкая — тёмная, засохшая
                pygame.draw.ellipse(surf, c, (sx - size, sy - size // 2, size * 2, size))

        for x,y,actor,index,born in getattr(level, "remains", ()):
            sx,sy = cam.p(x,y)
            if -32 < sx < w+32 and -32 < sy < h+32:
                im = battle.part_image(actor,index,4)
                age = pygame.time.get_ticks()-born
                if actor in ("beetle","radroach") and index==1 and 0<=age<2000:
                    im = pygame.transform.rotate(im, 12*math.sin(age*.028)*(1-age/2000))
                surf.blit(im, im.get_rect(center=(sx,sy)))

    def draw_air(self, surf, level, cam):
        """Летящие капли и ошмётки — поверх персонажей, с тенью на земле."""
        for p in self.parts:
            if p["delay"] > 0 or p["level"] is not level:
                continue
            sx, sy = cam.p(p["x"], p["y"])
            s = p["size"]
            if s >= 4:  # тень на земле — только у крупных ошмётков
                pygame.draw.ellipse(surf, (40, 30, 26), (sx - s // 2, sy - 1, s, 3))
            if "piece" in p:
                im = battle.part_image(p["actor"],p["piece"],int(p["spin"]//65)%4)
                surf.blit(im, im.get_rect(center=(sx,sy-p["z"])))
                continue
            pygame.draw.rect(surf, p["color"], (sx - s // 2, sy - p["z"] - s // 2, s, s))
