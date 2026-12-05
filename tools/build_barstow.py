"""
Барстоу — изометрический город из нескольких локаций (тайлы «Zombie City», см. README → «Изометрия»).

  barstow         трасса I-15: мотель «Сансет», стоянка караванщиков (Роза), выходы на карту мира;
  barstow_depot   сортировочная: пути, платформы, водонапорная башня, контора депо — гули;
  barstow_center  центр: отель, магазин MART, кинотеатр «Мираж», руины — гули и светящиеся;
  barstow_order   тайное святилище Ордена Тайн за кинотеатром (пускает только с брошью Ордена);
  barstow_base    логистическая база морской пехоты (к востоку от депо): КПП, плац, автопарк,
                  казармы, два ангара, командный бункер с журналом последних дней гарнизона —
                  сержант Р. Холт, дед Дэкса. Район необязательный: свой флаг зачистки и награда.

Переходы между локациями — порталы (жёлтые ромбы на земле), на карту мира — с трассы.
Зачистка: когда в депо или в центре не остаётся гулей, район отмечается (clear_flag в
data/locations.json), это двигает квест «Зачистка Барстоу».

Запуск из папки game_project:  .venv/bin/python tools/build_barstow.py
"""
import json
import os

from isokit import Town, make_neon_tile

GHOULS = ["feral", "feral", "ghoul_runner"]
HORDE = ["feral", "feral", "feral", "ghoul_runner", "ghoul_runner"]


def horde(k, trigger, door, count, msg, kinds=HORDE):
    """Толпа в доме: подошёл к зоне trigger (x0, y0, x1, y1) — из клетки door вываливаются count гулей."""
    k.hordes.append({"trigger": list(trigger), "door": list(door), "count": count, "kinds": kinds, "msg": msg})


def ghouls(k, x0, y0, x1, y1, n, glowing=0):
    """Стая гулей в прямоугольнике (на свободных клетках)."""
    placed = 0
    reach = k.reachable()
    for _ in range(n * 40):
        if placed >= n + glowing:
            break
        x, y = k.rnd.randint(x0, x1), k.rnd.randint(y0, y1)
        if not k.free(x, y) or (x, y) not in reach or (x, y) in {(e[1], e[2]) for e in k.enemies}:
            continue
        kind = "rad_mutant" if placed < glowing else k.rnd.choice(GHOULS)
        k.enemies.append([kind, x, y])
        k.taken.add((x, y))
        placed += 1


