"""Обстановка комнат Пятнадцатой для каркаса (бесплатно): пишет houses[ВЫВЕСКА] в godot/data/prop_models.json.

  python3 tools/godot/rooms_fifteen.py [ВЫВЕСКА …]      без имён — все дома этого файла
Камера смотрит с юго-востока: задние стены — западная (малый x) и северная (малый z), к ним — высокое.
Поворот 0 — лицом на юг (+z), P/2 — на восток (+x). Координаты — центр вещи на карте, метры.
Старая обстановка карты в этих домах снимается целиком ("^" → "-"): всё, что видно, — отсюда.
"""
import json
import math
import os
import sys

P = math.pi
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "godot/data/prop_models.json")
WOOD, DARK, STEEL, WHITE, RUST, OLIVE, CLOTH = "#7a5638", "#3a2c22", "#7c8280", "#cfcab8", "#8a4c30", "#4e5a44", "#a89a7c"


class Room(list):
    def box(s, x, z, w, h, d, c=WOOD, y=0.0, r=0.0, *flag):
        s.append([f"box:{w},{h},{d}{c}", round(x, 3), round(z, 3), round(r, 4), round(y, 3), 1, *flag])

    def cyl(s, x, z, rad, h, c=STEEL, y=0.0):
        s.append([f"cyl:{rad},{h}{c}", round(x, 3), round(z, 3), 0, round(y, 3)])

    def put(s, name, x, z, r=0.0, y=0.0, fit=1.0):
        s.append([name, round(x, 3), round(z, 3), round(r, 4), round(y, 3), fit])

    def table(s, x, z, w, d, h=.76, c=WOOD, leg=DARK):
        s.box(x, z, w, .07, d, c, h - .07)
        for a in (-1, 1):
            for b in (-1, 1):
                s.box(x + a * (w / 2 - .08), z + b * (d / 2 - .08), .07, h - .07, .07, leg)

    def bench(s, x, z, length, back):       # back: "w" — спинкой к западной стене, "n" — к северной
        if back == "s":                      # спинкой на юг, лицом на север
            s.box(x, z, length, .07, .42, WOOD, .4)
            s.box(x, z + .2, length, .4, .05, WOOD, .5)
            for k in (-1, 1):
                s.box(x + k * (length / 2 - .15), z, .07, .4, .38, DARK)
        elif back == "w":
            s.box(x, z, .42, .07, length, WOOD, .4)
            s.box(x - .2, z, .05, .4, length, WOOD, .5)
            for k in (-1, 1):
                s.box(x, z + k * (length / 2 - .15), .38, .4, .07, DARK)
        else:
            s.box(x, z, length, .07, .42, WOOD, .4)
            s.box(x, z - .2, length, .4, .05, WOOD, .5)
            for k in (-1, 1):
                s.box(x + k * (length / 2 - .15), z, .07, .4, .38, DARK)

    def bed(s, x, z, r=0.0, blanket=OLIVE, sheet=WHITE):
        """r=0 — вдоль z изголовьем на север, r=P/2 — вдоль x изголовьем на восток"""
        s.put("old_bed_frame", x, z, r if r else 0, 0, 1.0)
        long_x = abs(r) > .1
        w, d = (1.85, .82) if long_x else (.82, 1.85)
        s.box(x, z, w, .14, d, sheet, .42)
        if long_x:
            s.box(x - .35, z, 1.15, .05, .86, blanket, .55)
            s.box(x + .68, z, .34, .1, .55, "#ddd8c8", .56)
        else:
            s.box(x, z + .35, .86, .05, 1.15, blanket, .55)
            s.box(x, z - .68, .55, .1, .34, "#ddd8c8", .56)

    def bars(s, x0, z0, x1, z1, h=2.0, step=.2):
        n = max(1, round(math.hypot(x1 - x0, z1 - z0) / step))
        for i in range(n + 1):
            s.cyl(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n, .025, h, "#4a4c4a")
        for y in (.08, 1.0, h - .06):
            s.box((x0 + x1) / 2, (z0 + z1) / 2, max(abs(x1 - x0), .06), .06, max(abs(z1 - z0), .06), "#4a4c4a", y)

    def door(s, x0, z0, x1, z1, h=2.1, c="#6a4a32"):
        """закрытые створки в проёме (две, если проём шире 1,5 м) — только для снимка; h=1.0 — в передней, срезанной стене"""
        n = 2 if abs(x1 - x0) + abs(z1 - z0) > 1.5 else 1
        for i in range(n):
            ax, az = x0 + (x1 - x0) * (i + .5) / n, z0 + (z1 - z0) * (i + .5) / n
            w, d = max(abs(x1 - x0) / n - .03, .08), max(abs(z1 - z0) / n - .03, .08)
            s.box(ax, az, round(w, 2), h, round(d, 2), c, 0, 0, "shot")
            s.box(ax, az, round(w * (1.02 if w > d else 1.4), 2), .1, round(d * (1.02 if d > w else 1.4), 2), DARK, h * .25, 0, "shot")
            s.box(ax, az, round(w * (1.02 if w > d else 1.4), 2), .1, round(d * (1.02 if d > w else 1.4), 2), DARK, h * .8, 0, "shot")

    def gate(s, x0, z0, x1, z1, h=2.0):    # решётчатая дверь камеры — только для снимка
        k = len(s)
        s.bars(x0, z0, x1, z1, h, .14)
        for q in s[k:]:
            while len(q) < 6:
                q.append(1)
            q.append("shot")
        s.box((x0 + x1) / 2 + .3, z0, .16, .22, .09, "#2c2e2c", .95, 0, "shot")      # замок

    def screen(s, x, z, along="z", n=3):    # больничная ширма: створки гармошкой на раме
        for i in range(n):
            k = (i - (n - 1) / 2) * .62
            a = .35 if i % 2 else -.35
            if along == "z":
                s.box(x, z + k, .04, 1.45, .62, "#b9c0b0", .12, a)
            else:
                s.box(x + k, z, .62, 1.45, .04, "#b9c0b0", .12, a)

    def shelf(s, x, z, w, d=.5, h=1.9, along="x", goods=0, c=STEEL):
        """стеллаж: 4 стойки, 4 полки, товар коробками; goods — вариант загрузки"""
        W, D = (w, d) if along == "x" else (d, w)
        for a in (-1, 1):
            for b in (-1, 1):
                s.box(x + a * (W / 2 - .03), z + b * (D / 2 - .03), .05, h, .05, c)
        lv = [.12, .12 + (h - .2) / 3, .12 + (h - .2) * 2 / 3, h - .06]
        for y in lv:
            s.box(x, z, W, .04, D, c, y)
        cols = [CLOTH, "#8a6a48", RUST, OLIVE, "#6a7a78", "#9a8a5c"]
        for li, y in enumerate(lv[:3]):
            t, i = -w / 2 + .12, 0
            while t < w / 2 - .3:
                q = (goods * 7 + li * 5 + i * 3) % 11
                bw, bh = .26 + (q % 4) * .09, .2 + (q % 5) * .06
                if q != 4 and t + bw < w / 2 - .05:          # 4 — пустое место на полке
                    cx = t + bw / 2
                    px, pz = (x + cx, z) if along == "x" else (x, z + cx)
                    a, b = (bw, d * .7) if along == "x" else (d * .7, bw)
                    s.box(px, pz, round(a, 2), round(bh, 2), round(b, 2), cols[q % 6], y + .04)
                t += bw + .07
                i += 1


