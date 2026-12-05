"""Восемь ракурсов стойки и ходьбы из tools/render_reed.py.
Боевые кадры прямых карт собираются из слоёв tools/make_hero.py, изометрических —
из набора iso/chars/hero. Сочетания экипировки кэшируются.
"""
import math
import os
import random
from functools import lru_cache

import pygame

from . import loader, reed_motion as motion
from .iso import IsoAnimator, load_char, w2i
from .animator import Animator

ROOT = os.path.join("assets", "hero")
DIRS = ("down", "left", "right", "up")
BODY = {"куртка из покрышек": "body_tire", "бронежилет из дорожных знаков": "body_signs",
        "балахон послушника": "body_robe", "армейский бронежилет": "body_tire"}
HEAD = {"каска строителя": "head_hardhat", "мотошлем": "head_moto"}
FRAMES = {"walk": 4, "melee": 3, "shoot": 3}
_LAYERS = {}


def available():
    return os.path.isdir(os.path.join(ROOT, "base"))


def _legacy_skin(img, layer):
    # The older flat combat kit has one small face on the base and a flat
    # hand swatch on the weapon layer. Tint before armour and helmets cover it.
    if layer.startswith("weapon_"):
        with pygame.PixelArray(img) as pixels:
            pixels.replace((236, 190, 150), (225, 175, 151))
    elif layer == "base":
        rect = img.get_bounding_rect()
        for y in range(rect.top, rect.bottom):
            for x in range(rect.left, rect.right):
                r,g,b,a = img.get_at((x,y))
                if a and r > 170 and g > 120 and r > g > b and r-b > 40:
                    light = .299*r + .587*g + .114*b
                    k = min(1.15, light/123)
                    img.set_at((x,y), (*[min(255,round(light+6+(v-138.3)*k))
                                         for v in (179,125,100)],a))


def _layer(name, action, d, i):
    key = (name, action, d, i)
    if key not in _LAYERS:
        path = os.path.join(ROOT, name, action, d, f"{i}.png")
        img = None
        if os.path.isfile(path):
            img = pygame.image.load(path)
            if pygame.display.get_surface() is not None:
                img = img.convert_alpha()
            _legacy_skin(img, name)
        _LAYERS[key] = img
    return _LAYERS[key]


def look_key(player):
    body = BODY.get(player.equipped("body"))
    head = HEAD.get(player.equipped("head"))
    return body, head, player.weapon


# Columns contain walk, breathing, looking around and scratching, in order.
ROWS = ("s", "se", "e", "ne", "n", "nw", "w", "sw")
FLAT = {"s": "down", "w": "left", "e": "right", "n": "up"}
LOOK_SCALE = 1.06
SPRITE_SCALE = motion.SPRITE_SCALE * LOOK_SCALE
CELL = tuple(round(n * LOOK_SCALE) for n in motion.FRAME_SIZE)
FOOT = tuple(round(n * SPRITE_SCALE) for n in motion.ANCHOR)


class CourierPlayback:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.stride = 0.22
        self.footfall = False
        self.idle_ms = 0
        self.idle_clip = "breath"
        self.next_gesture = "look"
        self.gesture_delay = 5200
        self.gesture_rng = random.Random()
        self.calm = True

    def advance_walk(self, dx, dy):
        """Advance by actual travel in the same ground plane as the drawn feet."""
        if isinstance(self, IsoAnimator):
            dx, dy = w2i(dx, dy)
        distance = math.hypot(dx, dy / motion.DEPTH)
        stride_length = SPRITE_SCALE * 2 * motion.HALF_STEP / motion.STANCE
        travelled = self.stride + distance / stride_length
        if int(2 * travelled) != int(2 * self.stride):
            self.footfall = True
        self.stride = travelled % 1
        self.index = int(self.stride * motion.WALK)

    def set_action(self, action):
        if action != self.action:
            self.idle_ms = 0
            self.idle_clip = "breath"
            self.gesture_delay = self.gesture_rng.uniform(5000, 8500)
        super().set_action(action)

    def update(self, dt_ms):
        if self.busy or self.action not in ("idle", "walk"):
            return super().update(dt_ms)
        if self.action == "walk":
            return
        self.idle_ms += dt_ms
        if not self.calm and self.idle_clip != "breath":
            self.idle_clip, self.idle_ms = "breath", 0
        if self.idle_clip == "breath":
            if self.calm:
                self.gesture_delay -= dt_ms
            if self.calm and self.gesture_delay <= 0:
                self.idle_clip, self.idle_ms = self.next_gesture, 0
                self.next_gesture = "scratch" if self.next_gesture == "look" else "look"
        if self.idle_clip == "breath":
            self.index = int(self.idle_ms / 140) % motion.BREATH
        else:
            offset, count = (
                (motion.BREATH, motion.LOOK)
                if self.idle_clip == "look"
                else (motion.BREATH + motion.LOOK, motion.SCRATCH)
            )
            self.index = offset + min(count - 1, int(self.idle_ms / 80))
            if self.idle_ms >= count * 80:
                self.idle_clip, self.idle_ms, self.index = "breath", 0, 0
                self.gesture_delay = self.gesture_rng.uniform(4800, 9000)