# ================================================================ трасса
def build_road():
    W, H = 44, 34
    k = Town(W, H, start=(2, 21), seed=31)
    k.dust(0, 0, W - 1, H - 1)
    k.road_x(20, 22)
    k.pavers(0, 18, W - 1, 19)
    k.pavers(0, 23, W - 1, 24)
    k.road_y(31, 33, 0, 17)                        # на север, к депо
    k.road_y(20, 22, 25, H - 1)                    # на юг, в центр
    k.exits = [(0, y) for y in (20, 21, 22)] + [(W - 1, y) for y in (20, 21, 22)]
    for t in k.exits:
        k.taken.add(t)
    k.portal([(x, 0) for x in (31, 32, 33)], "barstow_depot", (20, 31), "Депо")
    k.portal([(x, H - 1) for x in (20, 21, 22)], "barstow_center", (21, 2), "Центр Барстоу")

    # мотель «Сансет»: контора с неоном и четыре номера
    k.building(3, 10, 9, 16, "D", floor="Ground C1_N", doors=[("s", 3, 12)], windows=[("s", 1, 21), ("s", 5, 21)],
               sign="МОТЕЛЬ")
    k.sign("WallDetail 8", 6, 16, "s")
    k.terminal("Object22_S", 5, 10, "barstow_motel")
    k.box("Object26_S", 8, 10, "касса мотеля", {"крышки": 25, "отмычка": 1})
    for i, x0 in enumerate((12, 17, 22, 27)):
        k.building(x0, 11, x0 + 3, 16, "B", floor="Ground E1_N", doors=[("s", 1, 12)], windows=[("s", 3, 18)],
                   sign=f"{i + 4}")
        if i == 3:   # номер 7 — заперт, внутри тайник
            k.box("Object26_N", x0 + 2, 11, "тайник в номере 7", {"стимулятор": 1, "патроны": 15, "крышки": 40},
                  requires={"item": "отмычка", "msg": "Номер 7 заперт на два замка. Нужна отмычка."})
        else:
            k.box("Object17_N", x0 + 1, 11, "тумбочка", {"бинт": 1} if i == 0 else {"крышки": 6})
    k.sign("WallDetail 5", 30, 13, "e")            # пожарная лестница на торце

    # стоянка караванщиков
    camp = [(x, 9) for x in range(35, 43)]
    k.edge_line("Fence A1", camp, "n")
    k.edge_line("Fence A1", [(42, y) for y in range(9, 17)], "e")
    k.pavers(35, 9, 42, 16, broken=0.4)
    for x, y, t in [(36, 10, "Object25_N"), (37, 10, "Object19_N"), (41, 10, "Object1_N"), (41, 11, "Object23_E"),
                    (36, 14, "Object17_E"), (40, 15, "Object10_S")]:
        k.obj(t, x, y)
    k.npcs.append(["rose", 38, 13])

    # за дорогой — пустырь, машины, пара гулей у развалин
    k.building(4, 27, 11, 32, "A", floor="Ground A6_N", doors=[("n", 3, 3)], ruined=True)
    # гули — только снаружи коробки: у развалин два одноклеточных лаза (дверь 7,27 и промоина 8,32),
    # и гули, запертые внутри, забиваются в угол (8,31) и не выходят под выстрел
    ghouls(k, 12, 28, 16, 32, 2)
    ghouls(k, 12, 25, W - 2, H - 2, 4)
    ghouls(k, 1, 25, 3, H - 2, 2)
    # толпа вываливается из дверного проёма на двор (7,26), а не изнутри комнаты 6×4: пятнадцать тел
    # в такой коробке застревали в проёме и не доходили до Дэкса — контракт вставал на стадии 20
    horde(k, (4, 24, 11, 26), (7, 26), 15, "Из развалин за дорогой вываливается толпа гулей!")
    k.car(1, 12, 20, "E")
    k.car(9, 26, 21, "E")
    k.car(4, 36, 27, "N")
    for x in range(3, W - 2, 6):
        k.lamp(x, 18)
        k.lamp(x + 3, 24)
    k.obj("Object20_N", 30, 19)
    k.obj("Object28_N", 23, 24)
    k.splats(1, 20, W - 2, 22, 10)
    k.scatter(["Object18_N", "Object13_N", "Object12_N"], 1, 1, W - 2, H - 2, 14, block=False, only_dust=True)
    k.grass(1, 1, W - 2, H - 2, 30)
    k.scatter(["Tree A1_N"], 1, 1, W - 2, 8, 3, only_dust=True)
    # блокпост при въезде: ползунки из бетонных блоков и полицейской машины, шагов за десять — укрытия под огнём
    k.crosswalk(14, 20, 14, 22)
    k.crosswalk(32, 20, 32, 22)
    k.crosswalk(20, 18, 22, 18)
    k.manhole(6, 21)
    k.manhole(25, 21)
    k.manhole(21, 28)
    k.barrier(7, 20, 7, 21)
    k.car(6, 9, 22, "E")
    k.car(6, 15, 20, "N")
    k.barrier(17, 22, 19, 22, hazard=False)
    k.fire_barrel(8, 19)
    k.fire_barrel(11, 24)
    k.fire_barrel(16, 18)
    k.splats(5, 19, 18, 24, 12)
    # второй рубеж перед лагерем: скорая и блоки, засада из руин
    k.car(4, 27, 20, "E")
    k.barrier(30, 20, 30, 21)
    k.barrier(25, 23, 27, 23, hazard=False)
    k.fire_barrel(29, 24)
    k.fire_barrel(32, 18)
    k.scatter(["Object27_N"], 5, 18, 34, 24, 8, block=False)
    # свет: неон мотеля, тёплые окна номеров, огонь в лагере караванщиков
    k.light(6, 16, 280, (255, 70, 190), 0.12, dy=-90)
    for x0 in (12, 17, 22, 27):
        k.light(x0 + 1, 17, 200, (255, 200, 120), 0.03, dy=-70)
    k.fire_barrel(37, 12, block=False)
    k.fire_barrel(40, 14, block=False)
    k.night = [118, 112, 138]
    for _ri in range(len(k.roofs)):
        k.roof_props(_ri, ["Object4_N", "Object5_N", "Object3_N", "Object6_N", "Object24_N", "Object9_N"], 3 + _ri % 2, seed=k.W)
    k.check()
    k.save("data/maps/barstow.json", hordes=k.hordes)
    return k


