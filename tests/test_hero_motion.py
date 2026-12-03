"""Distance-driven playback, stationary gestures, and anchors in both camera modes."""

import os
import sys
import tempfile
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0, str(root))

import pygame

from src.game import Game, saveload
from src import hero_look, reed_motion
from src.entities import sprite_of

saveload.SAVE_DIR = tempfile.mkdtemp()
g = Game(intro=False)
p = g.player
for loc in ("ruins", "barstow"):
    g.enter_location(loc)
    anim = p.anim
    anim.gesture_rng.seed(3)
    for dx, dy in ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)):
        phases = set()
        for _ in range(200):
            p.walk(dx, dy, [])
            phases.add(anim.index)
            frame, rect = sprite_of(p, g.cam)
            assert frame.get_size() == hero_look.CELL
        assert len(phases) == reed_motion.WALK
        phase = anim.stride
        anim.update(660)
        assert anim.stride == phase
        p.walk(0, 0, [])
        direction = anim.direction
        before = p.rect.topleft
        gestures = set()
        for _ in range(380):
            anim.update(80)
            gestures.add(anim.idle_clip)
            assert anim.direction == direction and p.rect.topleft == before
            assert anim.foot == hero_look.FOOT
            assert 0 <= anim.index < len(anim.frames())
        assert gestures == {"breath", "look", "scratch"}
        p.walk(dx, dy, [])
        assert anim.action == "walk" and anim.idle_clip == "breath"
    # Same distance, different frame rates.
    anim.stride = 0
    p.walk(12, 0, [])
    result = anim.stride
    anim.stride = 0
    for _ in range(3):
        p.walk(4, 0, [])
    assert abs(result - anim.stride) < 1e-8
    # A wall absorbs the step; a gesture can be interrupted on its raised-hand frame.
    phase = anim.stride
    wall = pygame.Rect(p.rect.right, p.rect.y, 48, p.rect.h)
    p.walk(4, 0, [wall])
    assert anim.action == "idle" and anim.stride == phase
    for _ in range(500):
        anim.update(80)
        if anim.idle_clip == "scratch" and anim.idle_ms > 600:
            break
    assert anim.idle_clip == "scratch"
    p.walk(-2, 0, [])
    assert anim.action == "walk" and anim.idle_clip == "breath"
    assert p.try_attack()
    p.anim.update(110)
    assert p.anim.action == "attack" and p.anim.current_frame().get_width() > 0
    p.attacking = False
    p.attack_cd = 0
    print(loc, "OK")
