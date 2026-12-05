"""First-pass movement for eight separately painted creature views, sampled on demand."""
import math
from functools import lru_cache

import pygame

from .animator import Animator
from .iso import w2i

DIRECTIONS = ("down", "se", "right", "ne", "up", "nw", "left", "sw")
# вид текущей карты (Game.apply_view): аниматор жителя с iso=None поворачивается по нему —
# житель создаётся до того, как известно, на какой карте он стоит
VIEW = {"iso": False}


def iso_of(anim):
    """Поворачивается ли аниматор по изометрии (свой флаг или, если None, вид текущей карты)."""
    iso = getattr(anim, "iso", False)
    return VIEW["iso"] if iso is None else iso


FLAT_K = 48 / (128 / math.sqrt(2))     # px мира изокарты на px экрана (как WORLD_PX_PER_SCREEN в render.py)
COUNTS = dict(idle=20, walk=32, attack_melee=16, hit=8, dodge=10, die=20)


class CreatureAnimator(Animator):
    def __init__(self, frames, iso):
        super().__init__(frames, frame_ms=55)
        self.iso = iso
        self.foot = (89,141)
        self.armed = False   # в бою: idle_armed/walk_armed (оружие в руке, tools/sprite3d), если есть

    def frames(self):
        if self.armed:
            armed = self.frames_by_action.get(f"{self.action}_armed_{self.direction}")
            if armed:
                return armed
        return super().frames()

    def update(self, dt_ms):
        if self.once and self.once["delay"] > 0:
            wait = min(dt_ms,self.once["delay"])
            self.once["delay"] -= wait
            dt_ms -= wait
            if self.once["delay"] > 0:
                return
            self.action, self.index, self.timer = self.once["action"], 0, 0
        self.timer += dt_ms
        # 3D-набор (tools/sprite3d) несёт частоту кадров клипа в strip.frame_ms, рисованные звери — 55 мс
        while self.timer >= (ms := getattr(self.frames(), "frame_ms", self.frame_ms)):
            self.timer -= ms
            self.index += 1
            if self.index >= len(self.frames()):
                self.index = 0
                if self.once:
                    self.action, self.once = self.once["then"], None

    def face(self, dx, dy):
        if iso_of(self):
            dx,dy = w2i(dx,dy)
        if dx or dy:
            self.direction = DIRECTIONS[round(math.atan2(dx,dy)*4/math.pi) % 8]


class PaintedStrideAnimator(CreatureAnimator):
    def __init__(self, frames, iso):
        super().__init__(frames, iso)
        self.stride = 0
        self.moved = False

    def advance_walk(self, dx, dy):
        # своя длина шага у героя из 3D-конвейера (Strip.stride), иначе прежняя для рисованных зверей
        stride = getattr(self.frames(), "stride", None)
        stride_length = stride or (36 if self.action == "run" else 24)
        dist = math.hypot(dx, dy)
        if stride and not iso_of(self):
            # шаг 3D-набора посчитан в пикселях изокарты (1 px мира = 1/FLAT_K px экрана). На прямой карте
            # мир = экран, а глубина в кадре сжата камерой вдвое: вбок ступни проходят полный шаг, вверх-вниз — пол-шага
            # (06.12, автор: «вверх-вниз и по диагонали быстро») — темп шага во все стороны одинаковый: вдвое
            # чаще вверх-вниз ноги мелькали; ступни чуть скользят по глубине, это незаметнее
            dist = math.hypot(dx, dy) * FLAT_K
        self.stride = (self.stride + dist / stride_length) % 1
        self.index = int(self.stride * len(self.frames()))
        self.moved = True

    def update(self, dt_ms):
        if self.moved:
            self.moved = False
            if self.action in ("walk", "run") and not self.busy:
                return
        super().update(dt_ms)


class Breathing:
    def __init__(self, pose, box):
        self.pose, self.box = pose, box

    def __len__(self):
        return 20

    @lru_cache(maxsize=160)
    def __getitem__(self, i):
        if not -len(self) <= i < len(self):
            raise IndexError(i)
        phase = (1-math.cos(math.tau*i/len(self)))/2
        w,h = self.pose.get_size()
        # Even the ankle-high rat needs at least one pixel of visible breathing.
        pose = pygame.transform.smoothscale(self.pose,(w,h+round(max(1,h*.025)*phase)))
        out = pygame.Surface(self.box,pygame.SRCALPHA)
        out.blit(pose,pose.get_rect(midbottom=(89,141)))
        return out


def clips(sheet, gait, actor):
    w,h=sheet.get_width()//4,sheet.get_height()//2
    frames={}
    for i,direction in enumerate(DIRECTIONS):
        # The source contains the same foot registration in each cell.
        cell=sheet.subsurface((i%4*w,i//4*h,w,h))
        box=cell.get_bounding_rect()
        pose=cell.subsurface(box)
        frames["idle_"+direction]=Breathing(pose,(w,h))
        frames["walk_"+direction] = [gait.subsurface((j*w,i*h,w,h)) for j in range(32)]
    from .creature_battle import load
    load(frames, actor, DIRECTIONS)
    frames["idle"]=frames["idle_down"]
    return frames