# ================================================================ депо
def build_depot():
    W, H = 42, 34
    k = Town(W, H, start=(20, 31), seed=32)
    k.dust(0, 0, W - 1, H - 1)
    for y in (6, 10, 14):                          # три пути
        k.rails_x(y)
    k.ground("Ground E1_N", 0, 8, W - 1, 8, rot=False)   # платформы между путями
    k.ground("Ground E1_N", 0, 12, W - 1, 12, rot=False)
    k.road_y(19, 21, 17, H - 1)
    k.portal([(x, H - 1) for x in (19, 20, 21)], "barstow", (32, 2), "Трасса")
    k.road_x(15, 17, x0=22)                        # на восток — к базе морпехов
    k.portal([(W - 1, y) for y in (15, 16, 17)], "barstow_base", (2, 17), "База морпехов",
             requires={"flag": "barstow_base_gate",
                       "msg": "Ворота восточного проезда заперты с пульта конторы депо."})

    # грузы на платформах и у путей
    k.scatter(["Object25_N", "Object26_N", "Object17_E", "Object24_N", "Object23_N"], 1, 8, W - 2, 8, 10)
    k.scatter(["Object25_E", "Object26_E", "Object19_N", "Object1_N"], 1, 12, W - 2, 12, 9)
    k.scatter(["Object10_S", "Object11_S", "Object16_N"], 1, 15, W - 2, 17, 6)
    k.obj("Object6_N", 6, 3)                       # водонапорная башня
    for x in (3, 15, 27, 39):                      # семафоры
        if k.free(x, 5):
            k.obj("StreetLamp 2_N", x, 5)

    # контора депо
    k.building(24, 19, 36, 27, "D", floor="Ground E1_N", doors=[("s", 3, 12)],
               windows=[("s", 1, 21), ("s", 7, 21), ("s", 10, 21), ("w", 3, 21)], sign="ДЕПО")
    k.sign("WallDetail 5", 36, 22, "e")
    k.terminal("Object22_S", 26, 19, "barstow_depot")
    k.box("Object26_S", 30, 19, "сейф депо", {"крышки": 80, "патроны": 20, "стимулятор": 1},
          requires={"flag": "depot_safe_open", "msg": "Сейф депо. Электронный замок — открывается с терминала конторы."})
    k.box("Object17_N", 35, 23, "шкаф кладовщика", {"бинт": 2, "химикаты": 1})
    # склад-ангар без крыши (крышу снесло)
    k.building(4, 19, 14, 27, "B", floor="Ground E1_N", doors=[("e", 4, 3)], ruined=True)
    k.scatter(["Object25_N", "Object26_N", "Object24_N"], 5, 20, 13, 26, 6)
    k.box("Object24_N", 12, 25, "ящик с маркировкой East Forge", {"химикаты": 3, "антирадин": 1})

    # брошенные на путях «вагоны» — ржавые кузова, сараи для инструмента, ограда двора, мусор и бурьян
    for i, (n, x, y, side) in enumerate(((3, 4, 4, "E"), (7, 12, 4, "E"), (5, 26, 4, "E"), (9, 34, 8, "E"), (2, 8, 8, "E"),
                                         (10, 18, 12, "E"), (4, 30, 12, "E"), (1, 36, 4, "E"))):
        k.car(n, x, y, side)
    k.building(30, 1, 36, 3, "B", floor="Ground E1_N", doors=[("s", 2, 12)], ruined=True)
    k.building(2, 30, 8, 32, "A", floor="Ground A6_N", doors=[("n", 2, 3)], ruined=True)
    k.edge_line("Fence A1", [(x, 17) for x in range(1, 17)], "n")
    k.edge_line("Fence A1", [(x, 17) for x in range(24, 40)], "n")
    k.scatter(["Object18_N", "Object13_N", "Object12_N"], 1, 1, W - 2, H - 2, 26, block=False, only_dust=True)
    k.scatter(["Object20_N", "Object28_N", "Object10_S"], 1, 18, W - 2, H - 2, 10)
    k.scatter(["Tree A1_N"], 1, 1, W - 2, 6, 4, only_dust=True)
    ghouls(k, 2, 2, W - 3, 17, 14, glowing=2)
    ghouls(k, 5, 20, 13, 26, 3)
    ghouls(k, 25, 20, 35, 26, 2)
    horde(k, (15, 20, 18, 26), (12, 23), 18, "Ворота ангара трещат — изнутри лезет целая стая!")
    horde(k, (24, 28, 31, 31), (27, 25), 12, "Из конторы депо с воем выбегают гули!",
          kinds=HORDE + ["rad_mutant"])
    # контора депо: перегородки — диспетчерская, кладовая, коридор; в каждой комнате своя картина
    k.partition("D", 30, 20, 30, 26, gaps={(30, 23)})
    for x, y in ((26, 21), (28, 21), (27, 25), (29, 25)):
        k.prop("Object14_N", x, y)
    for x, y in ((33, 21), (34, 21), (33, 25), (35, 25), (34, 25)):
        k.prop(["Object25_N", "Object24_N", "Object17_N"][(x + y) % 3], x, y)
    k.prop("Object4_N", 25, 24)
    k.prop("Object22_N", 35, 21)
    # ангар: штабели ящиков коридорами, генератор, поддоны
    for x in (7, 10, 13):
        for y in (21, 24):
            k.prop(["Object25_N", "Object26_N", "Object24_N"][(x + y) % 3], x, y)
    k.prop("Object22_N", 6, 26)
    k.prop("Object23_N", 9, 26)
    k.manhole(20, 22)
    k.manhole(20, 30)
    # ворота двора: огонь, блоки и скорая поперёк дороги — вход под перекрёстным огнём
    k.fire_barrel(18, 19)
    k.fire_barrel(22, 19)
    k.barrier(17, 22, 18, 22, hazard=False)
    k.barrier(22, 22, 23, 22, hazard=False)
    k.car(4, 19, 25, "E")
    # «вагоны» на путях — ряды кузовов с проходами между ними: бег от укрытия к укрытию
    for n, x, y, side in ((12, 9, 5, "E"), (4, 14, 5, "E"), (3, 22, 9, "E"), (9, 28, 9, "E"), (11, 4, 13, "E"), (8, 33, 13, "E")):
        k.car(n, x, y, side)
    k.barrier(11, 8, 13, 8)
    k.barrier(26, 12, 27, 12)
    k.barrier(30, 15, 33, 15, hazard=False)
    k.fire_barrel(6, 17)
    k.fire_barrel(37, 17)
    k.fire_barrel(10, 2, block=False)
    k.fire_barrel(24, 2, block=False)
    # свет: аварийный красный в конторе, холодный в ангаре, семафоры
    for x, y in ((28, 22), (33, 24)):
        k.light(x, y, 260, (255, 60, 50), 0.35, dy=-90)
    for x, y in ((8, 22), (11, 25)):
        k.light(x, y, 240, (120, 220, 170), 0.25, dy=-90)
    for x in (3, 15, 27, 39):
        k.light(x, 5, 150, (90, 255, 110), 0.1, dy=-120)
    for x, y in ((6, 6), (16, 8), (26, 6), (34, 6), (10, 10), (20, 14), (30, 14), (38, 10), (8, 16), (34, 17)):
        k.light(x, y, 210, (255, 190, 110), 0.15, dy=-60)          # тлеющие угли и лампы на путях
    k.light(21, 3, 260, (120, 180, 255), 0.05, dy=-100)             # водонапорная башня — холодный прожектор
    k.night = [104, 106, 132]
    k.grass(1, 1, W - 2, H - 2, 18)
    k.splats(1, 1, W - 2, H - 2, 14)
    for _ri in range(len(k.roofs)):
        k.roof_props(_ri, ["Object4_N", "Object5_N", "Object3_N", "Object6_N", "Object24_N", "Object9_N"], 3 + _ri % 2, seed=k.W)
    _reach = k.reachable()
    k.enemies[:] = [e for e in k.enemies if (e[1], e[2]) in _reach]
    k.check()
    k.save("data/maps/barstow_depot.json", hordes=k.hordes)
    return k


