"""Карта игры → JSON для Godot (godot/data/maps/<id>.json): клетки, проходимость, дома, вещи, жители.

  python3 tools/godot/export_map.py town            # data/maps/town.json

Клетка = 1 м. Вещь: имя, клетка, пятно (foot), высота по картинке (м), блокирует ли, слой.
"""
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import pygame  # noqa: E402

pygame.display.init()
pygame.display.set_mode((1, 1))
from src import props as P  # noqa: E402
from src import settings as S  # noqa: E402


def natural_roads(ground, seed):
    """Асфальт без «копипасты»: пунктир разметки из грунта (aahh… — в 2D это была разметка) убираем,
    и НИКАКИХ пятен песка на асфальте: клетка 1 м даёт угловатые заплатки, нейросеть рисует их одинаковыми
    квадратами (брак, автор запретил дважды). Дорога — сплошной битый асфальт; трещины и выбоины рисует картина."""
    import math
    import random
    import re
    g = [list(r) for r in ground]
    h, w = len(g), len(g[0])
    for y, row in enumerate(ground):
        for m in re.finditer(r"(?:aahh|hhaa){3,}", row):
            for x in range(m.start(), m.end()):
                if g[y][x] == "h":
                    g[y][x] = "a"
        # улица с севера на юг: та же разметка кодом «v» — без неё тоже ряд одинаковых пятен
        for x, c in enumerate(row):
            if c == "v" and "a" in (row[x - 1:x] + row[x + 1:x + 2]):
                g[y][x] = "a"
    # обочина главной не перегораживает боковую дорогу: щебень между асфальтом с двух сторон — тоже асфальт
    s = [list(r) for r in g]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if s[y][x] == "g" and (s[y - 1][x] == s[y + 1][x] == "a" or s[y][x - 1] == s[y][x + 1] == "a"):
                g[y][x] = "a"
    return ["".join(r) for r in g]


# только для Godot: карта → [(x0, y0, x1, y1 — где вещь стояла, dx, dy)]
# Пятнадцатая: меса с воротами в настоящий размер закрыла бы сквер от камеры — сквер теперь перед воротами.
MOVE = {"town": [(104, 61, 104, 61, 1, 26), (97, 60, 109, 66, 0, 24), (96, 66, 96, 66, -4, -5),
                 (62, 46, 62, 46, 1, -4),      # фонарь у салуна — где нарисован
                 (102, 76, 102, 76, -1, 3), (107, 76, 107, 76, 2, 3)]}


# вещи площади перед воротами нарисованы иначе — их места в prop_models.json, «ВОРОТА 57»
DROP = {"town": [(97, 76, 112, 91), (109, 21, 109, 21), (122, 32, 122, 32), (133, 46, 133, 46), (62, 20, 62, 20), (77, 78, 77, 78), (73, 14, 73, 14), (40, 6, 40, 6), (87, 5, 87, 5), (106, 5, 106, 5), (120, 1, 120, 1), (122, 84, 122, 84), (141, 82, 141, 82), (127, 93, 127, 93),
                 (147, 64, 147, 64), (137, 65, 137, 65), (132, 75, 132, 75), (3, 45, 3, 45), (23, 25, 23, 25),
                 (68, 77, 68, 77)]}     # кости, сундук на стене, хворост, кирпич: нет на картине или нарисованы плоско


# чего нет в карте 2D, а на картине должно быть: [имя, x, y, ш, г, высота]
EXTRA = {"town": [["chain_a", x, 14, 2, 1, 1.9] for x in range(114, 148, 2)] +       # задняя и дальняя сетка свалки
                 [["chain_v", 147, y, 2, 1, 1.9] for y in range(15, 36, 2)] +
                 [["chain_a", x, 36, 2, 1, 1.9] for x in range(137, 147, 2)] +
                 # свалка машин за мастерской: забор, как на генплане, и разные остовы вместо одинаковых машин под чехлом
                 [["wall_metal", 145, 54, 3, 1, 2.0]] + [["vwall_metal_e", 148, y, 1, 4, 2.0] for y in range(54, 98, 4)] +
                 [["wall_metal", x, 98, 4, 1, 2.0] for x in range(113, 148, 4)] +
                 [["wreck_brick", 121, 83, 4, 2, 1.5], ["wreck_hood", 140, 81, 4, 2, 1.5], ["wreck_flat", 126, 92, 4, 2, 1.3],
                  ["crate", 133, 77, 1, 1, 0.8],
                  ["campfire", 16, 79, 1, 1, 0.6],
                  # двор Рида: ящики вместо грядок, задний заборчик огорода, канистра, дышло трейлера
                  ["crate", 4, 45, 1, 1, 0.8], ["crate", 24, 25, 1, 1, 0.8], ["fence_picket", 2, 10, 1, 3, 1.0],
                  ["bucket", 4, 14, 1, 1, 0.6], ["crate", 8, 21, 1, 1, 0.7],
                  # хутор: пень с топором, мешок, ведро у знака, патронные ящики, ящик за домом
                  ["crate", 18, 9, 1, 1, 0.6], ["sack", 25, 10, 1, 1, 0.5], ["bucket", 24.3, 4.6, 1, 1, 0.6], ["crate", 32, 5, 1, 1, 0.6],
                  ["ammo_box", 32, 10, 1, 1, 0.5], ["ammo_box", 32, 6, 1, 1, 0.5], ["crate", 17, 4, 1, 1, 0.7]] +
                 # рынок: лавки, которых в 2D-карте нет
                 [["shelter_b", 80, 28, 3, 1, 2.9], ["counter", 80, 29, 2, 1, 1.3], ["shelter_a", 102, 24, 3, 1, 2.9], ["counter", 102, 25, 2, 1, 1.3],
                  ["shelter_b", 102, 32, 3, 1, 2.9], ["counter", 102, 33, 2, 1, 1.3], ["shelter_a", 102, 38, 3, 1, 2.9], ["counter", 102, 39, 2, 1, 1.3]]}

