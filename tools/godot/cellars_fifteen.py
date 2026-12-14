"""Подвалы Пятнадцатой для Godot: карта (godot/data/maps/<id>.json) и обстановка (houses[ВЫВЕСКА] в prop_models.json).

  python3 tools/godot/cellars_fifteen.py
  tools/godot/shot.sh out.png 7,5 10 --map=fifteen_cellar --noactors --shotsize=2720x1530 --novsync     # каркас
Подвал — отдельная карта с "indoor": одна комната без крыши, вокруг чернота, свет — от своих ламп.
Зоны и истории — docs/furnish/fifteen.md §3.5 и §10; размер здесь в метрах по-настоящему, поэтому комнаты меньше, чем в 2D.
Внутри x 1.72..13.28, z 1.72..9.28. Задние стены — северная и западная: к ним высокое, у передних — до метра.
"""
import json
import os

from rooms_fifteen import DARK, F, OLIVE, P, RUST, STEEL, WHITE, WOOD, Room

MAPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "godot/data/maps")
COPPER = "#9a5f38"


def ladder(r, x, z):
    """лестница к люку у западной стены: наклон не нужен — вертикальная, 2,4 м, и коврик под ней"""
    for k in (-.24, .24):
        r.box(x, z + k, .07, 2.4, .07, WOOD)
    for i in range(7):
        r.box(x, z, .05, .05, .5, WOOD, .25 + i * .33)


def grandpa():
    """Погреб для страха Эймоса Рида: 44 года никто не спускался. Армейский порядок, всё на двоих — две кружки,
    два табурета, два противогаза. Акцент — стол с радио под лампой посередине, сундук в дальнем углу."""
    r = Room()
    ladder(r, 1.95, 3.0)
    r.box(2.75, 3.0, .9, .02, .7, "#5a4a38", .04)                           # коврик
    r.put("metal_tool_chest", 4.0, 2.15, 0, 0, .8)                     # ящик с инструментами
    r.table(5.5, 2.15, 1.7, .7, .88)                                   # верстак
    r.box(5.0, 2.15, .22, .2, .22, STEEL, .88)                         # тиски
    r.box(5.9, 2.1, .5, .12, .24, RUST, .88)
    r.box(5.5, 1.78, 1.6, .75, .05, DARK, 1.15)                        # щит с инструментом
    for i in range(6):
        r.box(4.9 + i * .24, 1.83, .05, .3 + (i % 3) * .1, .04, STEEL, 1.35)
    r.box(7.6, 1.77, 1.1, .8, .03, "#c8b98e", 1.05)                    # карта округи
    r.put("metal_office_desk", 7.6, 2.2, 0, 0, 1.5)                    # терминал
    r.box(7.5, 2.1, .46, .4, .42, "#4c5048", .72)
    r.box(7.5, 2.45, .46, .05, .18, "#3a3d38", .72)
    r.put("metal_stool_01", 7.5, 3.15, .3, 0, .42)
    r.shelf(9.75, 2.05, 1.9, .5, 1.75, "x", 2)                         # консервы по годам
    r.put("painted_wooden_cabinet", 11.6, 2.1, 0, 0, 1.1)              # шкаф деда
    r.put("painted_wooden_nightstand", 12.9, 2.1, 0, 0, .5)
    r.put("Lantern_01", 12.9, 2.1, 0, .64, .22)
    r.bed(12.75, 3.55, 0, OLIVE)                                       # две койки, застелены с 2077-го: он ждал, что она согласится
    r.bed(12.75, 6.2, 0, "#7d5a5a")
    r.box(11.75, 5.0, .8, .02, 2.6, "#7a4a3c", .04)                    # лоскутный коврик — один на двоих
    for i, z in enumerate((4.55, 5.1)):                                # два армейских шкафчика
        r.box(2.0, z, .5, 1.75, .5, "#55604f")
        r.box(2.26, z, .02, 1.6, .42, "#616c5a" if i else "#5c6755", .08)
    for z in (6.1, 6.65):
        r.put("lib:sack_a", 2.15, z, .3, 0, .6)                        # крупа
    r.put("lib:sack_b", 2.2, 6.4, .2, .42, .55)
    r.put("wooden_crate_01", 2.2, 7.6, .05, 0, .8)
    r.put("cardboard_box_01", 2.2, 8.55, .2, 0, .6)
    r.box(4.6, 8.65, 1.35, .62, .75, "#59604a", .12)                   # генератор на раме, так и не запущен
    r.box(4.6, 8.65, 1.5, .12, .85, DARK)
    r.cyl(4.25, 8.65, .22, .16, STEEL, .74)
    r.box(5.0, 8.65, .4, .12, .5, RUST, .74)
    r.put("metal_jerrycan", 5.75, 8.8, .2, 0, .4)
    r.put("metal_jerrycan", 6.15, 8.75, -.1, 0, .4)
    for i, x in enumerate((7.2, 7.95, 8.7)):                           # вода на чёрный день
        r.cyl(x, 8.75, .31, .88, "#4c6068" if i != 1 else "#566a6c")
    r.put("wooden_military_crate", 9.45, 8.1, 1.571, 0, 1.0)
    r.box(12.2, 7.65, 1.15, .5, .62, OLIVE)                            # армейский сундук деда
    r.box(12.2, 7.65, 1.19, .12, .66, "#3e4838", .5)
    r.box(6.9, 5.7, 2.8, .02, 2.4, "#4f5744", .04)                          # половик
    r.put("WoodenTable_01", 6.9, 5.7, 0, 0, 1.5)
    r.box(6.5, 5.6, .42, .28, .24, "#6a4a30", .78)                     # радио
    r.cyl(7.05, 5.85, .05, .1, WHITE, .78)                             # две кружки
    r.cyl(7.3, 5.6, .05, .1, WHITE, .78)
    r.put("wooden_stool_01", 6.6, 6.75, .3, 0, .42)
    r.put("wooden_stool_01", 7.9, 5.6, .6, 0, .42)
    r.put("lib:hang_lamp", 6.9, 5.7, 0, 1.75, .5)
    r.box(3.15, 8.75, .6, 1.15, .5, "#6b6f62")                         # воздушный фильтр с ручкой и трубой к стене
    r.cyl(3.15, 8.75, .17, .12, STEEL, 1.15)
    r.box(3.15, 8.42, .3, .05, .14, RUST, .75)
    return r