# ================================================================ центр
def build_center():
    W, H = 44, 40
    k = Town(W, H, start=(21, 2), seed=33)
    k.dust(0, 0, W - 1, H - 1)
    k.road_y(20, 22)
    k.road_x(18, 20)
    k.pavers(17, 0, 19, H - 1)
    k.pavers(23, 0, 25, H - 1)
    k.pavers(0, 16, 16, 17)
    k.pavers(26, 16, W - 1, 17)
    k.pavers(0, 21, 16, 22)
    k.pavers(26, 21, W - 1, 22)
    k.portal([(x, 0) for x in (20, 21, 22)], "barstow", (21, 31), "Трасса")

    # отель
    k.building(2, 3, 14, 14, "B", floor="Ground E1_N", doors=[("s", 6, 17)],
               windows=[("s", 2, 22), ("s", 4, 21), ("s", 9, 22), ("s", 11, 21), ("e", 3, 21), ("e", 7, 22)],
               sign="HOTEL")
    k.sign("WallDetail 10", 8, 14, "s")
    k.sign("WallDetail 5", 14, 9, "e")
    k.scatter(["Object17_N", "Object25_N", "Object23_E", "Object14_N"], 3, 4, 13, 13, 7)
    k.box("Object26_N", 3, 3, "сейф портье", {"крышки": 50, "отмычка": 1})
    ghouls(k, 4, 5, 12, 12, 3)

    # магазин MART
    k.building(27, 3, 40, 14, "D", floor="Ground E1_N", doors=[("s", 5, 16)],
               windows=[("s", 2, 22), ("s", 9, 22), ("s", 11, 21)], sign="MART")
    k.sign("WallDetail 11", 33, 14, "s")
    k.scatter(["Object17_N", "Object25_E", "Object19_N", "Object24_N"], 28, 4, 39, 13, 8)
    k.box("Object26_S", 30, 3, "касса MART", {"крышки": 35, "бинт": 1, "самогон": 1})
    ghouls(k, 29, 5, 38, 12, 3)

    # кинотеатр «Мираж»: вход с улицы (восточная стена), неон на южной, за экраном — тайная дверь
    k.building(3, 24, 16, 36, "D", floor="Ground E1_N", doors=[("e", 5, 10)],
               windows=[("s", 3, 21), ("s", 10, 21)], sign="МИРАЖ")
    neon = make_neon_tile("МИРАЖ", "x_neon_mirage")
    k.obj(neon, 7, 36, block=False, k=(16 + 36 + 2.3) - (7 + 36))   # поверх крыши, как вывески набора
    for x in range(6, 14, 2):                      # ряды кресел — скамейки
        for y in (29, 31, 33):
            if k.free(x, y):
                k.obj("Object14_N", x, y)
    k.portal([(4, 25)], "barstow_order", (6, 8), "Тайная дверь",
             requires={"item": "знак Ордена Тайн",
                       "msg": "За экраном — дверь без ручки. На косяке выцарапан глаз в треугольнике. Не открывается."})
    k.box("Object24_N", 15, 35, "будка киномеханика", {"патроны": 6, "химикаты": 1})

    # отель: коридор посередине, номера по сторонам
    k.partition("B", 3, 9, 13, 9, gaps={(5, 9), (11, 9)})
    k.partition("B", 8, 4, 8, 8, gaps={(8, 6)})
    for x, y in ((4, 5), (6, 5), (10, 5), (12, 5), (4, 7), (12, 7)):
        k.prop("Object14_N", x, y)
    for x, y in ((4, 11), (6, 12), (10, 11), (12, 12), (8, 13)):
        k.prop(["Object17_N", "Object25_E", "Object23_E"][(x + y) % 3], x, y)
    # MART: ряды стеллажей, касса, холодильники
    for y in (6, 9):
        for x in range(29, 39):
            if x not in (32, 33):
                k.prop(["Object17_N", "Object25_N", "Object24_N", "Object26_N"][(x + y) % 4], x, y)
    k.prop("Object4_N", 38, 12)
    # руины квартала, светящиеся
    k.building(27, 25, 40, 37, "A", floor="Ground A6_N", doors=[("n", 5, 3)], ruined=True)
    k.scatter(["Object18_N", "Object13_N", "Object12_N"], 28, 26, 39, 36, 14, block=False)
    k.scatter(["Object10_N", "Object11_N", "Object25_N", "Object26_N", "Object24_N", "Object14_N", "Object19_N"], 28, 26, 39, 36, 18)
    k.car(7, 31, 29, "E")
    k.car(1, 35, 33, "N")
    for x, y in ((30, 28), (37, 28), (33, 31), (38, 34), (30, 35)):
        k.light(x, y, 230, (120, 255, 140), 0.5, dy=-30)       # светящаяся гниль в руинах — зелёный отсвет
    k.fire_barrel(29, 31, block=False)
    ghouls(k, 28, 26, 39, 36, 3, glowing=1)

    # улицы: машины, фонари, мусор, гули
    k.car(2, 21, 7, "N")
    k.car(6, 20, 27, "N")
    k.car(11, 6, 18, "E")
    k.car(8, 33, 19, "E")
    for y in range(3, H - 2, 6):
        k.lamp(19, y)
        k.lamp(23, y + 3)
    k.obj("Object20_N", 19, 17)
    for x, y in ((24, 17), (24, 21), (18, 21)):
        if k.free(x, y):
            k.obj("Object27_N", x, y, block=False)
    ghouls(k, 17, 10, 25, 36, 8)
    ghouls(k, 0, 15, W - 1, 22, 6)
    horde(k, (5, 15, 11, 17), (8, 12), 20, "Двери отеля распахиваются — оттуда валит толпа постояльцев. Мёртвых.")
    horde(k, (29, 15, 35, 17), (32, 12), 16, "Витрина «D-MART» лопается — покупатели идут за скидками. На тебя.")
    horde(k, (17, 26, 19, 32), (13, 29), 15, "Сеанс окончен: из «Миража» выходят зрители.")
    horde(k, (29, 22, 35, 24), (32, 28), 15, "Руины оживают — гули лезут из-под обломков!",
          kinds=HORDE + ["rad_mutant"])
    for n, x, y, side in ((5, 18, 12, "N"), (3, 22, 24, "N"), (6, 20, 33, "N"), (10, 6, 22, "E"), (2, 36, 17, "E"), (7, 12, 18, "E")):
        k.car(n, x, y, side)
    k.scatter(["Tree A1_N"], 1, 1, W - 2, H - 2, 6, only_dust=True)
    k.scatter(["Object18_N", "Object13_N", "Object12_N"], 1, 1, W - 2, H - 2, 24, block=False, only_dust=True)
    k.scatter(["Object20_N", "Object28_N", "Object10_S", "Object16_N"], 0, 15, W - 1, 23, 10)
    for cw in ((20, 14, 22, 14), (20, 24, 22, 24), (16, 18, 16, 20), (26, 18, 26, 20)):
        k.crosswalk(*cw)
    for mx, my in ((21, 9), (21, 30), (8, 19), (32, 19), (21, 36)):
        k.manhole(mx, my)
    # баррикада на перекрёстке: кольцо из машин и блоков вокруг уцелевшего «поста» — здесь будет главная драка
    k.car(6, 18, 14, "E")
    k.car(4, 24, 14, "E")
    k.car(12, 24, 23, "E")
    k.barrier(17, 20, 17, 21, hazard=False)
    k.barrier(21, 13, 22, 13)
    k.barrier(21, 24, 22, 24)
    k.fire_barrel(20, 15)
    k.fire_barrel(22, 23)
    k.fire_barrel(18, 24)
    k.fire_barrel(25, 18)
    k.fire_barrel(8, 18)
    k.fire_barrel(36, 19)
    # свет: неон кинотеатра и MART, окна отеля
    k.light(7, 34, 300, (255, 70, 190), 0.12, dy=-90)
    k.light(33, 13, 260, (120, 255, 200), 0.5, dy=-80)
    k.light(8, 13, 260, (255, 210, 130), 0.1, dy=-80)
    k.light(30, 26, 220, (255, 120, 60), 0.4, dy=-60)
    for x, y in ((5, 6), (11, 6), (5, 12), (11, 12)):          # отель: тёплые лампы в номерах
        k.light(x, y, 210, (255, 200, 120), 0.1, dy=-80)
    for x, y in ((30, 5), (36, 7), (31, 11), (36, 11)):        # MART: мёртвые лампы дневного света — мигают
        k.light(x, y, 230, (170, 255, 220), 0.7, dy=-90)
    for x, y in ((6, 28), (12, 28), (6, 33), (12, 33)):        # кинозал: лиловый отсвет экрана
        k.light(x, y, 240, (190, 90, 255), 0.3, dy=-80)
    k.night = [100, 98, 128]
    k.splats(17, 0, 25, H - 1, 22)
    k.splats(0, 18, W - 1, 20, 12)
    k.grass(1, 1, W - 2, H - 2, 16)
    for _ri in range(len(k.roofs)):
        k.roof_props(_ri, ["Object4_N", "Object5_N", "Object3_N", "Object6_N", "Object24_N", "Object9_N"], 3 + _ri % 2, seed=k.W)
    _reach = k.reachable()
    k.enemies[:] = [e for e in k.enemies if (e[1], e[2]) in _reach]     # декорации не должны запирать гулей
    k.check()
    k.save("data/maps/barstow_center.json", hordes=k.hordes)
    return k