# вход — только в видимой стене, южной или восточной (решение автора 14.12): в северной и западной дверь закрыта крышей.
# SEAL — проём карты 2D заделан: [стена, x, y, ш, г]; OPEN — новый проём в южной стене: (x0, x1, y)
DOORS_SOUTH = False      # включить вместе с новыми картинами дверей (тут и в rooms_fifteen.py)
SEAL = {"town": [["wall_planks", 24, 55, 2, 1], ["wall_grey_broken", 43, 55, 2, 1], ["wall_brick_long", 62, 54, 2, 1],
                 ["vwall_metal_w", 135, 29, 1, 1], ["vwall_metal_w", 122, 60, 1, 1]]}
OPEN = {"town": [(24, 25, 67), (49, 50, 66), (68, 69, 66)]}


def redoor(props, mid):
    out = []
    for q in props:
        cells = list(range(int(q["x"]), int(q["x"]) + q["fw"]))
        hole = {x for x0, x1, y in OPEN.get(mid, []) if y == q["y"] for x in range(x0, x1 + 1)}
        if not q["n"].startswith("wall_") or not hole & set(cells):
            out.append(q)
            continue
        for x in cells:                                  # кусок стены шире проёма — остаются его края
            if x not in hole:
                out.append({**q, "x": x, "fw": 1, "w": 1.0, "i": q["i"] if x == cells[0] else 91000 + len(out)})
    for k, (n, x, y, fw, fh) in enumerate(SEAL.get(mid, [])):
        out.append({"i": 92000 + k, "n": n, "x": x, "y": y, "fw": fw, "fh": fh, "h": 2.0, "w": float(fw), "b": True, "s": True,
                    "l": "obj", "lift": 0, "tag": ""})
    return out


def main(mid):
    d = json.load(open(f"data/maps/{mid}.json", encoding="utf-8"))
    props = []
    for i, e in enumerate(d["props"]):
        name, x, y = e[:3]
        for x0, y0, x1, y1, dx, dy in MOVE.get(mid, []):
            if x0 <= x <= x1 and y0 <= y <= y1 and not name.startswith(("brick", "clods", "grass")):
                x, y = x + dx, y + dy
                break
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in DROP.get(mid, [])) and \
                not name.startswith(("lamp_post", "x_vault_sign", "grass", "clods")):
            continue
        try:
            inf = P.info(name)
        except KeyError:
            print("нет в каталоге:", name)
            continue
        ox, oy = e[3:5] if len(e) >= 5 else (0, 0)
        props.append({"i": i, "n": name, "x": x, "y": y, "fw": inf["foot"][0], "fh": inf["foot"][1],
                      "h": round(inf["size"][1] / S.TILE, 2), "w": round(inf["size"][0] / S.TILE, 2),
                      "b": bool(inf["block"]), "s": bool(inf["sight"]), "l": inf["layer"],
                      "lift": round(-oy / S.TILE, 2) if oy else 0,
                      "tag": e[6] if len(e) >= 7 else ""})
    for k, (n, x, y, fw, fh, h) in enumerate(EXTRA.get(mid, [])):
        if any(q["n"].startswith("chain") and q["y"] == y == 36 and q["x"] == x for q in props):
            continue
        props.append({"i": 90000 + k, "n": n, "x": x, "y": y, "fw": fw, "fh": fh, "h": h, "w": fw, "b": True, "s": False,
                      "l": "obj", "lift": 0, "tag": ""})
    if DOORS_SOUTH:
        props = redoor(props, mid)
    cast = {}
    for city in ("fifteen",):
        cast.update(json.load(open(f"data/city_art/{city}.json"))["cast"])
    out = {"id": mid, "w": d["w"], "h": d["h"], "ground": natural_roads(d["ground"], mid), "player": d["player"],
           "roofs": d.get("roofs", []), "props": props, "npcs": d.get("npcs", []),
           "folk_spots": d.get("folk_spots", {}), "walk_zones": d.get("walk_zones", {}),
           "portals": d.get("portals", []), "exits": d.get("exits", []), "night": d.get("night"),
           "lights": d.get("lights", []),
           "cast": {k: {"height": v.get("height", 130), "name": v.get("name", k), "body": v.get("body"),
                        "rig": v.get("rig")} for k, v in cast.items()}}
    os.makedirs("godot/data/maps", exist_ok=True)
    path = f"godot/data/maps/{mid}.json"
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    print(path, len(props), "вещей,", len(out["roofs"]), "домов")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "town")
