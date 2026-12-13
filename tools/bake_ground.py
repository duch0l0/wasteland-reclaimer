"""Запечь землю всех карт-городов в .cache/ground (townmap.TownMap.ground_chunk) — без рывков при прокрутке.

  .venv/bin/python tools/bake_ground.py [loc_id ...]

Первая сборка плитки земли дорогая (~3,5 мс: плавные переходы покрытий), кусок 16×16 клеток — около секунды;
в игре это рывок, когда карта едет (автор 08.12). Запечённый кусок грузится картинкой за миллисекунды.
Ключ — отпечаток файла карты: пересобрал карту — запечётся заново. Поменял рисунок плиток — удали .cache/ground.
"""
import json
import os
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
from src.townmap import TownMap  # noqa: E402

locs = json.load(open("data/locations.json", encoding="utf-8"))
locs = locs.get("locations", locs) if isinstance(locs, dict) else locs
only = set(sys.argv[1:])
items = locs.items() if isinstance(locs, dict) else ((d.get("id"), d) for d in locs)
for loc, d in items:
    m = d.get("map") if isinstance(d, dict) else None
    if (only and loc not in only) or not isinstance(m, str) or not m.endswith(".json") or not os.path.exists(m):
        continue
    with open(m, encoding="utf-8") as f:
        if '"iso":true' in f.read(200).replace(" ", ""):
            continue
    t = time.time()
    tm = TownMap(m)
    C = tm.GROUND_CHUNK
    n = 0
    for cy in range((tm.height + C - 1) // C):
        for cx in range((tm.width + C - 1) // C):
            tm.ground_chunk(cx, cy)
            n += 1
    print(f"{loc}: {n} кусков, {time.time() - t:.0f} с", flush=True)