# ================================================================ святилище Ордена
def build_order():
    W, H = 14, 12
    k = Town(W, H, start=(6, 8), seed=34)
    k.building(1, 1, 12, 10, "A", floor="Ground C1_N", doors=[("s", 5, 3)], roof="Roof A3", sign="Ω")
    for x, y in ((3, 3), (10, 3), (3, 7), (10, 7)):
        k.obj("Pillar A1_N", x, y)
    k.terminal("Object22_S", 6, 1, "order")
    k.box("Object26_S", 9, 1, "шкатулка Ордена", {"стимулятор": 1, "антирадин": 1, "крышки": 60})
    k.portal([(6, 10)], "barstow_center", (5, 26), "Кинотеатр «Мираж»")
    # за дверью — ничего: святилище под землёй, вокруг тьма; свечи и лиловый отсвет алтаря
    for x, y in ((3, 3), (10, 3), (3, 7), (10, 7)):
        k.light(x, y, 200, (190, 90, 255), 0.35, dy=-90)
    k.light(6, 2, 240, (255, 80, 200), 0.2, dy=-80)
    k.night = [60, 54, 84]
    k.check()
    k.save("data/maps/barstow_order.json", dark=150)
    return k


# ================================================================ база морпехов
def build_base():
    """Логистическая база морской пехоты «Барстоу» (настоящая, в 2077 — склад армейской техники).
    Вход с запада, от депо. Порядок мест — по пути игрока: КПП с мешками → плац → казармы (север)
    и автопарк (юг) → два ангара (восток; во втором — толпа) → командный бункер в углу."""
    W, H = 46, 36
    k = Town(W, H, start=(2, 17), seed=35)
    k.dust(0, 0, W - 1, H - 1)
    k.road_x(16, 18, x1=12)                        # дорога от депо к КПП
    k.portal([(0, y) for y in (16, 17, 18)], "barstow_depot", (40, 16), "Депо")
    k.plaza(13, 6, 44, 28)                         # плац: бетонные плиты
    k.paint_line(14, 14, 33, 14)                   # разметка проезда от КПП и вокруг бункера
    k.paint_line(14, 20, 33, 20)
    k.paint_line(25, 17, 25, 24)
    k.paint_line(33, 14, 33, 20)
    k.bays(16, 25, 29, 25)                         # стоянка бронемашин
    # периметр: ограда с воротами на западе (КПП)
    k.edge_line("Fence A1", [(13, y) for y in range(5, 30) if y not in (16, 17, 18)], "w")
    k.edge_line("Fence A1", [(x, 5) for x in range(13, 45)], "n")
    k.edge_line("Fence A1", [(x, 29) for x in range(13, 45)], "s")
    for y in (14, 20):                             # будки КПП по сторонам ворот
        k.obj("Object10_S", 14, y)
    for y in (15, 19):
        k.obj("Object16_N", 15, y)                 # шлагбаумы-заграждения
    # казармы (север): два корпуса с крышами
    k.building(16, 7, 24, 12, "B", floor="Ground E1_N", doors=[("s", 4, 12)], windows=[("s", 1, 21), ("s", 7, 21)])
    k.scatter(["Object17_N", "Object14_N"], 17, 8, 23, 11, 4)
    k.box("Object17_N", 23, 8, "шкафчик морпеха", {"крышки": 30, "стимулятор": 1})
    k.building(26, 7, 34, 12, "B", floor="Ground E1_N", doors=[("s", 4, 12)], windows=[("s", 1, 21), ("s", 7, 21)])
    k.scatter(["Object17_N", "Object14_N"], 27, 8, 33, 11, 4)
    # автопарк (юг): ряды машин у ограды
    for i, x in enumerate((16, 19, 22, 25, 28)):
        k.car(1 + i % 6, x, 25, "N")
    k.box("Object24_N", 31, 26, "ящик с запчастями", {"крышки": 20, "бинт": 1})
    # ангары (восток): первый — разграблен, во втором — гнездо
    k.building(36, 6, 44, 15, "B", floor="Ground E1_N", doors=[("w", 4, 3)], ruined=True)   # у стен C нет проломов
    k.scatter(["Object25_N", "Object26_N", "Object24_N"], 37, 7, 43, 14, 5)
    k.building(36, 19, 44, 28, "D", floor="Ground E1_N", doors=[("w", 4, 3)], sign="АНГАР 2")
    k.scatter(["Object25_E", "Object26_E"], 38, 20, 43, 27, 4)
    # командный бункер: маленький, бетонный, в центре плаца у флагштока
    k.building(26, 18, 32, 23, "A", floor="Ground C1_N", doors=[("s", 3, 3)], sign="КОМАНДОВАНИЕ")
    k.terminal("Object22_S", 28, 18, "barstow_base")
    k.box("Object26_S", 31, 19, "сейф командира", {"крышки": 120, "стимулятор": 2, "жетон сержанта Холта": 1})
    k.obj("StreetLamp 2_N", 24, 16)                # флагшток
    for x, y in ((14, 8), (14, 27), (35, 17)):
        k.lamp(x, y)
    k.manhole(8, 17)
    k.manhole(30, 17)
    # КПП и плац: пулемётные гнёзда из блоков и ящиков, огонь, бронемашины
    k.fire_barrel(14, 16, block=False)
    k.fire_barrel(14, 18, block=False)
    k.barrier(17, 15, 18, 15, hazard=False)
    k.barrier(20, 14, 21, 14, hazard=False)
    k.barrier(17, 19, 18, 19, hazard=False)
    k.barrier(20, 20, 21, 20, hazard=False)
    k.barrier(23, 13, 23, 14)
    k.barrier(22, 17, 22, 18)
    k.barrier(23, 21, 23, 22)
    k.prop("Object2_N", 19, 17)
    k.prop("Object2_E", 21, 17)
    k.car(4, 20, 20, "E")
    k.car(4, 14, 22, "E")
    k.car(12, 34, 23, "E")
    for x, y in ((24, 15), (24, 20), (33, 16), (34, 22)):
        k.prop("Object25_N", x, y)
        k.prop("Object26_N", x + 1, y)
    k.fire_barrel(25, 26)
    k.fire_barrel(34, 14)
    # свет: бункер — холодный экран, ангар с гнездом — тревожный красный, казармы — тусклый жёлтый
    k.light(29, 21, 280, (130, 240, 255), 0.15, dy=-80)
    for x, y in ((39, 22), (42, 25), (41, 21)):
        k.light(x, y, 260, (255, 50, 40), 0.4, dy=-90)
    for x, y in ((19, 9), (22, 10), (29, 9), (32, 10)):
        k.light(x, y, 200, (255, 215, 130), 0.1, dy=-80)
    k.light(40, 10, 220, (255, 140, 60), 0.5, dy=-60)
    k.night = [98, 100, 120]
    ghouls(k, 15, 6, 34, 28, 14, glowing=2)
    ghouls(k, 37, 7, 43, 14, 4)
    horde(k, (34, 18, 35, 26), (40, 23), 20, "Ворота второго ангара сорваны изнутри — гарнизон базы всё ещё на посту.",
          kinds=HORDE + ["rad_mutant"])
    horde(k, (16, 13, 24, 15), (20, 11), 12, "Из казармы, на ходу застёгивая истлевшую форму, выбегает подъём по тревоге.")
    k.splats(13, 6, 33, 28, 12)
    k.grass(1, 1, W - 2, H - 2, 14)
    for _ri in range(len(k.roofs)):
        k.roof_props(_ri, ["Object4_N", "Object5_N", "Object3_N", "Object6_N", "Object24_N", "Object9_N"], 3 + _ri % 2, seed=k.W)
    _reach = k.reachable()
    k.enemies[:] = [e for e in k.enemies if (e[1], e[2]) in _reach]
    k.check()
    k.save("data/maps/barstow_base.json", hordes=k.hordes)
    return k