def sheriff():
    """Участок шерифа Брэддока, внутри x 21..37, z 56..67; дверь — x 24..26 в северной стене.
    Акцент — стол шерифа под лампой, за спиной оружие; две камеры на юго-востоке: одна пустая и открыта, вторая обжита —
    «номер Лена»: коврик, фотография, кружка (спит тут чаще, чем дома). Угол дежурного с печкой — на юго-западе."""
    r = Room()
    r.box(28.6, 59.5, 3.2, .02, 2.6, "#5c6a4c")                        # ковёр
    r.put("metal_office_desk", 28.6, 58.7, 0, 0, 2.0)
    r.put("ArmChair_01", 28.6, 57.7, 0, 0, .85)
    r.put("vintage_oil_lamp", 27.9, 58.55, 0, .79, .25)
    r.box(29.3, 58.5, .42, .26, .22, "#6a4a30", .79)                   # радио
    r.put("modified_thermos", 28.9, 58.75, .4, .79, .2)
    r.box(28.4, 58.8, .3, .03, .42, WHITE, .79)                        # дела
    r.put("lib:hang_lamp", 28.6, 59.0, 0, 1.75, .5)
    r.put("wooden_stool_01", 28.7, 60.0, .3, 0, .45)
    r.box(28.6, 56.28, 2.3, .55, .42, WOOD)                            # оружейная стойка: ящик, щит, стволы
    r.box(28.6, 56.1, 2.3, 1.35, .06, DARK, .55)
    for i, h in enumerate((1.1, 1.0, 1.15, .95, 1.1)):
        if i != 3:                                                     # одно гнездо пустое
            r.box(27.75 + i * .42, 56.22, .05, h, .07, "#24221f", .6)
    r.put("lib:notice_board", 31.2, 56.16, 0, 0, 1.3)
    r.put("painted_wooden_cabinet", 33.0, 56.42, 0, 0, 1.15)
    r.put("drawer_cabinet", 34.7, 56.35, 0, 0, 1.1)
    r.box(36.3, 56.5, .75, .95, .65, OLIVE)                            # сейф
    r.put("cardboard_box_01", 36.3, 56.45, .2, .95, .5)
    r.put("metal_office_desk", 34.2, 59.5, 0, 0, 1.8)                  # стол помощника
    r.put("painted_wooden_chair_01", 34.2, 58.6, .15, 0, .55)
    r.box(33.8, 59.45, .4, .2, .35, "#4c4f4a", .72)                    # машинка
    r.put("cardboard_box_01", 34.8, 59.45, .3, .72, .4)
    r.put("old_military_crate", 36.3, 60.9, P / 2, 0, .95)             # улики
    r.bench(21.35, 58.4, 2.2, "w")                                     # ждут приёма
    r.put("lib:coat_rack", 22.3, 56.5, .3, 0, .8)
    r.box(21.06, 61.0, .04, .95, 1.4, "#b8a276", .95)                  # карта округа на стене
    r.put("barrel_stove", 21.75, 62.6, 0, 0, .65)
    r.cyl(21.75, 62.6, .07, 1.25, "#3a3a38", .85)
    r.put("dry_branches_medium_01", 21.6, 63.6, 1.2, 0, .6)
    r.bed(21.75, 65.5, 0, "#6d4a3a")
    r.put("painted_wooden_nightstand", 22.75, 66.4, 0, 0, .5)
    r.put("Lantern_01", 22.75, 66.4, 0, .64, .25)
    r.table(24.6, 64.2, 1.1, .8)                                       # домино дежурных
    r.put("wooden_stool_01", 23.7, 64.2, .2, 0, .45)
    r.put("wooden_stool_01", 25.5, 64.3, .5, 0, .45)
    r.put("lib:post", 25.2, 61.2, 0, 0, .6)
    # камеры
    r.bars(27, 62.7, 29, 62.7)
    r.bars(30, 62.7, 34, 62.7)
    r.bars(35, 62.7, 37, 62.7)
    r.gate(29.05, 62.7, 29.95, 62.7)
    r.gate(34.05, 62.7, 34.95, 62.7)
    r.door(24, 55.5, 26, 55.5)
    r.bars(27, 62.7, 27, 67)
    r.bars(32, 62.7, 32, 67)
    r.bed(31.35, 65.3, 0, "#77705c")
    r.put("wooden_bucket_01", 27.55, 66.4, .3, 0, .4)
    r.bed(36.35, 65.3, 0, "#7d3f30")
    r.box(34.6, 65.4, 1.5, .02, 1.1, "#8c5a3a")                        # коврик Лена
    r.put("wooden_crate_01", 35.4, 66.45, .1, 0, .5)
    r.put("standing_picture_frame_01", 35.3, 66.4, .4, .4, .2)
    r.put("wooden_bucket_01", 32.5, 66.45, 1, 0, .4)
    return r