class IsoHeroAnimator(CourierPlayback, IsoAnimator):
    def __init__(self):
        frames, anchor = load_char("hero")
        scaled_anchor = tuple(round(n * SPRITE_SCALE) for n in anchor)
        super().__init__(frames, scaled_anchor)

    @property
    def foot(self):
        key = f"{self.action}_{self.direction}"
        if self.action in ("walk", "idle") or not (
            key in self.frames_by_action or self.action in self.frames_by_action
        ):
            return FOOT
        return self.combat_anchor

    @foot.setter
    def foot(self, value):
        self.combat_anchor = value


class FlatHeroAnimator(CourierPlayback, Animator):
    @property
    def foot(self):
        return FOOT if self.action in ("walk", "idle") else None

    def face(self, dx, dy):
        if dx or dy:
            sector = round(math.atan2(dx, dy) * 4 / math.pi) % 8
            direction = ROWS[sector]
            self.direction = FLAT.get(direction, direction)


@lru_cache(maxsize=16)
def _tiles(layer):
    path = os.path.join(ROOT, "reed", layer + ".png")
    if not os.path.isfile(path):
        return None
    sheet = pygame.image.load(path)
    w, h = motion.FRAME_SIZE
    tiles = []
    for row in range(len(ROWS)):
        for col in range(motion.COLUMNS):
            cell = sheet.subsurface((col * w, row * h, w, h))
            box = cell.get_bounding_rect()
            tiles.append((cell.subsurface(box).copy(), box.topleft) if box else None)
    return tiles


@lru_cache(maxsize=256)
def _composite(layers, cell_index):
    frame = pygame.Surface(motion.FRAME_SIZE, pygame.SRCALPHA)
    for layer in layers:
        tiles = _tiles(layer)
        if tiles and tiles[cell_index]:
            frame.blit(*tiles[cell_index])
    return pygame.transform.smoothscale(frame, CELL)


class FrameStrip:
    """Compose only frames actually displayed for this outfit."""

    def __init__(self, layers, start, count):
        self.layers, self.start, self.count = layers, start, count

    def __len__(self):
        return self.count

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(self.count))]
        if index < 0:
            index += self.count
        if not 0 <= index < self.count:
            raise IndexError(index)
        return _composite(self.layers, self.start + index)


@lru_cache(maxsize=12)
def locomotion(body, head, weapon):
    layers = tuple(x for x in ("base", body, head, "weapon_" + weapon) if x)
    result = {}
    for row, direction in enumerate(ROWS):
        start = row * motion.COLUMNS
        result["walk_" + direction] = FrameStrip(layers, start, motion.WALK)
        result["idle_" + direction] = FrameStrip(layers, start + motion.WALK, motion.COLUMNS - motion.WALK)
    return result


@lru_cache(maxsize=1)
def _iso_combat():
    original, _ = load_char("hero")
    return {
        key: [pygame.transform.smoothscale_by(img, SPRITE_SCALE) for img in seq]
        for key, seq in original.items()
        if not key.startswith(("walk", "idle"))
    }


@lru_cache(maxsize=8)
def iso_animations(body, head, weapon):
    frames = dict(_iso_combat(), **locomotion(body, head, weapon))
    frames["idle"] = frames["idle_s"]
    return frames


@lru_cache(maxsize=12)
def animations(body=None, head=None, weapon="melee"):
    """Кадры героя для сочетания слоёв — в формате load_directional_animations."""
    wlayer = f"weapon_{weapon}"
    out = {}
    for d in DIRS:
        for action, n in FRAMES.items():
            frames = []
            for i in range(n):
                base = _layer("base", action, d, i)
                if base is None:
                    continue
                img = pygame.Surface(base.get_size(), pygame.SRCALPHA)
                order = [wlayer, "base", body, head] if d == "up" else ["base", body, head, wlayer]
                for name in order:
                    lay = _layer(name, action, d, i) if name else None
                    if lay is not None:
                        img.blit(lay, (0, 0))
                frames.append(pygame.transform.smoothscale(img, tuple(round(n*LOOK_SCALE) for n in img.get_size())))
            if frames:
                out[f"{action}_{d}"] = frames
        walk = out[f"walk_{d}"]
        out[f"idle_{d}"] = [walk[1]]
        hit_src = walk[1]
        out[f"attack_{d}"] = out.get(f"melee_{d}" if weapon == "melee" else f"shoot_{d}", walk)
        if weapon == "melee":
            out.pop(f"shoot_{d}", None)
        else:
            out.pop(f"melee_{d}", None)
        out[f"hit_{d}"], out[f"dodge_{d}"] = loader.make_reactions(hit_src, d)
        out[f"attack_melee_{d}"], out[f"attack_ranged_{d}"] = loader.make_attacks(hit_src, d)
    # Keep the existing four combat poses available when walking diagonally.
    for diagonal, side in (("ne", "right"), ("se", "right"), ("nw", "left"), ("sw", "left")):
        for action_key, sequence in list(out.items()):
            if action_key.endswith("_" + side):
                out[action_key[:-len(side)] + diagonal] = sequence
    for action_key, sequence in locomotion(body, head, weapon).items():
        action, direction = action_key.split("_")
        out[action + "_" + FLAT.get(direction, direction)] = sequence
    out["idle"], out["walk"], out["attack"] = out["idle_down"], out["walk_down"], out["attack_down"]
    return out