if __name__ == "__main__":
    for name, fn in (("трасса", build_road), ("депо", build_depot), ("центр", build_center), ("святилище", build_order),
                     ("база морпехов", build_base)):
        m = fn()
        print(f"Барстоу, {name}: {m.W}×{m.H}, объектов {len(m.objs)}, контейнеров {len(m.containers)}, "
              f"врагов {len(m.enemies)}, NPC {len(m.npcs)}")

    path = "data/locations.json"
    L = json.load(open(path, encoding="utf-8"))
    L.pop("town_iso", None)
    L["barstow"] = {"name": "Барстоу", "map": "data/maps/barstow.json", "world_pos": [1450, 1150], "known": False,
                    "music": "hub", "action": True}
    L["barstow_depot"] = {"name": "Барстоу: депо", "map": "data/maps/barstow_depot.json", "known": False,
                          "clear_flag": "barstow_depot_cleared", "music": "junktown", "action": True}
    L["barstow_center"] = {"name": "Барстоу: центр", "map": "data/maps/barstow_center.json", "known": False,
                           "clear_flag": "barstow_center_cleared", "music": "reno", "action": True}
    L["barstow_base"] = {"name": "Барстоу: база морпехов", "map": "data/maps/barstow_base.json", "known": False,
                         "clear_flag": "barstow_base_cleared", "music": "raiders", "action": True}
    L["barstow_order"] = {"name": "Святилище Ордена Тайн", "map": "data/maps/barstow_order.json", "known": False,
                          "music": "vats"}
    json.dump(L, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    if os.path.isfile("data/maps/town_iso.json"):
        os.remove("data/maps/town_iso.json")   # пробный кусок изометрии заменён Барстоу