def clinic():
    """Клиника Дока Миры, внутри x 42..56, z 56..66; дверь — x 43..45 в северной стене.
    Приём у входа, палата на три койки вдоль восточной стены, операционная в юго-западном углу под своей лампой."""
    r = Room()
    r.door(43, 55.5, 45, 55.5, 2.1, "#a8a898")
    r.put("potted_plant_01", 42.5, 56.6, 0, 0, .6)                     # цветок Дока
    r.bench(42.35, 58.6, 2.2, "w")
    r.box(45.9, 56.04, .65, .95, .04, "#e2dcc6", .95)                  # таблица для глаз
    r.put("vintage_cabinet_01", 47.6, 56.4, 0, 0, 1.6)                 # аптека за стеклом
    r.put("painted_wooden_shelves", 49.2, 56.28, 0, 0, .75)
    r.put("drawer_cabinet", 50.6, 56.32, 0, 0, 1.0)
    r.put("metal_office_desk", 48.6, 58.8, 0, 0, 1.9)
    r.put("painted_wooden_chair_01", 48.6, 57.9, 0, 0, .55)
    r.put("metal_stool_01", 48.7, 59.9, 0, 0, .4)
    r.put("vintage_oil_lamp", 47.95, 58.65, 0, .75, .25)
    r.box(48.5, 58.7, .2, .34, .24, "#24221f", .75)                    # микроскоп
    for i in range(4):
        r.cyl(48.95 + i * .13, 58.6, .045, .16, "#8a9a6a" if i % 2 else "#a8b4ac", .75)   # пробы «святой воды»
    # палата
    for i, z in enumerate((57.3, 60.2, 63.1)):
        r.bed(54.75, z, P / 2, ("#6a7a78", "#8a6a58", "#6a7a78")[i])
        r.put("painted_wooden_nightstand", 55.6, z + 1.0, -P / 2, 0, .5)
    r.put("Lantern_01", 55.6, 58.3, 0, .64, .22)
    r.put("potted_plant_01", 55.6, 64.1, 0, .64, .25)
    r.screen(52.75, 60.2)
    r.cyl(53.9, 64.0, .02, 1.75, STEEL)                                # капельница
    r.cyl(53.9, 64.0, .16, .03, STEEL)
    r.box(53.9, 64.0, .16, .26, .06, "#b8a890", 1.45)
    r.put("painted_wooden_chair_01", 53.5, 58.5, 1.2, 0, .55)
    r.put("wooden_bucket_01", 53.2, 61.8, .4, 0, .38)
    # операционная
    r.box(46.2, 63.2, 2.0, .1, .72, STEEL, .78)
    r.box(46.2, 63.2, .5, .78, .42, "#5c625f")
    r.put("lib:hang_lamp", 46.2, 63.2, 0, 1.75, .6)
    r.table(48.1, 62.6, .55, .85, .82, STEEL, STEEL)                   # столик с инструментом
    r.box(48.1, 62.6, .35, .05, .5, WHITE, .82)
    r.screen(49.6, 62.9)
    r.box(42.6, 61.2, .7, 1.45, .68, WHITE)                            # холодильник с сывороткой
    r.box(42.4, 62.7, .5, .82, .62, WHITE)                             # раковина
    r.put("ornate_mirror_01", 42.08, 62.7, P / 2, 1.05, .5)
    r.box(43.1, 65.3, 1.75, .56, .8, "#c8c4b6")                        # ванна
    r.put("wooden_bucket_01", 44.5, 65.3, .5, 0, .4)
    r.shelf(47.6, 65.65, 1.7, .45, 1.0, "x", 3)
    r.box(51.6, 65.4, 2.1, .06, .62, OLIVE, .42)                       # носилки на козлах
    r.box(50.9, 65.4, .08, .42, .55, DARK)
    r.box(52.3, 65.4, .08, .42, .55, DARK)
    return r


