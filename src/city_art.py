"""Painted city actors. Location IDs select an art pack; gameplay IDs remain authoritative."""
import json
from functools import lru_cache
from pathlib import Path

import pygame

from . import loader


@lru_cache(maxsize=1)
def _packs():
    packs = {}
    locations = {}
    for path in sorted(Path("data/city_art").glob("*.json")):
        pack = json.loads(path.read_text(encoding="utf-8"))
        packs[path.stem] = pack["cast"]
        for loc in pack["locations"]:
            if loc in locations:
                raise ValueError(f"{loc}: two city art packs")
            locations[loc] = path.stem
    return locations, packs


def weapon_of(location, actor):
    """Модель оружия в руке актёра ("icon" предмета) из data/city_art или None."""
    locations, packs = _packs()
    city = locations.get(location)
    spec = packs.get(city, {}).get(actor) if city else None
    return spec.get("weapon") if spec else None


def animations(location, actor):
    locations, packs = _packs()
    city = locations.get(location)
    if city is None or actor not in packs[city]:
        from .creature_battle import BLOOD
        if actor in BLOOD and actor in packs.get("fifteen", {}):
            city = "fifteen"
    if city and actor in packs[city] and packs[city][actor]["kind"] != "archive":
        # актёр заявлен, но лист ещё не нарисован — берём старые спрайты
        actors = Path("assets/cities") / city / "actors"
        if packs[city][actor].get("format") == "painted_clips":
            ready = (actors / "combat" / (actor + ".json")).exists()   # 3D-конвейер: только боевой набор
        else:
            ready = (actors / (actor + ".png")).exists()
        if ready:
            return _load(city, actor)
    return None


@lru_cache(maxsize=64)
def enemy3d(actor):
    """3D-набор врага акта I (tools/sprite3d build_city enemies) — в любой локации; нет набора — None."""
    from .creature_battle import ENEMIES, load
    if not (ENEMIES / f"{actor}.json").exists():
        return None
    from .creature_motion import DIRECTIONS
    frames = {}
    load(frames, actor, DIRECTIONS)
    if "idle_down" not in frames:
        return None
    frames["idle"] = frames["idle_down"]
    return frames


@lru_cache(maxsize=96)
def _load(city, actor):
    # Three authored views. The builder mirrors the profile and uses a shared gait.
    path = Path("assets/cities") / city / "actors" / (actor + ".png")
    if _packs()[1][city][actor].get("format") == "painted_clips":
        from .creature_battle import load
        from .creature_motion import DIRECTIONS
        frames = {}
        load(frames, actor, DIRECTIONS)
        frames["idle"] = frames["idle_down"]
        return frames
    sheet = pygame.image.load(str(path)).convert_alpha()
    if _packs()[1][city][actor].get("format") == "turnaround8":
        from .creature_motion import clips
        gait = pygame.image.load(str(path.with_name(actor + "_walk.png"))).convert_alpha()
        return clips(sheet, gait, actor)
    w, h = sheet.get_width() // 10, sheet.get_height() // 4
    frames = {}
    for row, direction in enumerate(("down", "right", "up", "left")):
        strip = [sheet.subsurface((col*w, row*h, w, h)) for col in range(10)]
        idle = strip[0]
        frames["idle_" + direction] = [idle, strip[1]]
        frames["walk_" + direction] = strip[2:]
        frames["hit_" + direction], frames["dodge_" + direction] = loader.make_reactions(idle, direction)
        melee, ranged = loader.make_attacks(idle, direction)
        frames["attack_melee_" + direction] = melee
        frames["attack_ranged_" + direction] = ranged
        frames["attack_" + direction] = melee
    frames["idle"] = frames["idle_down"]
    return frames
