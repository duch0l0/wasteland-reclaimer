"""Портреты из 3D-моделей (assets/portraits/CITY/KEY.png, tools/sprite3d/portraits.py).

get(ent) — портрет собеседника по npc_id (или ключу актёра), None — нет: окно возьмёт кадр спрайта.
hero()   — портрет Рида (assets/portraits/hero/reed.png).
is_full(img) — это готовый портрет (не кадр спрайта): кадрировать его не нужно.
"""
from pathlib import Path

import pygame

ROOT = Path("assets/portraits")
_INDEX, _IMG, _FULL = None, {}, set()


def _index():
    """(город, ключ) → файл."""
    global _INDEX
    if _INDEX is None:
        _INDEX = {(p.parent.name, p.stem): p for p in sorted(ROOT.glob("*/*.png"))} if ROOT.is_dir() else {}
    return _INDEX


def _load(ck):
    if ck not in _IMG:
        p = _index().get(ck)
        img = None
        if p is not None:
            try:
                img = pygame.image.load(str(p)).convert_alpha()
                _FULL.add(id(img))
            except Exception:
                img = None
        _IMG[ck] = img
    return _IMG[ck]


def get(ent, location=None):
    """location — id текущей локации: по нему город (data/city_art), ключ — art_id или npc_id."""
    if ent is None:
        return None
    from ..city_art import _packs
    city = _packs()[0].get(location)
    keys = [k for k in (getattr(ent, "art_id", None), getattr(ent, "npc_id", None), getattr(ent, "actor", None))
            if isinstance(k, str)]
    for k in keys:
        if city and (city, k) in _index():
            return _load((city, k))
    for k in keys:                       # житель не своего города (спутник, гость) — первый найденный
        hit = next((ck for ck in _index() if ck[1] == k), None)
        if hit:
            return _load(hit)
    return None


def hero():
    return _load(("hero", "reed"))


def is_full(img):
    return img is not None and id(img) in _FULL