def council():
    """Совет (ратуша) Ады Кернс, внутри x 61..79, z 55..66; дверь — x 62..64 в северной стене.
    Акцент — длинный стол совета под портретом смотрителя; лавки просителей смотрят на него; стол Ады и архив — на востоке.
    В тёмном юго-западном углу под брезентом — детские чемоданы: их сюда снесли и стараются не замечать."""
    r = Room()
    r.door(62, 54.5, 64, 54.5)
    r.box(69, 58.6, 6.6, .02, 3.0, "#7a3026")                          # ковёр под столом и дорожка
    r.box(69, 62.8, 1.3, .02, 5.2, "#7a3026")
    r.table(69, 58.6, 5.2, 1.1, .78, "#6a4630")
    for i, x in enumerate((66.9, 68.0, 70.0, 71.1)):
        r.put("painted_wooden_chair_01", x, 57.7, (.1, -.12, .05, -.1)[i], 0, .55)
    r.put("ArmChair_01", 69, 57.45, 0, 0, .9)                          # кресло смотрителя
    r.put("painted_wooden_chair_01", 66.05, 58.6, P / 2, 0, .55)
    r.put("painted_wooden_chair_01", 72.0, 58.7, -P / 2 + .2, 0, .55)
    r.put("brass_candleholders", 67.3, 58.5, 0, .78, .35)
    r.put("brass_candleholders", 70.8, 58.5, 0, .78, .35)
    r.box(68.6, 58.6, .34, .04, .46, WHITE, .78)
    r.cyl(69.5, 58.65, .11, .26, "#a8b4ac", .78)                       # банка с крышками — голосуют
    r.put("lib:hang_lamp", 67.8, 58.9, 0, 1.75, .5)
    r.put("lib:hang_lamp", 70.3, 58.9, 0, 1.75, .5)
    r.box(69, 55.08, 1.0, 1.15, .06, "#8a6a2c", .85)                   # портрет смотрителя
    r.box(69, 55.12, .8, .95, .03, "#3a3a34", .95)
    r.cyl(66.6, 55.6, .03, 2.1, "#8a6a2c")                             # знамя
    r.box(66.95, 55.6, .65, .95, .04, "#5e7f7a", 1.05)
    r.put("vintage_grandfather_clock_01", 72.2, 55.35, 0, 0, .7)
    r.put("wooden_bookshelf_worn", 74.2, 55.4, 0, 0, 1.3)
    r.put("wooden_bookshelf_worn", 75.75, 55.4, 0, 0, 1.3)
    r.put("drawer_cabinet", 77.6, 55.35, 0, 0, 1.1)
    r.put("metal_office_desk", 76.4, 58.6, 0, 0, 1.9)                  # стол Ады
    r.put("painted_wooden_chair_01", 76.4, 57.7, 0, 0, .55)
    r.box(75.8, 58.5, .5, .42, .42, "#4c5a50", .75)                    # терминал
    r.put("vintage_oil_lamp", 77.1, 58.5, 0, .75, .25)
    r.put("wooden_stool_01", 76.3, 59.8, .3, 0, .45)
    r.shelf(78.55, 62.6, 2.6, .5, 1.9, "z", 2, WOOD)                   # архив
    r.put("cardboard_box_01", 77.7, 64.6, .3, 0, .6)
    r.put("cardboard_box_01", 78.4, 64.9, 1.1, 0, .6)
    for z in (61.9, 63.6):                                             # лавки просителей
        r.bench(66.4, z, 2.6, "s")
        r.bench(71.6, z, 2.6, "s")
    r.box(74.1, 61.2, .6, 1.05, .45, WOOD)                             # ящик жалоб на тумбе
    r.put("potted_plant_01", 61.6, 55.7, 0, 0, .6)
    r.put("lib:coat_rack", 65.0, 55.5, .2, 0, .8)
    r.put("barrel_stove", 61.8, 60.4, 0, 0, .65)
    r.cyl(61.8, 60.4, .07, 1.25, "#3a3a38", .85)
    r.put("wooden_bucket_01", 61.7, 61.4, .5, 0, .4)
    r.put("vintage_suitcase", 61.8, 64.0, .4, 0, .6)
    r.put("vintage_suitcase", 62.5, 64.6, 1.3, 0, .6)
    r.box(61.9, 65.1, 1.3, .6, .9, "#6d6a55", 0, .1)                   # брезент
    r.put("lib:post", 64.4, 60.2, 0, 0, .6)
    r.put("lib:post", 74.6, 62.8, .4, 0, .6)
    return r