def mo():
    """Подвал Мо: самогонный аппарат — медный котёл на кирпичном очаге, труба в бочку-холодильник; за занавеской — угол Тесс."""
    r = Room()
    ladder(r, 1.95, 3.0)
    r.put("lib:keg_rack", 4.7, 2.2, 0, 0, 1.7)
    r.table(7.1, 2.15, 1.5, .7)                                        # стол Мо: счёт и пробки
    r.put("vintage_oil_lamp", 6.7, 2.1, 0, .76, .25)
    r.box(7.4, 2.15, .35, .03, .28, WHITE, .76)
    r.put("wooden_stool_01", 7.1, 3.0, .3, 0, .42)
    r.put("lib:back_bar_b", 9.6, 2.1, 0, 0, 1.7)                       # полки с бутылками
    r.put("painted_wooden_cabinet", 11.6, 2.1, 0, 0, 1.1)              # шкаф с бутылками
    r.put("wooden_crate_02", 12.75, 2.2, .1, 0, .75)
    r.put("vintage_cabinet_01", 2.1, 4.9, P / 2, 0, 1.1)                   # тайник Мо
    for z in (5.95, 6.5):
        r.put("lib:sack_a", 2.15, z, .3, 0, .6)                        # зерно
    r.put("lib:sack_b", 2.2, 6.2, .2, .42, .55)
    r.put("wooden_crate_01", 2.2, 7.55, .05, 0, .75)                   # ящик с бутылками
    r.put("wooden_bucket_01", 2.1, 8.5, 0, 0, .4)
    r.box(2.0, 8.95, .05, 1.2, .05, WOOD)                              # швабра
    # аппарат
    r.box(5.2, 6.0, 1.25, .5, 1.1, "#7c4a36")                          # очаг
    r.box(5.2, 6.5, .45, .3, .12, "#1c1512", .08)                      # топка
    r.cyl(5.2, 6.0, .46, .75, COPPER, .5)
    r.cyl(5.2, 6.0, .3, .22, COPPER, 1.25)
    r.cyl(5.2, 6.0, .12, .3, COPPER, 1.47)
    r.box(6.0, 6.0, 1.6, .09, .09, COPPER, 1.68)
    r.box(6.8, 6.0, .09, .9, .09, COPPER, .86)
    r.put("wine_barrel_01", 6.8, 6.0, 0, 0, .85)                       # холодильник
    r.put("wooden_bucket_01", 7.5, 6.3, 0, 0, .35)
    for i in range(4):                                                 # дрова
        r.box(4.15, 5.7 + i * .16, .5, .13, .13, WOOD, 0, .1 * (i % 2))
    r.put("wine_barrel_01", 4.0, 8.65, 0, 0, .85)                      # брага
    r.put("wine_barrel_01", 4.95, 8.7, 0, 0, .85)
    r.put("wooden_crate_02", 6.3, 8.7, -.05, 0, .8)                    # готовый товар
    for i in range(5):
        r.cyl(7.1 + i * .2, 8.85, .07, .3, "#5a6e58" if i % 2 else "#7a6a3e")
    r.put("lib:hang_lamp", 7.6, 4.6, 0, 1.75, .5)
    r.put("wooden_crate_01", 12.7, 4.1, .05, 0, .8)                    # пустая тара
    r.put("wooden_crate_02", 12.7, 4.9, -.05, 0, .75)
    for i in range(6):
        r.cyl(11.75 + (i % 3) * .17, 4.1 + (i // 3) * .17, .07, .3, "#5a6e58" if i % 2 else "#7a6a3e")
    # угол Тесс: занавеска на верёвке, за ней койка, стол с книгой, сумка
    for z in (5.4, 9.0):
        r.box(9.3, z, .07, 1.9, .07, WOOD)
    r.box(9.3, 7.2, .03, .03, 3.6, "#b8ad92", 1.82)
    r.box(9.3, 6.35, .05, 1.55, 1.7, "#8a5a4c", .25)
    r.bed(12.75, 7.6, 0, "#5f6a7a")
    r.put("painted_wooden_nightstand", 12.85, 6.2, 0, 0, .5)
    r.put("brass_candleholders", 12.85, 6.2, 0, .64, .25)
    r.table(10.7, 8.75, 1.1, .6)
    r.box(10.85, 8.75, .3, .04, .22, "#d8ceb0", .76)                   # книга
    r.cyl(10.4, 8.75, .1, .07, STEEL, .76)                             # миска
    r.put("painted_wooden_chair_01", 10.6, 7.95, 0, 0, .5)
    r.put("vintage_suitcase", 11.6, 6.4, .3, 0, .6)                  # её чемоданчик
    r.box(11.7, 7.9, .8, .02, 1.6, "#6a5a78", .04)                          # коврик
    return r


CELLARS = {
    "fifteen_cellar": ("ПОДВАЛ ДЕДА", "concrete", "wall_concrete", grandpa, [[6.9, 1.7, 5.7, 2.2], [12.4, 1.2, 2.6, 1.0], [2.6, 2.3, 3.0, 1.1]]),
    "fifteen_saloon_cellar": ("ПОДВАЛ МО", "brick", "wall_brick", mo, [[7.6, 1.7, 4.6, 2.0], [5.2, .5, 7.1, 1.4], [12.2, 1.3, 6.6, 1.3], [2.6, 2.3, 3.0, 1.0]]),
}

if __name__ == "__main__":
    town = json.load(open(os.path.join(MAPS, "town.json"), encoding="utf-8"))
    rules = json.load(open(F, encoding="utf-8"))
    W, H, X1, Z1 = 15, 11, 13, 9
    for mid, (sign, style, wall, fn, lamps) in CELLARS.items():
        ps = []
        for x in range(1, X1 + 1):
            for y in range(1, Z1 + 1):
                if x in (1, X1) or y in (1, Z1):
                    ps.append({"i": len(ps), "n": wall, "x": x, "y": y, "fw": 1, "fh": 1, "h": 2.4, "w": 1, "b": True, "s": True,
                               "l": "obj", "lift": 0, "tag": ""})
        m = {"id": mid, "indoor": True, "w": W, "h": H, "ground": ["d" * W] * H, "player": [3, 3],
             "roofs": [{"x0": 1, "x1": X1, "y0": 1, "y1": Z1, "style": style, "sign": sign, "seed": 3}], "props": ps,
             "npcs": [], "folk_spots": {}, "walk_zones": {}, "portals": [], "exits": [], "lights": [], "lamps": lamps,
             "cast": {"reed": town["cast"]["reed"]} if "reed" in town["cast"] else {}}
        json.dump(m, open(os.path.join(MAPS, mid + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
        rules["houses"][sign] = {"map": mid, "dress": list(fn())}
        print(mid, len(rules["houses"][sign]["dress"]), "деталей")
    json.dump(rules, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