def freight():
    """Склад «Пасифик Фрейт», внутри x 49..67, z 4..14; ворота — x 56..58 в южной стене, проход на север свободен.
    Запад — приёмка: стол, весы, поддоны; восток — три ряда стеллажей; в дальнем углу за стеллажами лёжка сторожа.
    У ворот — вскрытый ящик груза от 22 октября 2077: сорок один школьный ранец, не доехали."""
    r = Room()
    r.door(56, 14.5, 58, 14.5, 1.0, "#5c5f52")
    r.put("metal_office_desk", 51.0, 6.2, 0, 0, 1.9)
    r.put("painted_wooden_chair_01", 51.0, 5.3, 0, 0, .55)
    r.box(50.4, 6.1, .5, .42, .42, "#4c5a50", .75)                     # терминал учёта
    r.box(51.4, 6.2, .3, .05, .42, WHITE, .75)
    r.put("Lantern_01", 51.8, 6.1, 0, .75, .22)
    r.put("drawer_cabinet", 49.9, 4.4, 0, 0, 1.1)
    r.put("lib:notice_board", 52.6, 4.16, 0, 0, 1.3)
    r.put("lib:hang_lamp", 51.1, 6.5, 0, 1.75, .5)
    r.box(53.9, 7.9, .95, .14, .95, STEEL)                             # весы платформенные
    r.box(53.9, 7.45, .12, 1.2, .1, STEEL, .1)
    r.box(53.9, 7.45, .5, .3, .14, WHITE, 1.15)
    for x, z in ((50.4, 10.0), (50.4, 12.5), (53.3, 12.6)):            # поддоны
        r.box(x, z, 1.5, .14, 1.3, "#8a6a48")
    for dx, dz, y, w in ((-.35, -.3, .14, .6), (.35, -.28, .14, .62), (-.33, .33, .14, .6), (.36, .34, .14, .55), (0, -.2, .75, .62)):
        r.box(50.4 + dx, 10.0 + dz, w, .6, .56, ("#8a6a48", "#7d6446")[y > .2], y, .04)
    r.put("lib:sack_a", 50.1, 12.3, .3, .14)
    r.put("lib:sack_b", 50.8, 12.7, 1.2, .14)
    r.put("wooden_military_crate", 53.3, 12.35, 0, .14, 1.0)
    r.put("old_military_crate", 53.3, 12.95, .1, .14, .9)
    for i, (x, z) in enumerate(((55.0, 5.0), (55.7, 4.75), (55.4, 5.6))):
        r.put("Barrel_01", x, z, i, 0, .6)
    r.put("hand_truck", 55.1, 10.3, .6, 0, .7)
    for i, x in enumerate((59.0, 61.3, 63.6, 65.9)):                   # ряды стеллажей
        r.shelf(x, 4.35, 2.1, .55, 2.0, "x", i)
    for i, x in enumerate((60.6, 62.9, 65.2)):
        r.shelf(x, 7.4, 2.1, .6, 2.0, "x", i + 4, (STEEL, WOOD, STEEL)[i])
    for i, x in enumerate((60.6, 62.9)):
        r.shelf(x, 10.5, 2.1, .6, 2.0, "x", i + 8, (WOOD, STEEL)[i])
    r.put("wooden_ladder", 63.9, 8.6, .5, 0, .9)
    r.put("industrial_storage_cart", 59.4, 12.6, .15, 0, 1.4)
    r.box(54.9, 13.0, .95, .5, .7, "#8a6a48")                          # ящик с ранцами, крышка рядом
    r.box(54.85, 12.4, .95, .05, .5, "#8a6a48", 0, .5)
    r.bed(66.3, 12.4, 0, OLIVE)                                        # сторож
    r.put("wooden_crate_01", 65.3, 13.1, .1, 0, .55)
    r.put("Lantern_01", 65.3, 13.1, 0, .42, .22)
    return r


def water():
    """Контора водокачки, внутри x 136..146, z 26..32; двери — x 139..141 в южной стене и z 29..30 в западной.
    Акцент — насос, «сердце города»: станина, мотор, маховик, трубы в стену. Стол техника у пульта, верстак на востоке."""
    r = Room()
    r.door(139, 32.5, 141, 32.5, 1.0, "#5c6a5c")
    r.door(135.5, 29, 135.5, 30, 2.1, "#5c6a5c")
    r.box(143.2, 28.0, 2.6, .22, 1.3, "#6a6a62")                       # станина
    r.box(142.5, 28.0, 1.0, .75, .75, "#5e7f7a", .22)                  # мотор
    r.cyl(143.9, 28.0, .42, .95, "#5e7f7a", .22)                       # камера насоса
    r.cyl(143.9, 28.0, .16, .35, RUST, 1.17)
    r.box(143.25, 28.0, .1, .9, .9, "#3a3a38", .3)                     # маховик
    r.cyl(143.9, 26.35, .13, 1.5, RUST)                                 # стояк
    r.box(143.9, 27.0, .22, .22, 1.3, RUST, .5)
    r.box(142.6, 26.3, 2.7, .18, .18, RUST, 1.35)                      # магистраль по стене
    r.box(144.9, 26.3, 1.9, .18, .18, RUST, .5)
    r.cyl(142.4, 26.4, .2, .06, "#c4361f", 1.6)
    r.box(140.4, 26.2, 1.5, 1.35, .32, OLIVE, .3)                      # пульт с манометрами
    for i in range(3):
        r.box(139.95 + i * .45, 26.37, .26, .26, .04, WHITE, 1.15)
    r.put("metal_office_desk", 137.5, 26.7, 0, 0, 1.7)
    r.box(137.0, 26.6, .5, .42, .42, "#4c5a50", .75)                   # терминал
    r.put("vintage_oil_lamp", 138.1, 26.6, 0, .75, .25)
    r.put("painted_wooden_chair_01", 137.5, 27.7, P, 0, .55)
    r.box(136.06, 28.0, .04, .9, 1.2, "#b8a276", .95)                  # план водопровода
    r.table(145.5, 30.1, .75, 2.2, .85)                                # верстак
    r.put("metal_toolbox", 145.5, 29.6, P / 2, .85, .5)
    r.box(145.5, 30.6, .3, .16, .4, RUST, .85)
    r.put("modified_thermos", 145.4, 31.0, 0, .85, .2)
    r.put("metal_tool_chest", 143.8, 31.3, P, 0, .75)
    for i in range(3):                                                 # трубы у стены
        r.box(142.1, 31.2 + i * .16, 1.7, .12, .12, RUST, .02 + (i == 1) * .1)
    r.put("metal_jerrycan", 136.5, 31.4, .3, 0, .45)
    r.put("metal_jerrycan", 137.0, 31.5, 1.0, 0, .45)
    r.put("Barrel_02", 138.0, 31.3, .4, 0, .6)
    r.put("wooden_bucket_01", 142.2, 29.3, .4, 0, .4)                  # под капелью
    r.box(141.9, 29.4, 1.1, .015, .8, "#4a4438")                       # мокрое пятно
    r.put("lib:hang_lamp", 142.4, 29.3, 0, 1.75, .5)
    return r


def office():
    """Контора свалки, внутри x 123..133, z 58..64; двери — x 126..128 в южной стене и z 60..61 в западной.
    Приёмщик сидит лицом к двери, за спиной сейф. Вдоль стены — полки с разобранным хламом, на стене — колпаки от машин."""
    r = Room()
    r.door(126, 64.5, 128, 64.5, 1.0, "#7a4a38")
    r.door(122.5, 60, 122.5, 61, 2.1, "#7a4a38")
    r.box(130.0, 60.7, 2.4, .02, 2.4, "#6d4a3a")
    r.put("metal_office_desk", 130.4, 60.7, P / 2, 0, 1.8)
    r.put("ArmChair_01", 131.6, 60.7, -P / 2, 0, .85)
    r.box(130.35, 60.1, .42, .42, .5, "#4c5a50", .72)                  # терминал
    r.put("vintage_oil_lamp", 130.4, 61.4, 0, .72, .25)
    r.put("CashRegister_01", 130.4, 60.8, -P / 2, .72, .45)
    r.box(132.35, 58.6, .85, 1.1, .75, OLIVE)                          # сейф
    r.shelf(124.4, 58.35, 2.2, .5, 1.8, "x", 1)
    r.shelf(126.8, 58.35, 2.2, .5, 1.8, "x", 6, WOOD)
    for x, y, q in ((128.6, 1.45, .2), (129.1, 1.05, .17), (129.6, 1.5, .22)):
        r.box(x, 58.06, q * 2, q * 2, .04, STEEL, y)                   # колпаки
    r.box(129.0, 63.0, .9, .14, .9, STEEL)                             # весы
    r.box(129.0, 63.4, .12, 1.1, .1, STEEL, .1)
    r.box(129.0, 63.4, .46, .3, .14, WHITE, 1.05)
    for i, (x, z, c) in enumerate(((123.6, 62.2, RUST), (123.6, 63.2, STEEL), (124.6, 63.3, "#6d8a7a"))):   # медь, жесть, стекло
        r.box(x, z, .8, .5, .75, "#8a6a48", 0, .06 * i)
        r.box(x, z, .66, .1, .6, c, .5, .06 * i)
    r.put("old_tyre", 131.0, 63.3, .2, 0, .8)
    r.cyl(132.2, 63.2, .38, .3, "#8a5a34")                             # бухта меди
    r.cyl(132.2, 63.2, .3, .25, "#8a5a34", .3)
    r.put("barrel_stove", 132.4, 62.1, 0, 0, .6)
    r.put("wooden_stool_01", 129.1, 60.8, .3, 0, .45)
    r.put("lib:hang_lamp", 130.2, 60.8, 0, 1.75, .5)
    return r


def lodge():
    """Сторожка свалки, внутри x 135..143, z 73..77; дверь — x 138..140 в южной стене.
    Один человек и пёс: койка, печка с чайником, стол у окна, у печки — подстилка и миска."""
    r = Room()
    r.door(138, 77.5, 140, 77.5, 1.0)
    r.bed(135.65, 74.2, 0, "#6d4a3a")
    r.put("painted_wooden_nightstand", 136.6, 73.45, 0, 0, .5)
    r.put("Lantern_01", 136.6, 73.45, 0, .64, .22)
    r.put("painted_wooden_cabinet", 138.0, 73.4, 0, 0, 1.0)
    r.table(140.1, 73.75, 1.3, .8)
    r.put("painted_wooden_chair_01", 139.0, 73.9, P / 2 + .15, 0, .5)
    r.put("wooden_stool_01", 140.3, 74.75, .3, 0, .45)
    r.box(140.35, 73.6, .4, .26, .22, "#6a4a30", .76)                  # приёмник
    r.put("modified_thermos", 139.8, 73.8, 0, .76, .2)
    r.put("barrel_stove", 142.2, 73.65, 0, 0, .6)
    r.cyl(142.2, 73.65, .07, 1.2, "#3a3a38", .8)
    r.box(142.2, 75.2, .95, .07, .75, "#6d6a55", 0, .1)                # подстилка пса
    r.cyl(141.4, 75.6, .14, .07, STEEL)
    r.box(141.1, 73.1, .9, .05, .22, WOOD, 1.3)                        # полка с банками
    for i in range(4):
        r.cyl(140.8 + i * .2, 73.12, .05, .14, RUST if i % 2 else STEEL, 1.35)
    r.put("wooden_crate_01", 135.6, 76.2, .1, 0, .6)
    r.put("metal_jerrycan", 136.4, 76.4, .5, 0, .4)
    r.put("rusted_spade_01", 142.6, 76.4, .3, 0, .6)
    return r


ROOMS = {"★ШЕРИФ": sheriff, "+КЛИНИКА": clinic, "СОВЕТ": council, "PACIFIC FREIGHT": freight, "ВОДА": water,
         "КОНТОРА": office, "<null>": lodge}

if __name__ == "__main__":
    j = json.load(open(F, encoding="utf-8"))
    for sign in sys.argv[1:] or ROOMS:
        d = ROOMS[sign]()
        j["houses"][sign] = {"replace": [["^", "-"]], "dress": list(d)}
        print(sign, len(d), "деталей")
    json.dump(j, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
