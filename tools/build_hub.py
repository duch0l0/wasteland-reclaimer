"""
Узел — торговая столица у оазиса (Fallout 1, за сорок лет до прихода Выходца из Убежища).
Начало второго акта. Сценарий — docs/story.md, раздел 10.

  hub          «Узел: Оазис» (78×58): площадь вокруг оазиса с пальмами, базар (прилавки с едой,
               специями, тканями, оружием), двор Красного каравана (повозки, коновязь), башня водной
               артели Долорес Веги, бар «Каирский сокол», пост Узловой стражи, шатёр «Детей
               Единства» с бесплатной водой. Выходы: запад и восток — пустошь, юг — Старый город.
  hub_old      «Узел: Старый город» (64×44): трущобы из лачуг и палаток, костры, свалка, притон
               молодого Шаффла, вход в старый акведук.
  hub_falcon   бар «Каирский сокол» (интерьер): стойка, столы, сцена, задняя комната.
  hub_water    водная артель Долорес Веги (интерьер): контора, зал с бочками, покои Долорес.
  hub_tunnels  старый акведук под Узлом: каналы, откуда берётся вода оазиса; крысолюды и чужие следы.

Наборы: desert-bazaar (bazaar), desert-town (destown), desert-natural (desnat), wild-west (west),
wasteland-port (wport), nuclear-bunker (nbunk).
Запуск из папки game_project:  .venv/bin/python tools/build_hub.py
"""
import json

from citykit import City, CityMap
from vaultkit import Lamps
from src import props as P_

city = City("hub", "Узел")
LM = Lamps(city)


def P(name, img, **kw):
    city.prop(name, img, **kw)
    return name


def cells(page, pts):
    return [f"pk:{page}/{x},{y},1,1" for x, y in pts]


# ------------------------------------------------------------ объекты
STALL_BREAD = P("hb_stall_bread", "pk:bazaar/bazaar_2_002", foot=[2, 1], sight=True)
STALL_VEG = P("hb_stall_veg", "pk:bazaar/bazaar_2_003", foot=[2, 1], sight=True)
STALL_FRUIT = P("hb_stall_fruit", "pk:bazaar/bazaar_2_004", foot=[2, 1], sight=True)
STALL_MEAT = P("hb_stall_meat", "pk:bazaar/bazaar_2_005", foot=[2, 1], sight=True)
STALL_CHEESE = P("hb_stall_cheese", "pk:bazaar/bazaar_2_014", foot=[2, 1], sight=True)
SPICES = P("hb_spices", "pk:bazaar/bazaar_2_006", foot=[2, 1])
SPICES_B = P("hb_spices_b", "pk:bazaar/bazaar_2_007", foot=[2, 1])
CLOTH_RACK = P("hb_cloth", "pk:bazaar/bazaar_2_035", foot=[2, 1], sight=True)
SCARVES = P("hb_scarves", "pk:bazaar/bazaar_2_036", foot=[2, 1], sight=True)
SWORDS = P("hb_blades", "pk:bazaar/bazaar_2_015", foot=[2, 1], sight=True)
SHIELDS = P("hb_shields", "pk:bazaar/bazaar_2_016", foot=[2, 1], sight=True)
ARMOR = P("hb_armor_stall", "pk:bazaar/bazaar_2_017", foot=[2, 1], sight=True)
HB_PIPE = P("hb_pipe", "hb_pipe", foot=[1, 1], block=False, layer="floor")
JARS = P("hb_jars", "pk:bazaar/bazaar_2_048", foot=[1, 1], search="shelf", title="кувшины")
POTS = P("hb_pots", "pk:bazaar/bazaar_2_049", foot=[2, 1])
CART = P("hb_cart", "pk:bazaar/bazaar_1_023", foot=[2, 1], sight=True)
CART_B = P("hb_cart_b", "pk:bazaar/bazaar_1_029", foot=[2, 1], sight=True)
TENT_RED = P("hb_tent_red", "pk:bazaar/bazaar_1_003", foot=[2, 2], sight=True)
TENT_W = P("hb_tent_white", "pk:bazaar/bazaar_1_004", foot=[2, 2], sight=True)
TENT_G = P("hb_tent_green", "pk:bazaar/bazaar_1_014", foot=[2, 2], sight=True)
TENT_Y = P("hb_tent_yellow", "pk:bazaar/bazaar_1_007", foot=[2, 2], sight=True)
CARPET_STALL = P("hb_carpet_stall", "pk:bazaar/bazaar_1_017", foot=[4, 2], sight=True)
RUG = P("hb_rug", "pk:bazaar/bazaar_1_089", block=False, layer="floor")
RUG_B = P("hb_rug_b", "pk:bazaar/bazaar_1_103", block=False, layer="floor")
SCALES = P("hb_scales", "pk:bazaar/bazaar_1_022", foot=[2, 1])
CRATE = P("hb_crate", "pk:bazaar/bazaar_3_000", search="crate", title="ящик")
BARREL = P("hb_barrel", "pk:desnat/desnat_3_014", search="junk", title="бочка")
WATER_BARREL = P("hb_water_barrel", "pk:desnat/desnat_3_037")
PALM_POT = P("hb_palm_pot", "pk:bazaar/bazaar_3_206")
LANTERN = P("hb_lantern", "pk:bazaar/bazaar_2_088", block=False,
            light={"r": 120, "color": [255, 180, 90], "at": [0.5, 0.4], "flicker": 0.3})
PALMS = [P(f"hb_palm{i}", f"pk:desnat/desnat_4_{n:03d}", foot=[1, 1]) for i, n in enumerate((49, 50, 51, 52))]
WELL = P("hb_well", "pk:desnat/desnat_3_026", foot=[2, 1])
OASIS = "pk:destown/p5/8,5,8,11"
TENT_SHABBY = P("hb_tent_shabby", "pk:destown/destown_3_015", foot=[2, 2], sight=True)
TENT_LOW = P("hb_tent_low", "pk:destown/destown_3_018", foot=[2, 1])
FIRE = P("hb_fire", "pk:destown/destown_3_034", block=False, layer="floor")
JUNK = P("hb_junk", "pk:wport/wport_3_013", foot=[2, 1], search="junk", title="куча хлама")
TIRES = P("hb_tires", "pk:wport/wport_1_013", foot=[2, 1])
BAR_COUNTER = P("hb_bar", "pk:west/west_2_108", foot=[4, 1])
SHELF_BOTTLES = P("hb_bottle_shelf", "pk:west/west_2_110", sight=True, search="shelf", title="полка с бутылками")
TABLE = P("hb_table", "pk:west/west_2_000", foot=[2, 1])
POKER = P("hb_poker", "pk:west/west_2_020", foot=[2, 1])
CHAIR = P("hb_chair", "pk:west/west_2_001")
PIANO = P("hb_piano", "pk:west/west_2_012", foot=[2, 1])
BED = P("hb_bed", "pk:west/west_2_005", foot=[2, 2])
DESK = P("hb_desk", "pk:west/west_2_000", foot=[2, 1])
SAFE = P("hb_safe", "pk:west/west_2_105", search="military", title="сейф")
BOOKS = P("hb_bookcase", "pk:west/west_2_116", sight=True, search="shelf", title="шкаф с бумагами")
CLOCK = P("hb_clock", "pk:west/west_2_019", sight=True)
TANKS = P("hb_tanks", "pk:nbunk/nbunk_2_021", sight=True)
PUMP = P("hb_pump", "pk:nbunk/nbunk_2_028")

# глинобитные кварталы (desert-town): дома в рост героя, дворовые стенки, шатры, кувшины, костёр
# дома кварталов (заход 2): разные по размеру и виду, с дверью — не «красные коробки»
H_HOUSE_RED = P("hb_house_red", "pk:destown/destown_3_000", foot=[3, 2], sight=True)
H_HOUSE_RED_B = P("hb_house_red_b", "pk:destown/destown_3_002", foot=[3, 2], sight=True)
H_HOUSE_YELLOW = P("hb_house_yellow", "pk:destown/destown_3_003", foot=[4, 2], sight=True)
H_HOUSE_SMALL = P("hb_house_small", "pk:destown/destown_3_012", foot=[2, 2], sight=True)
H_HOUSE_AWNING = P("hb_house_awning", "pk:destown/destown_3_014", foot=[4, 2], sight=True)
ADOBE = [P("hb_adobe_red", "pk:destown/p3/0,0,3,3", foot=[4, 2], sight=True, scale=1.0),
         P("hb_adobe_red_b", "pk:destown/p3/4,0,3,3", foot=[4, 2], sight=True, scale=1.0),
         P("hb_adobe_red_c", "pk:destown/p3/0,4,3,3", foot=[4, 2], sight=True, scale=1.0)]
ADOBE_SAND = [P("hb_adobe_sand", "pk:destown/p3/8,0,4,3", foot=[5, 2], sight=True, scale=1.0),
              P("hb_adobe_sand_b", "pk:destown/p3/4,3,4,4", foot=[5, 2], sight=True, scale=1.0)]
BIG_TENT = P("hb_big_tent", "pk:destown/p3/12,0,4,3", foot=[4, 2], sight=True)
AWNING = P("hb_awning", "pk:destown/p3/8,4,4,2", foot=[4, 1], sight=True)
YARD_WALL = [P(f"hb_yard_wall{i}", f"pk:destown/p3/{x},8,1,1") for i, x in enumerate((6, 7, 9, 10))]
JUGS = [P(f"hb_jug{i}", f"pk:destown/p3/{x},{y},1,1", block=True) for i, (x, y) in
        enumerate(((3, 5), (3, 6), (7, 6), (4, 7), (2, 10), (3, 12)))]
POT_CACTUS = [P("hb_pot_cactus", "pk:destown/p3/3,0,1,2", foot=[1, 1]),
              P("hb_pot_cactus_b", "pk:destown/p3/0,7,1,1"),
              P("hb_pot_cactus_c", "pk:destown/p3/2,7,1,1")]
HIDE = P("hb_hide", "pk:destown/p3/10,6,1,1", block=False, layer="floor")
SMALL_WELL = P("hb_small_well", "pk:destown/p3/8,9,1,1", foot=[1, 1], keybg=True)
HB_TROUGH = P("hb_trough", "pk:west/p1/12,3,2,1", foot=[2, 1])              # колода-поилка
HERB = P("hb_herb", "pk:wfarm/p1/0,8,2,2", foot=[2, 1], keybg=True)         # грядка с зеленью
P("hb_armor_rack", "pk:bazaar/bazaar_2_017", foot=[2, 1], sight=True)   # старое имя стойки брони
FIREPIT = P("hb_firepit", "pk:destown/p3/11,12,1,1", foot=[1, 1],
             light={"r": 130, "color": [255, 150, 70], "at": [0.5, 0.5], "flicker": 0.35})
# имя hb_firepit оставлено нарочно: его берёт карта Зайзикса (data/props/*.json читаются все вместе)
BUCKET = "bucket"                                                          # ведро из набора (не с человека)
SACK = "sack"                                                              # мешок

SAND = ["pk:desnat/p1/0,0,1,1", "pk:desnat/p1/1,0,1,1", "pk:desnat/p1/0,1,1,1"]   # песок под цвет пустыни вокруг
GRAVEL = ["noise:pk:destown/p2/4,0,1,1"]
CRACK = ["noise:pk:destown/p2/8,0,1,1"]           # утоптанная глина — без сетки трещин
PLAZA = ["pk:bazaar/bazaar_f1_27"]
COBBLE = ["pk:bazaar/bazaar_f1_26"]
PLANK = ["pk:bazaar/bazaar_f1_21"]
STONE_IN = ["pk:bazaar/bazaar_f1_19"]
METAL = cells("nbunk/p2", [(4, 8), (5, 9), (6, 10), (4, 10)])
WATER = cells("mport/p1", [(8, 4), (9, 4), (10, 4), (11, 4)])


# ================================================================ Оазис (улица Узла), заход 2
# Первый проход автор не принял: «карта читается как схема». Причина — грунт: почти каждая зона была
# закрашенным прямоугольником утоптанной земли с линейными краями, а кварталы — сеткой одинаковых домов.
# Теперь земля города — песок; утоптанное — только там, где правда ходят: узкие тропы с гуляющим краем
# и мягкие пятна `dirt_patch` (у крылец, колодцев, костров, ворот). Зону задают забор, стенка, навес,
# вещи и люди, а не цвет пола. Крупные прямоугольники пола остались только у караванной дороги
# (это тракт) и мощёной площади, и у них неровная кромка.
W, H = 122, 90
hb = CityMap(city, "hub", "Узел: Оазис", W, H, start=(4, 41), seed=101, music="hub", world_pos=(1020, 1235))
hb.floor_code("s", *SAND)
hb.floor_code("g", *GRAVEL)
hb.floor_code("p", *PLAZA)
hb.paint("s", 0, 0, W - 1, H - 1)

import os as _os
import math as _m


def _pwhy(name, x, y):
    foot = hb.footprint(name, x, y)
    why = []
    if any(c in hb.blocked for c in foot):
        who = {str(c): next((p[0] for p in hb.props if c in hb.footprint(p[0], p[1], p[2])), "вода/стена")
               for c in foot if c in hb.blocked}
        why.append("блок: " + str(who))
    if any(c in hb.soft_obj for c in foot):
        why.append("мягкий предмет: " + str([c for c in foot if c in hb.soft_obj]))
    if any(c in hb.reserved for c in foot):
        why.append("резерв")
    h = hb.hides(name, x, y)
    if h:
        why.append(f"заслоняет {h[0]} ({h[1]}, {h[2]})")
    if not why:
        why.append("put отказал: перекрыл бы проход")
    why.append("земля: " + "".join(hb.ground[b][a] for a, b in foot))
    return f"«{name}» не встал в ({x}, {y}): " + "; ".join(why)


def place(name, x, y, **kw):
    """Строгая расстановка: не встал — ошибка с причиной (HUB_SOFT=1 собирает отказы списком)."""
    snap = (len(hb.props), len(hb.containers), set(hb.blocked), set(hb.soft_obj), set(hb.reserved))
    try:
        ok = hb.put(name, x, y, **kw)
    except AssertionError:
        ok = False
    if ok and hb.props and hb.props[-1][1:3] == [x, y]:
        return True
    why = _pwhy(name, x, y)
    del hb.props[snap[0]:], hb.containers[snap[1]:]
    hb.blocked, hb.soft_obj, hb.reserved = snap[2], snap[3], snap[4]
    hb._reach = None
    if _os.environ.get("HUB_SOFT") == "1":
        place.fails.append(why)
        print("  ОТКАЗ:", why)
        return False
    raise AssertionError(why)


place.fails = []


def pbox(name, x, y, title, loot, **kw):
    snap = (len(hb.props), len(hb.containers), set(hb.blocked), set(hb.soft_obj), set(hb.reserved))
    try:
        hb.box(name, x, y, title, loot, **kw)
        ok = hb.props[-1][1:3] == [x, y]
    except AssertionError:
        ok = False
    if ok:
        return True
    why = _pwhy(name, x, y)
    del hb.props[snap[0]:], hb.containers[snap[1]:]
    hb.blocked, hb.soft_obj, hb.reserved = snap[2], snap[3], snap[4]
    hb._reach = None
    if _os.environ.get("HUB_SOFT") == "1":
        place.fails.append(why)
        print("  ОТКАЗ:", why)
        return False
    raise AssertionError(why)


def npc(nid, x, y):
    assert (x, y) not in hb.blocked, f"NPC {nid} в ({x}, {y}) — клетка занята"
    hb.npcs.append([nid, x, y])
    hb.reserve(x, y, x, y)


def flat(name, x, y, dx=0, dy=0):
    """Плоское на земле (пятно земли, ил, колея, гильза): не блокирует, порядок — по клетке."""
    hb.props.append([name, x, y, dx, dy])


def facade(name, x, y, dx=0, dy=-70):
    assert (x, y - 1) in hb.blocked, f"«{name}» в ({x}, {y}): за ней нет стены"
    assert (x, y) not in hb.blocked, f"«{name}» в ({x}, {y}): на клетке перед стеной стоит предмет"
    hb.props.append([name, x, y, dx, dy, 0, "facade"])
    hb._reach = None


def trail(pts):
    """Тропа — цепочка мягких пятен утоптанной земли с гуляющим краем: ни плит, ни ступенек."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0)) or 1
        for i in range(n + 1):
            xi = int(round(x0 + (x1 - x0) * i / n))
            yi = int(round(y0 + (y1 - y0) * i / n))
            off = int(round(1.4 * _m.sin(xi * 0.6 + yi * 1.1)))
            if abs(x1 - x0) >= abs(y1 - y0):
                yi += off
            else:
                xi += off
            flat("hb_worn" if (xi + yi) % 3 else "hb_worn_b", xi, yi,
                 ((xi * 7) % 21) - 10, ((yi * 5) % 19) - 9)


def wear(pts, step=2, spread=2):
    """Утоптанное мягким пятном dirt_patch вдоль точек: у крылец, колодцев, ворот, костров."""
    for i, (x, y) in enumerate(pts):
        if i % step:
            continue
        dx = ((x * 31 + y * 17) % (2 * spread + 1)) - spread
        dy = ((x * 13 + y * 29) % (2 * spread + 1)) - spread
        flat("hb_worn" if (x + y) % 2 else "hb_worn_b", x, y, int(dx * 9), int(dy * 7))


def fence_row(x0, x1, y, gaps=(), kind=None):
    """Забор по строке: звенья по две клетки вплотную, на нечётном хвосте — столб. Калитка — gap-клетки."""
    kind = kind or ("fence_picket", "fence_picket2")
    x = x0
    while x <= x1:
        if x in gaps:
            x += 1
            continue
        if x + 1 <= x1 and (x + 1) not in gaps:
            hb.maybe(kind[(x + y) % len(kind)], x, y)
            x += 2
        else:
            hb.maybe("post_fence_a", x, y)
            x += 1


def fence_col(x, y0, y1, gaps=(), kind=None):
    """Забор вдоль севера—юга: столб через два звена, звено — жердь."""
    kind = kind or ("x_fs_wood",)
    for y in range(y0, y1 + 1):
        if y in gaps:
            continue
        hb.maybe("x_fs_wood_post" if (y - y0) % 3 == 0 else kind[(x + y) % len(kind)], x, y)


# ------------------------------------------------------------ дорога и площадь
def band_h(y0, y1, x0, x1):
    """Горизонтальный тракт с гуляющей обочиной: кромка уходит на клетку, а не по линейке."""
    for x in range(x0, x1 + 1):
        top = y0 + (1 if (x * 7) % 13 == 0 else 0)
        bot = y1 - (1 if (x * 11) % 17 == 0 else 0)
        hb.paint("g", x, top, x, bot)


def band_v(x0, x1, y0, y1):
    for y in range(y0, y1 + 1):
        left = x0 + (1 if (y * 5) % 7 == 0 else 0)
        right = x1 - (1 if (y * 13) % 8 == 0 else 0)
        hb.paint("g", left, y, right, y)


hb.exits = [(0, y) for y in range(44, 49)] + [(W - 1, y) for y in range(44, 49)]
band_h(44, 48, 0, W - 1)                                   # караванный тракт: прямой, обочина гуляет
band_v(57, 61, 49, H - 1)                                  # на юг — к Старому городу
hb.paint_ragged("p", 33, 14, 85, 41, depth=5)              # площадь у оазиса: край рваный
hb.reserve(0, 44, W - 1, 48)
hb.reserve(57, 49, 61, H - 1)
hb.portal([(x, H - 1) for x in (58, 59, 60)], "hub_old", (32, 1), "Старый город")

# ------------------------------------------------------------ тропы вместо улиц-линеек
trail([(1, 45), (8, 45), (14, 43), (20, 40), (26, 37), (31, 34), (34, 33)])       # въезд → площадь
trail([(36, 40), (32, 43), (29, 47), (28, 50), (27, 53)])                         # площадь → стан культа
trail([(80, 41), (80, 44), (81, 48), (83, 51), (86, 53)])                         # площадь → двор каравана
trail([(58, 42), (58, 46), (59, 50)])                                             # площадь → южный тракт
trail([(41, 45), (50, 45), (56, 46)])                                             # обочина у дороги
trail([(30, 20), (26, 15), (20, 13), (12, 14), (5, 16)])                          # западный переулок
trail([(30, 28), (24, 26), (16, 27), (8, 28)])                                    # второй переулок
trail([(92, 15), (100, 14), (108, 16), (116, 15)])                                # восточный переулок
trail([(92, 27), (100, 28), (110, 27), (118, 25)])
trail([(60, 62), (56, 63), (50, 64)])                                             # к южным домам
trail([(64, 60), (70, 58), (76, 56)])                                             # к домам у каравана
trail([(46, 80), (36, 82), (26, 81), (20, 79), (16, 77)])                          # к кладбищу
trail([(62, 76), (66, 79), (70, 81)])                                             # к загону
trail([(76, 52), (86, 51), (96, 50)])                                             # вдоль двора каравана

# ящик сборщика пошлин создаём первым: он в центре карты (тест интерфейса берёт первый контейнер)
pbox(CRATE, 50, 36, "ящик сборщика", {"крышки": 45}, owner="decker")

# ------------------------------------------------------------ западный въезд: щит, досмотр, колеи
place("hb_sign_hub", 3, 51)
place("lamp_post", 2, 42)
place("x_sandbags", 5, 42)
place("counter", 8, 43)
place("crate_open", 11, 42)
place(WATER_BARREL, 14, 42)
npc("hub_guard_b", 14, 43)                          # второй стражник — у стола досмотра, рядом с постом
for _x, _y in ((7, 45), (9, 46), (12, 45)):
    flat("x_vd_caps", _x, _y)
for _x in (10, 18, 26, 40, 52, 64, 76, 88, 100, 110):
    flat("x_vd_ruts_h", _x, 45 + (_x // 10) % 3, 0, 4)
wear([(3, 43), (8, 43), (13, 43), (2, 47), (10, 49), (18, 50), (26, 50)])
place("r_car_wreck", 3, 38)
place("pile_tires", 2, 35)

# проулок между артелью и «Соколом»: задворки, где ждут люди Шаффла
place("counter", 57, 8)
place("stool_1", 57, 9)
place("crate", 59, 8)
place("crate_b", 60, 8)
place("sack", 61, 9)
flat("hb_mark", 58, 6)
flat("hb_mark", 62, 11)
place("pile_bottles", 58, 4)
place("dead_tree", 62, 3)
place("x_fire_barrel", 55, 2)
place("r_shack", 54, 11)
wear([(57, 9), (59, 9), (61, 8)])

# обочины тракта: возницы, что встали у дороги, и торговля с телег
place("nd_stagecoach", 24, 50)
place("w_barrels", 34, 51)
place("crate", 33, 50)
place("counter", 88, 50)
place("sack", 87, 51)
place("x_cart", 69, 50)
place("w_hay", 69, 51)
wear([(24, 49), (30, 50), (66, 49), (88, 49)], step=1)

# восточный край: остовы, шины, палатка паломников
place("r_car_wreck", 116, 22)
place("pile_tires", 118, 27)
place("r_dry_bush", 117, 31)

# ------------------------------------------------------------ оазис: вода, берег, ил, рейка
hb.floor_code("~", *["pk:mport/p1/8,4,1,1", "pk:mport/p1/9,4,1,1", "pk:mport/p1/10,4,1,1", "pk:mport/p1/11,4,1,1"])
hb.water_codes = tuple(set(getattr(hb, "water_codes", ())) | {"~"})
_rr = __import__("random").Random(19)
_k = [_rr.uniform(0, 6.3) for _ in range(3)]
POND = (59, 28, 7.0, 5.0)
for _y in range(20, 37):
    for _x in range(48, 71):
        _a = _m.atan2((_y - POND[1]) / POND[3], (_x - POND[0]) / POND[2])
        _wob = 1 + 0.10 * _m.sin(2 * _a + _k[0]) + 0.07 * _m.sin(3 * _a + _k[1]) + 0.04 * _m.sin(5 * _a + _k[2])
        if ((_x - POND[0]) / POND[2]) ** 2 + ((_y - POND[1]) / POND[3]) ** 2 <= _wob ** 2:
            hb.ground[_y][_x] = "~"
            hb.blocked.add((_x, _y))

# песчаный берег и полоса сухой глины: вода стоит ниже прежней кромки, между водой и старой отметкой —
# треснувший ил, по внешнему краю — сухие камни (главная улика сюжета)
from collections import deque as _dq
_dist, _q = {}, _dq()
for _y in range(H):
    for _x in range(W):
        if hb.ground[_y][_x] == "~":
            _dist[(_x, _y)] = 0
            _q.append((_x, _y))
while _q:
    _cx, _cy = _q.popleft()
    for _dx, _dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        _n = (_cx + _dx, _cy + _dy)
        if _n in _dist or not (0 <= _n[0] < W and 0 <= _n[1] < H):
            continue
        _dist[_n] = _dist[(_cx, _cy)] + 1
        _q.append(_n)
for (_x, _y), _d in sorted(_dist.items()):
    if _d == 1 and hb.ground[_y][_x] == "p":
        hb.ground[_y][_x] = "s"                            # берег — песок, а не плита
def _silt_w(x, y):
    """Докуда доходил ил: полоса гуляет от одной до трёх клеток — вода уходила неровно."""
    a = _m.atan2(y - POND[1], x - POND[0])
    return 2 + int(max(0.0, 1.2 + 1.1 * _m.sin(3 * a + 0.7) + 0.6 * _m.sin(7 * a + 2.1)))


SILT = {c for c, d in _dist.items() if 2 <= d <= _silt_w(*c)}
for _x, _y in sorted(SILT):                                 # мягкие пятна внахлёст: край рваный, без ступенек
    flat("hb_silt" if (_x * 3 + _y) % 2 else "hb_silt_b", _x, _y,
         ((_x * 7 + _y * 3) % 11) - 5, 24 + ((_x * 5 + _y * 11) % 9) - 4)
for (_x, _y), _d in sorted(_dist.items()):
    if _d == _silt_w(_x, _y) + 1 and hb.ground[_y][_x] == "p":
        hb.ground[_y][_x] = "s"                             # за полосой — снова песок старого берега
place("hb_gauge", 63, 23)                                  # рейка у самой воды: видно, на сколько ушла
for _x, _y in ((55, 21), (62, 21), (66, 25), (50, 25), (53, 34), (65, 34), (57, 35)):
    place(PALMS[(_x + _y) % 4], _x, _y)
place(JARS, 47, 23)
place(BUCKET, 54, 25)
for _i, ((_x, _y), _d) in enumerate(sorted(_dist.items())):
    if _d == _silt_w(_x, _y) + 1 and _i % 3 == 0 and not (50 <= _x <= 60 and 34 <= _y <= 39):
        hb.maybe("rock", _x, _y)

hb._reach = None

# ------------------------------------------------------------ артель: башня, трубы, выдача, очередь
def floor_in(x0, y0, w, h, code="c"):
    """Пол внутри здания: клетки под крышей — не уличный грунт."""
    for _y in range(y0 + 1, y0 + h - 1):
        for _x in range(x0 + 1, x0 + w - 1):
            if 0 <= _x < W and 0 <= _y < H:
                hb.ground[_y][_x] = code


hb.building(40, 3, 14, 11, "concrete", south=(6,), sign="ВОДА · АРТЕЛЬ")   # каменная: вода — не дерево
floor_in(40, 3, 14, 11)          # контора артели
hb.portal([(46, 13), (47, 13)], "hub_water", (15, 21), "Водная артель Веги")
place("nd_steps", 46, 14)
place("hb_sign_water", 48, 14)
facade("nd_wall_lamp", 45, 14)
place("r_water_tower_b", 38, 12)                            # водонапорный бак вплотную к стене артели
place(HB_PIPE, 38, 13)                                      # труба от бака — к окну выдачи, без разрывов
place(HB_PIPE, 38, 14)
place(HB_PIPE, 39, 14)
place("w_pump", 39, 15)                                     # кран у стола выдачи
place("counter", 40, 15)                                    # окно выдачи
npc("water_clerk", 40, 14)
place(SCALES, 43, 15)                                       # весы и мерки у выдачи
for _x in (35, 39, 43):                             # очередь: ведро, кувшин, ведро — в линию
    place(BUCKET, _x, 17)
for _i, _x in enumerate((37, 41, 45)):
    place(JUGS[_i], _x, 16)                                   # один кувшин на человека, а не склад
for _x in (36, 40, 44):
    place("x_fs_wood_post", _x, 18)                         # верёвочное ограждение очереди
npc("dolores", 42, 14)
place("hb_board_water", 47, 16)
place(LANTERN, 49, 18)
place(WATER_BARREL, 52, 14)
wear([(36, 16), (39, 17), (42, 16), (45, 16), (37, 15), (44, 15)])

# внутри артели: баки, запас воды, стол учёта

# ------------------------------------------------------------ «Сокол»
hb.building(66, 4, 14, 10, "planks", south=(6,), sign="МАЛЬТИЙСКИЙ СОКОЛ")
floor_in(66, 4, 14, 10)
hb.portal([(72, 13), (73, 13)], "hub_falcon", (13, 19), "Бар «Каирский сокол»")
place("nd_steps", 72, 14)
place("hb_sign_falcon", 74, 14)
facade("nd_wall_lamp", 71, 14)
place("w_hitch", 68, 16)
place("bench_7", 78, 15)
place(WATER_BARREL, 79, 14)
wear([(70, 16), (73, 16), (76, 16)])

# внутри «Сокола»: стойка, полки, пианино, столы

# ------------------------------------------------------------ базар: плотные ряды, проходы в две клетки
FOOD_A = ((STALL_BREAD, 35), (STALL_VEG, 38), (STALL_FRUIT, 41), (STALL_MEAT, 44))
FOOD_B = ((STALL_CHEESE, 35), (SPICES, 38), (SPICES_B, 41), (POTS, 44))
CRAFT_A = ((CLOTH_RACK, 70), (SCARVES, 73), (ARMOR, 76), (CLOTH_RACK, 79))
CRAFT_B = ((SWORDS, 70), (SHIELDS, 73), (CARPET_STALL, 79))
for _name, _x in FOOD_A:
    place(_name, _x, 20)
for _name, _x in FOOD_B:
    place(_name, _x, 25)
for _name, _x in CRAFT_A:
    place(_name, _x, 20)
for _name, _x in CRAFT_B:
    place(_name, _x, 25)
# товар за прилавками и тара между ними: ряд читается как ряд, проход остаётся проходом
for _x in (34, 37, 40, 43, 46):
    hb.maybe("crate" if _x % 3 else "crate_b", _x, 19)
for _x in (34, 37, 40, 43, 46):
    hb.maybe("barrel_wood" if _x % 2 else "hb_jug1", _x, 26)
for _x in (69, 72, 75, 78):
    hb.maybe("crate_b" if _x % 2 else "crate", _x, 19)
place(SCALES, 48, 22)
place(CART, 47, 29)
place(CART_B, 81, 22)
place(RUG, 78, 27)
place(RUG_B, 80, 28)
place("hb_jug2", 49, 26)
npc("spice_seller", 39, 24)                                 # торговец пряностями за прилавком
npc("arms_seller", 74, 24)
wear([(36, 21), (39, 21), (42, 21), (45, 21), (36, 26), (39, 26), (42, 26),
      (71, 21), (74, 21), (77, 21), (71, 26), (74, 26)])
place("bench_7", 66, 27)
place("hb_pot_cactus", 33, 21)
place("hb_palm_pot", 84, 16)

# ------------------------------------------------------------ огород у воды: грядки за плетнём
place("fence_picket", 34, 28)
place("fence_picket", 36, 28)
place("x_fs_wood_post", 38, 28)
place("fence_picket", 40, 28)
place("fence_picket", 42, 28)
fence_col(34, 29, 37, kind=("x_fs_wood",))
fence_col(44, 29, 37, kind=("x_fs_wood",))
for _x, _y in ((36, 30), (39, 30), (42, 30), (36, 33), (39, 33), (42, 33), (36, 36), (42, 36)):
    place(HERB, _x, _y)
place(BUCKET, 38, 31)
place(BUCKET, 40, 35)
place(WATER_BARREL, 38, 36)
place("crate", 43, 31)
wear([(38, 38), (39, 36), (40, 33), (39, 30)])

# ------------------------------------------------------------ стол сборщика пошлин (Шаффл)
place(AWNING, 46, 35)
place("counter", 47, 36)
place("stool_1", 47, 37)
flat("hb_mark", 45, 33)
flat("hb_mark", 52, 38)
place(SACK, 51, 36)
wear([(47, 37), (49, 37), (45, 36)])

# ------------------------------------------------------------ чайная и юг площади
place(AWNING, 72, 35)
place(TABLE, 73, 37)
place(TABLE, 76, 37)
place("stool_1", 73, 38)
place("stool_1", 77, 38)
place(FIRE, 80, 36)
place(LANTERN, 81, 38)
place(SACK, 79, 39)
place(JARS, 75, 39)
place("bench_7", 70, 39)
place(WELL, 55, 37)
place(HB_TROUGH, 57, 38)
place("bench_7", 60, 39)
place("bench_7", 52, 39)
place("x_board", 66, 39)
npc("hub_kid", 52, 35)
place(PALMS[1], 67, 37)
hb.maybe(PALMS[2], 51, 36)
wear([(55, 38), (57, 39), (59, 39), (52, 38), (66, 40), (74, 38), (78, 38)])

# ------------------------------------------------------------ пост стражи (сейф и касса — внутри, у стен)
hb.building(10, 33, 10, 8, "brick", south=(4,))
floor_in(10, 33, 10, 8)
place("nd_steps", 14, 41)
place("hb_sign_guard", 16, 41)
facade("nd_wall_lamp", 13, 41)
place("hb_board_wanted", 20, 42)
place("bench_7", 18, 41)
place("x_sandbags", 12, 42)
place("x_sandbags", 21, 41)
npc("hub_guard", 17, 42)
pbox(CRATE, 10, 41, "ящик стражи", {"патроны": 12, "бинт": 2}, owner="hub_guard")
# внутри караулки: стол дежурного, картотека у восточной стены, сейф в юго-восточном углу, касса у западной
place("x_jail_cell", 21, 35)                                # клетка задержанного — за постом
place("counter", 21, 37)
wear([(15, 41), (17, 41), (12, 41), (20, 42)])

# внутри склада каравана: штабели груза

# ------------------------------------------------------------ стан культа: тесный лагерь, не поле
place(TENT_W, 24, 56)                                       # шатёр под бочку «святой воды»
place(TENT_LOW, 28, 55)
place(AWNING, 25, 59)                                       # навес над бочкой и раздачей
place(WATER_BARREL, 26, 60)
place(WATER_BARREL, 27, 60)
place("counter", 28, 60)
place("hb_sign_cult", 30, 59)
npc("cult_preacher", 25, 61)
npc("hub_beggar", 29, 62)
npc("hub_beggar_b", 30, 63)
flat("hb_bowls", 29, 62, 17, -2)                            # миски у ног нищих в очереди — еда не тронута
flat("hb_bowls", 30, 63, -16, 0)
flat("hb_bowls", 30, 63, 15, 3)
place("campfire", 21, 62)
place("counter", 23, 63)
place(SACK, 25, 64)
place(JARS, 21, 61)
place(HIDE, 32, 59)
place(HIDE, 33, 61)
place("hb_van_cult", 30, 54)                                # фургон у края лагеря, мордой к дороге
place(WATER_BARREL, 33, 55)
place(WATER_BARREL, 34, 55)
place("hb_mark", 22, 58)
wear([(27, 61), (29, 62), (24, 63), (26, 60)])

# ------------------------------------------------------------ двор Красного каравана (24×16, двор при деле)
# забор по контуру: север — рейки с воротами, бока — жерди, юг — рейки
for _x in range(82, 107, 2):
    if _x not in (86, 88):
        place("w_fence", _x, 52)
for _x in range(82, 107, 2):
    if _x not in (104,):
        place("w_fence", _x, 68)
for _y in range(53, 68):
    place("x_fs_wood_post" if _y % 4 == 0 else "x_fs_wood", 82, _y)
    place("x_fs_wood_post" if _y % 4 == 0 else "x_fs_wood", 106, _y)
place("post_fence_a", 86, 52)
place("post_fence_a", 89, 52)
place("hb_board_trips", 83, 53)                             # доска рейсов — у ворот
# повозки в ряд под погрузку
place("w_wagon", 84, 56)
place("w_wagon", 84, 60)
place("nd_stagecoach", 84, 63)
place("x_cart", 90, 56)
# угол починки: колесо, козлы, инструмент
place("hb_wheel", 90, 60)
place("counter", 91, 60)
place("crate_open", 92, 61)
place("crate", 93, 61)
# загон браминов в юго-западном углу: поилка, сено, жерди
place(HB_TROUGH, 84, 66)
place("w_hay", 87, 66)
hb.maybe("bucket", 86, 65)
place("barrel_wood", 90, 66)
# склад каравана
hb.building(94, 56, 12, 8, "planks", south=(2,))
floor_in(94, 56, 12, 8)
place("hb_sign_warehouse", 100, 64)
facade("nd_wall_lamp", 98, 64)
place("nd_steps", 96, 64)
place("crate", 104, 65)
place("crate_b", 104, 66)
place("w_barrels", 101, 66)
# стан возниц: костёр, лежанки, корм
place("campfire", 99, 66)
place("bench_7", 101, 67)
place(HIDE, 92, 67)
place(HIDE, 93, 67)
place("w_hay", 103, 66)
place("hb_mark", 85, 54)
npc("crimson_boss", 97, 65)
npc("caravan_lars", 88, 61)
wear([(86, 53), (88, 55), (90, 58), (86, 62), (94, 66), (98, 65)])

# ------------------------------------------------------------ застава Рыцарства у дороги
place(TENT_G, 104, 34)
place("w_well", 98, 36)
place("hb_post_tally", 101, 37)
place("x_sandbags", 97, 39)
place("x_sandbags", 98, 40)
place("crate", 107, 39)
place("crate_b", 108, 39)
place("w_barrels", 109, 40)
place("bench_7", 102, 39)
place("w_street_lamp", 106, 41)
npc("bos_scout", 100, 37)
# застава обжита: костёр, тренога-антенна, ящик с инструментом, тропа к дороге
place("campfire", 109, 36)
place("x_fire_barrel", 95, 33)
place("crate_open", 96, 34)
place("sack", 97, 35)
place("bench_7", 108, 37)
place("x_sandbags", 104, 41)
place("x_sandbags", 105, 42)
place("w_hay", 111, 35)
wear([(100, 38), (103, 37), (98, 39), (104, 38), (107, 38), (109, 37),
      (100, 40), (103, 40), (106, 39), (99, 41), (102, 41), (105, 40),
      (108, 40), (110, 38), (97, 37), (95, 36), (96, 37)])
trail([(97, 44), (99, 42), (101, 40), (103, 38), (105, 37)])

# ------------------------------------------------------------ кварталы: дом = хозяин, двор = его жизнь
_FENCE = {}                                    # клетки, уже занятые забором: одна линия, без двойных рядов


def _fence_put(x, y, name, w=1, h=1):
    """Поставить звено забора, если его клетки свободны. Возвращает True, если встало."""
    cells = [(x + dx, y + dy) for dx in range(w) for dy in range(h)]
    if any(c in _FENCE for c in cells) or not all(0 <= c[0] < W and 0 <= c[1] < H for c in cells):
        return False
    if not hb.maybe(name, x, y):
        return False
    for c in cells:
        _FENCE[c] = name
    return True


def fence_line(x0, y0, x1, y1, kind="mud", gaps=()):
    """Участок забора: саман — стенка клетка в клетку, дерево — звенья по две клетки и столб на хвосте."""
    g = set(gaps)
    if y0 == y1:                                        # горизонталь
        x, xe = min(x0, x1), max(x0, x1)
        while x <= xe:
            if (x, y0) in g:
                x += 1
                continue
            if kind == "mud":
                _fence_put(x, y0, YARD_WALL[(x * 3 + y0 * 5) % len(YARD_WALL)])
                x += 1
            else:
                name = "w_fence" if kind == "wood" else "fence_picket"
                if x + 1 <= xe and (x + 1, y0) not in g:
                    if _fence_put(x, y0, name, 2, 1):
                        x += 2
                        continue
                _fence_put(x, y0, "post_fence_a")
                x += 1
    else:                                               # вертикаль: панель на каждую клетку
        y, ye = min(y0, y1), max(y0, y1)
        while y <= ye:
            if (x0, y) in g:
                y += 1
                continue
            if kind == "mud":
                _fence_put(x0, y, YARD_WALL[(x0 * 3 + y * 5) % len(YARD_WALL)])
            else:
                # боковины двора — низкая саманная стенка участка; дерево — только по улице и на калитке
                _fence_put(x0, y, YARD_WALL[(x0 * 3 + y * 5) % len(YARD_WALL)])
            y += 1


def house(x, y, kind, yard_box=None, gate=None, wall="mud"):
    """Дом и двор, примыкающий к фасаду: верхней линии забора нет — стену даёт сам дом.
    Двор обходится с боков и снизу, калитка — внизу или сбоку, к ней ведёт тропа."""
    place(kind, x, y)
    foot = P_.info(kind)["foot"]
    if not yard_box:
        return foot
    x0, _y0, x1, y1 = yard_box
    top = y + foot[1]
    if top > y1:
        return foot
    g = list(gate or [(x0 + 1, y1)])
    fence_line(x0, top, x0, y1, wall, [c for c in g if c[0] == x0])
    fence_line(x1, top, x1, y1, wall, [c for c in g if c[0] == x1])
    fence_line(x0, y1, x1, y1, wall, g)
    if x0 < x:
        fence_line(x0, top, x - 1, top, wall)
    if x1 > x + foot[0] - 1:
        fence_line(x + foot[0], top, x1, top, wall)
    gx, gy = g[0]
    trail([(gx, gy + 1), (gx, gy + 2)])
    wear([(gx, gy + 1), (gx, gy - 1)])
    return foot


H_HOUSE = [H_HOUSE_RED, H_HOUSE_RED_B, H_HOUSE_YELLOW, H_HOUSE_SMALL, H_HOUSE_AWNING]
# --- подворья (заход 3): Узел глинобитный — дома стоят рядом, спиной к северу, и вместе с низкой саманной
# стенкой обнимают общий двор; в стенке — арка или калитка на тропу. Не сетка домиков с заборчиками,
# а кварталы-подворья, где три-четыре семьи делят колодец, печь и навес.
MUD_LOW = YARD_WALL + [P(f"hb_mud_low{i}", f"pk:destown/p3/{x},8,1,1") for i, x in enumerate((8, 11, 12, 13))]
MUD_GATE = P("hb_mud_gate", "pk:destown/p3/14,8,1,1", block=False)                  # дощатая калитка в стенке
MUD_ARCH = P("hb_mud_arch", "pk:destown/p3/12,10,4,2", foot=[4, 1], block=False)    # стенка с аркой
for _n in ("hb_mudwall_v", "hb_mudwall_v_top", "hb_mudwall_v_end"):
    city.prop(_n, _n, foot=[1, 1])


def _mud(x, y):
    place(MUD_LOW[(x * 5 + y * 3) % len(MUD_LOW)], x, y)


def compound(x0, y0, x1, y1, houses, gate, kind="arch"):
    """Подворье: дома (kind, x) в ряд по y0 спиной к северу; где между ними пусто — низкая стенка;
    бока — стенка север—юг; юг — стенка с аркой (gate = левый край куска 4×1, проход — две средние клетки)
    или калиткой (gate = клетка). Возвращает клетки двора (x0+1..x1-1, y0+2..y1-1)."""
    if kind == "arch":
        place(MUD_ARCH, gate, y1)
        hb.blocked.update({(gate, y1), (gate + 3, y1)})            # края куска — стенка, середина — проход
        hb._reach = None
        door = [(gate + 1, y1), (gate + 2, y1)]
        skip = set(range(gate, gate + 4))
    else:
        place(MUD_GATE, gate, y1)
        door = [(gate, y1)]
        skip = {gate}
    covered = set()
    for name, hx in houses:
        place(name, hx, y0)
        fw = P_.info(name)["foot"][0]
        covered |= {hx + i for i in range(fw)}
    for x in range(x0 + 1, x1):                                    # север: стенка между домами
        if x not in covered:
            _mud(x, y0 + 1)
    for x in (x0, x1):                                             # бока
        top = y0 + 2 if x in covered else y0 + 1
        place("hb_mudwall_v_top", x, top)
        for y in range(top + 1, y1):
            place("hb_mudwall_v", x, y)
        place("hb_mudwall_v_end", x, y1)
    for x in range(x0 + 1, x1):                                    # юг: стенка с проходом
        if x not in skip:
            _mud(x, y1)
    gx, gy = door[0]
    trail([(gx, gy + 1), (gx, gy + 3)])
    wear([(gx, gy - 1), (gx, gy - 2), (gx + 1, gy - 3)], step=1)
    return door


# --- северо-запад, подворье у колодца: водная купчиха Мирабель, пекарь Тимофей, швея Варвара
compound(2, 2, 18, 11, [(H_HOUSE_YELLOW, 3), (H_HOUSE_RED_B, 8), (H_HOUSE_RED, 13)], 8)
place(WATER_BARREL, 3, 4)                                          # Мирабель продаёт воду ведром:
place(WATER_BARREL, 4, 4)                                          # бочки у её стены, весы и мерки
place(SCALES, 3, 6)
hb.maybe(JARS, 6, 4)
place("w_cookstove", 11, 5)                                         # печь Тимофея у его стены, дрова рядом
place("firewood", 11, 6)
place(SACK, 12, 7)
place("clothes_72", 16, 4)                                          # бельё Варвары на верёвке в углу двора
place("clothes_55", 16, 7)
place("counter", 14, 8)                                             # её стол с шитьём, табурет
place("stool_1", 15, 9)
place(SMALL_WELL, 7, 8)                                             # общий колодец двора
place(BUCKET, 6, 9)

# --- северо-запад, двор караванщика: Ермак, стражник Павел, подмастерье Костя, травница Авдотья
compound(2, 15, 19, 24, [(H_HOUSE_AWNING, 3), (H_HOUSE_RED, 8), (H_HOUSE_SMALL, 12), (ADOBE[0], 14)], 9,
         kind="wood")
place("w_hay", 3, 18)                                               # Ермак: сено, колесо, ящики, коновязь
place("hb_wheel", 5, 18)
place("crate", 3, 21)
place("crate_b", 4, 21)
place("w_hitch", 6, 22)
place("bench_7", 9, 18)                                             # Павел: лавка у двери после смены
place("counter", 12, 19)                                            # Костя: верстак во дворе
place("crate_open", 13, 21)
place(HERB, 16, 19)                                                 # Авдотья: грядка трав и сушка
place(HERB, 16, 22)
place(BUCKET, 15, 21)

# беспризорник Алик: лачуга без двора, прилепилась к стенке подворья
place("r_shack", 21, 4)
place("crate_broken", 25, 7)
place("pile_junk", 24, 8)

# старожил Адам: маленький двор со свечами и иконой — он молится за тех, кто ушёл с караванами
compound(21, 20, 28, 28, [(H_HOUSE_SMALL, 23)], 24, kind="wood")
place("x_cross", 22, 23)                                            # крест-памятка тем, кто не вернулся
place("candles", 22, 24)
hb.maybe("bench_7", 25, 26)

# --- северо-восток, подворье при деле: оружейница Эльмира, врач Жанна, учительница Софья, смотритель Тарасов
compound(92, 2, 110, 11, [(H_HOUSE_RED_B, 93), (H_HOUSE_YELLOW, 97), (H_HOUSE_RED, 102), (ADOBE_SAND[0], 105)], 98)
place("counter", 94, 5)                                             # Эльмира: стол чистки, ящики патронов
place("crate", 93, 7)
place("w_barrels", 95, 8)
place("bench_7", 98, 5)                                             # Жанна: лавка для больных у двери
place(BUCKET, 100, 5)
place("bench_7", 102, 7)                                            # Софья учит детей во дворе: две скамьи
place("bench_7", 102, 9)
place("x_board", 104, 5)
place(WATER_BARREL, 108, 5)                                         # Тарасов: казённые бочки водной палаты
place(WATER_BARREL, 109, 5)
place("counter", 108, 8)

# --- северо-восток, подворье ремесла: меняла Леон, гончар, писарь Илона
compound(92, 16, 107, 24, [(H_HOUSE_SMALL, 93), (H_HOUSE_RED, 96), (ADOBE[1], 100)], 97, kind="wood")
place("counter", 93, 19)                                            # Леон: стол менялы
place("crate", 95, 19)
place("counter", 99, 20)                                            # гончар: круг и горшки сохнут рядами
place("hb_jug0", 101, 20)
place("hb_jug1", 102, 20)
place("hb_jug2", 101, 21)
place("firewood", 104, 18)
place("counter", 104, 21)                                           # Илона пишет письма на заказ
place("stool_1", 105, 22)

place("r_shack_tin", 110, 17)                                       # мусорщик Герасим — за подворьем
place("pile_scrap", 113, 19)
place("pile_tires", 112, 21)
place("pile_bottles", 110, 21)
place("r_tent_beige", 115, 25)                                      # бродяга Боря: палатка у дороги
place("campfire", 116, 29)
place("hb_jug5", 118, 29)

# --- северо-восток у края: подворье работников «Сокола» — подавальщица Рина, музыкант Юрка
compound(112, 3, 120, 11, [(H_HOUSE_RED, 113), (H_HOUSE_SMALL, 117)], 115, kind="wood")
place("clothes_74", 113, 6)
place("bench_7", 117, 7)

# --- юг, западнее тракта: бывший водяной Леонид, семья стражника, гончарня
compound(40, 53, 55, 62, [(H_HOUSE_RED, 41), (H_HOUSE_SMALL, 45), (H_HOUSE_YELLOW, 48)], 45)
place("x_pipe", 41, 56)                                             # Леонид: обрезок трубы и вентиль —
place("w_pump", 43, 56)                                             # всё, что осталось от его ремесла
place("nd_doll" if "nd_doll" in P_.CATALOG else "hb_jug0", 46, 56)   # дети стражника: кукла и бельё
place("clothes_74", 44, 59)
place("counter", 50, 56)                                            # гончарня: стол, кувшины, дрова
place("hb_jug3", 52, 56)
place("hb_jug4", 53, 56)
place("firewood", 53, 59)
place(SMALL_WELL, 49, 59)

place("r_cabin_d", 37, 63)                                          # нищая Нина: хижина у стана культа
place(HIDE, 40, 65)
place("bucket", 38, 65)

# --- юг, восточнее тракта: торговец с базара, шорник, наёмник Гонзо
compound(63, 55, 77, 63, [(H_HOUSE_RED_B, 64), (H_HOUSE_SMALL, 68), (ADOBE[2], 71)], 67, kind="wood")
place("crate", 64, 58)                                              # торговец: товар на завтра
place("crate_b", 65, 58)
place("sack", 66, 60)
place("counter", 69, 58)                                            # шорник: стол, сено для набивки
place("w_hay", 69, 60)
place("x_sandbags", 74, 58)                                         # Гонзо: мешки с песком и мишень
place("barrel_wood", 75, 60)

place("r_shack", 65, 70)                                            # лачуга возчика
place("w_wagon", 69, 72)
place("firewood", 69, 74)

# ------------------------------------------------------------ кладбище: плетень, кресты, дорожка
for _x in range(4, 21, 2):
    if _x != 14:
        hb.maybe("fence_picket", _x, 74)
for _y in range(75, 86):
    hb.maybe("x_fs_wood_post" if _y % 4 == 0 else "x_fs_wood", 4, _y)
    hb.maybe("x_fs_wood_post" if _y % 4 == 0 else "x_fs_wood", 20, _y)
for _x in range(4, 21, 2):
    if _x != 14:
        hb.maybe("post_fence_a", _x, 86)
for _x, _y in ((8, 77), (11, 77), (17, 77), (7, 81), (10, 81), (16, 81)):
    place("x_cross", _x, _y)
    place("x_grave", _x, _y + 1)
for _x, _y in ((14, 77), (13, 81)):
    place("x_tombstone", _x, _y)
    place("x_grave", _x, _y + 1)
place("x_grave", 9, 84)
place("dead_tree", 18, 84)
place("bench_7", 6, 84)
place("w_street_lamp", 5, 76)
wear([(14, 76), (13, 79), (12, 82), (10, 84)], step=1)

# ------------------------------------------------------------ загон браминов у каравана
for _y in range(80, 88):
    hb.maybe("x_fs_wood_post" if _y % 4 == 0 else "x_fs_wood", 62, _y)
    hb.maybe("x_fs_wood_post" if _y % 4 == 0 else "x_fs_wood", 80, _y)
for _x in range(62, 81, 2):
    if _x != 70:
        hb.maybe("w_fence", _x, 80)
    hb.maybe("w_fence", _x, 87)
place(HB_TROUGH, 66, 83)
place("w_hay", 72, 82)
place("w_hay", 76, 85)
place("w_hay", 68, 86)
place("bucket", 64, 82)
place("barrel_wood", 78, 86)
place("w_street_lamp", 63, 81)
wear([(66, 82), (70, 84), (74, 83)], step=1)

# ------------------------------------------------------------ свалка караванщиков: кучи по сортам
place("r_shed_tin", 96, 75)
place("pile_scrap", 100, 76)
place("pile_scrap", 104, 78)
place("pile_tires", 108, 76)
place("pile_bottles", 111, 78)
place("r_car_wreck", 102, 83)
place("r_dumpster", 107, 84)
place("pile_cans", 113, 82)
place("pile_junk", 99, 85)
place("x_fire_barrel", 116, 86)
place("r_bones", 105, 86)
place("r_trash", 114, 76)
wear([(98, 78), (103, 80), (108, 82), (112, 84)], step=1)

# ------------------------------------------------------------ стоянки по краям: не пустой песок
place("r_tent_beige", 2, 58)
place("r_tent_low", 7, 62)
place(FIREPIT, 4, 64)
place("r_logs", 6, 64)
place("w_wagon", 3, 68)
place("r_barrels", 12, 60)
place("crate", 13, 63)
place("crate_broken", 11, 66)
place("r_shack", 1, 70)
place("clothes_74", 9, 68)
place("w_street_lamp", 8, 58)
wear([(4, 62), (6, 64), (9, 66), (12, 69)], step=1)
hb.maybe("dead_tree", 0, 1)
hb.maybe("r_dry_bush", 1, 4)
hb.maybe("pile_junk", 0, 9)
hb.maybe("r_rocks", 0, 16)
hb.maybe("crate_broken", 0, 22)
hb.maybe("r_dry_bush", 1, 33)
hb.maybe("r_tent_low", 119, 25)
hb.maybe("campfire", 120, 29)
hb.maybe("pile_tires", 119, 15)
hb.maybe("x_fire_barrel", 119, 33)
for _x, _y, _n in ((4, 0, "r_rocks"), (18, 1, "r_dry_bush"), (36, 1, "r_rocks"), (57, 1, "r_dry_bush"),
                   (82, 2, "r_rocks"), (95, 1, "r_dry_bush"), (110, 1, "r_rocks"),
                   (24, 88, "r_rocks"), (46, 88, "r_dry_bush"), (63, 88, "r_rocks"),
                   (84, 88, "r_dry_bush"), (90, 89, "r_rocks"), (108, 89, "r_dry_bush"),
                   (2, 88, "r_rocks"), (52, 87, "r_rocks"),):
    hb.maybe(_n, _x, _y)

# ------------------------------------------------------------ обжитые пустыри: стоянки у тракта и юго-восток
# юго-западнее тракта: обоз, что ждёт места во дворе каравана
place("r_tent_beige", 4, 52)
place("r_tent_low", 9, 52)
place("campfire", 7, 56)
place("w_wagon", 12, 53)
place("crate", 15, 52)
place("w_barrels", 16, 55)
place("hb_jug1", 11, 55)
wear([(6, 54), (9, 55), (13, 54)], step=1)

# юго-восточнее тракта: лесопилка-сарай и склад дров для каравана
place("r_shed_tin", 64, 52)
place("firewood", 70, 51)
place("plank" if "plank" in P_.CATALOG else "crate", 72, 50)
place("w_hay", 74, 52)
place("sack", 68, 53)
wear([(67, 53), (71, 53), (74, 53)], step=1)

# юго-восток у загона: водопой и корм на дороге к загону
place(HB_TROUGH, 74, 74)
place("bucket", 76, 75)
place("w_hay", 78, 73)
place("hb_jug2", 72, 76)
wear([(74, 76), (76, 78), (78, 77)], step=1)

# ------------------------------------------------------------ ещё пустыри: юг, восточная площадь, обочина
# южнее стана культа: двор вдовы Марфы — куры, корыто, сено; муж ушёл с Красным караваном и не вернулся,
# второй дом пустой, ставни закрыты. За двором — сарай и бочка, где жгут мусор
compound(24, 68, 35, 76, [(H_HOUSE_SMALL, 25), (H_HOUSE_RED_B, 29)], 30, kind="wood")
place("w_hay", 26, 72)
place(HB_TROUGH, 28, 73)
place(BUCKET, 31, 72)
place("hb_jug3", 33, 71)
place("r_shed_tin", 37, 70)
place("x_fire_barrel", 38, 74)
wear([(37, 72), (39, 73)], step=1)

# караван-сарай у южного тракта: за стеной ночуют возницы, пока груз ждёт досмотра, — лежанки у костра,
# поилка, фургон под тентом; хозяйка сарая держит лавку с водой и лепёшками у ворот
compound(40, 68, 55, 79, [(ADOBE_SAND[1], 41), (H_HOUSE_AWNING, 47), (ADOBE[2], 51)], 46)
place("w_wagon", 42, 72)
place(HB_TROUGH, 42, 76)
place("w_hay", 45, 76)
place("campfire", 49, 74)
place(HIDE, 47, 73)
place(HIDE, 51, 73)
place(HIDE, 48, 76)
place("bench_7", 50, 76)
place("crate", 53, 72)
place("crate_b", 53, 73)
place(WATER_BARREL, 54, 76)
place("counter", 44, 80)                                            # лавка у ворот: вода и лепёшки
place(WATER_BARREL, 43, 80)
place(LANTERN, 51, 80)
wear([(44, 81), (47, 81), (50, 81), (53, 81)], step=1)
trail([(48, 81), (52, 83), (56, 84)])

# у загона: жильё семей возниц — пока мужья в рейсе, жёны чинят упряжь и сушат бельё
compound(82, 72, 94, 80, [(ADOBE[1], 83), (H_HOUSE_SMALL, 88), (H_HOUSE_RED, 91)], 86, kind="wood")
place("clothes_75", 84, 76)
place("counter", 89, 75)
place("w_hay", 92, 77)
place(BUCKET, 87, 78)

# восточная площадь у заставы: место для скота и стоянка телег
place("w_hitch", 72, 30)
place("w_hitch", 76, 30)
place(HB_TROUGH, 74, 32)
place("bucket", 73, 33)
place("w_hay", 78, 31)
place("x_cart", 80, 33)
place("bench_7", 70, 34)
wear([(73, 31), (76, 33), (79, 34)], step=1)

# обочина за восточным въездом: фургон, что ждёт утра
place("nd_stagecoach", 108, 50)
place("w_barrels", 117, 53)
place("sack", 118, 51)
wear([(109, 49), (113, 50), (116, 50)], step=1)

_ON_SILT = [p for p in hb.props if (p[1], p[2]) in SILT and p[0] not in ("hb_silt", "hb_silt_b", "rock")
            and not p[0].startswith("hb_palm") and not p[0].startswith("hb_worn")]
assert not _ON_SILT, f"на иле стоят: {_ON_SILT}"

# ------------------------------------------------------------ фонари: у каждого пятна света — источник
for _x, _y in ((34, 17), (55, 17), (69, 17), (84, 17), (34, 40), (84, 40), (20, 43), (40, 43),
               (74, 43), (92, 43), (108, 43), (56, 57), (56, 74), (78, 52), (110, 70), (23, 52)):
    hb.maybe("lamp_post" if (_x + _y) % 3 else "w_street_lamp", _x, _y)

# ------------------------------------------------------------ люди по своим местам
hb.folk_spots = {
    "rodion": (38, 16),
    "critter:brahmin": [[67, 82], [71, 84], [75, 83], [69, 86], [30, 43], [31, 44]],
    "critter:chicken": [[36, 31], [40, 34], [37, 36], [27, 74], [32, 74]],
    "critter:dog": [[44, 21], [72, 38]],
}
hb.walk_zones = {
    "spice_seller": [37, 22, 42, 25],
    "arms_seller": [69, 22, 78, 25],
    "hub_kid": [52, 33, 62, 40],
    "bos_scout": [97, 35, 103, 39],
    "caravan_lars": [84, 55, 94, 66],
    "dolores": [40, 14, 46, 17],
}


# ================================================================ Старый город
W, H = 64, 44
od = CityMap(city, "hub_old", "Узел: Старый город", W, H, start=(32, 2), seed=102, music="raiders")
od.floor_code("s", *SAND)
od.floor_code("k", *CRACK)
od.floor_code("g", *GRAVEL)
od.paint("k", 0, 0, W - 1, H - 1)
od.paint("g", 30, 0, 34, 30)
od.paint("g", 6, 20, 58, 23)
od.reserve(29, 0, 35, 30)
od.reserve(5, 19, 59, 24)
od.portal([(x, 0) for x in (30, 31, 32, 33, 34)], "hub", (59, 88), "Оазис")
od.npcs += [["decker", 10, 36], ["junkie", 44, 13], ["old_woman", 22, 10], ["street_kid", 50, 30]]
od.enemies += [["gang", 6, 30], ["gang", 11, 30], ["raider", 54, 40]]   # охрана у двери притона, бродяга на свалке
for _, x, y in od.npcs:
    od.reserve(x, y, x, y)
# трущобы: лачуги рядами вдоль улицы, палатки во дворах, костры
for name, x, y in (("r_shack", 4, 8), ("r_shack_tin", 12, 7), ("r_cabin", 20, 5), ("r_shed_tin", 40, 7),
                   ("r_hut", 48, 8), ("r_shanty", 55, 7), ("r_cabin_b", 5, 26), ("r_shack_e", 20, 27),
                   ("r_cabin_d", 40, 27), ("r_shack_f", 50, 27)):
    od.put(name, x, y)
for x, y in ((8, 14), (24, 14), (44, 15), (56, 15)):
    od.put(TENT_SHABBY if x % 3 else TENT_LOW, x, y)
for x, y in ((14, 16), (48, 17), (26, 31)):
    od.put(FIRE, x, y)
# притон Шаффла: кирпичный дом на юго-западе, перед ним — охрана
od.building(4, 32, 12, 9, "brick", north=(4,))
od.box(SAFE, 13, 37, "сейф Шаффла", {"крышки": 160, "стимулятор": 2, "отмычка": 2, "гроссбух Шаффла": 1, "статуэтка сокола": 1},
       requires={"items_any": ["отмычка", "ключ от сейфа Шаффла"], "msg": "Сейф Шаффла. Без отмычки и крепких нервов — никак."}, owner="decker")
# дворы трущоб: заборы из хлама, верёвки с тряпьём, ящики, бочки — тесно, как в настоящих трущобах
for x0, y0 in ((3, 12), (18, 12), (38, 12), (52, 12)):
    od.hwall(["fence_broken", "plank_fence_b", "post_fence_a", "chain_broken_a"], x0, x0 + 8, y0 + 5, gaps=(x0 + 3, x0 + 4))
    od.maybe("pile_rags", x0 + 1, y0 + 3)
    od.maybe("barrel_wood", x0 + 7, y0 + 1)
    od.maybe(CRATE, x0 + 6, y0 + 3)
for x0, y0 in ((3, 25), (18, 25), (38, 25), (50, 25)):
    od.maybe("pile_cloth", x0 + 7, y0 + 2)
    od.maybe("r_barrels", x0 + 1, y0 + 4)
    od.maybe("firewood", x0 + 5, y0 + 4)
od.scatter(["r_trash", "pile_cans", "pile_bottles", "pile_scrap", "r_planks"], 1, 1, W - 2, H - 2, 18)
od.npcs += [["slum_mother", 9, 22], ["slum_old", 42, 24], ["slum_boy", 25, 18]]
od.npcs += [["harold", 36, 30]]          # Хорас (Fallout 1–3): вернулся из Марипозы в 2102-м — и остался
# свалка на юго-востоке
od.put(JUNK, 46, 34)
od.put(JUNK, 52, 36)
od.put(TIRES, 57, 34)
od.box("r_dumpster", 44, 38, "мусорный бак", {"пружина": 1, "изолента": 1, "батарейки": 1})
# плотная застройка трущоб: лачуги рядами вдоль обеих улиц, в каждом проулке — навес, верёвка с тряпьём, хлам
SHACKS = ["r_shack", "r_shack_tin", "r_cabin", "r_shed_tin", "r_hut", "r_shanty", "r_cabin_b", "r_shack_e",
          "r_cabin_d", "r_shack_f", "r_shack_blue", "r_shack_g", "r_shed_tin_b"]
_i = 0
for y in (2, 9, 26, 33):                                      # ряды домов вдоль поперечной улицы и за ними
    for x in range(1, W - 4, 5):
        if 28 <= x <= 36 or (y >= 26 and x <= 16) or (y == 33 and 24 <= x <= 33):
            continue
        if od.maybe(SHACKS[_i % len(SHACKS)], x, y):
            _i += 1
od.reserve(26, 31, 34, H - 1)                                 # подход к люку акведука и водокачке
for y in (29, 37, 40):                                        # южные кварталы — плотнее, вразбежку
    for x in range(18 + (y % 3) * 2, W - 4, 5):
        if od.maybe(SHACKS[_i % len(SHACKS)], x, y):
            _i += 1
od.floor_code("g2", "pk:destown/p2/4,0,1,1") if False else None
for x0, y0, x1, y1 in ((2, 6, 26, 8), (38, 6, 60, 8), (18, 34, 60, 36)):    # тропинки между лачугами
    od.paint_ragged("g", x0, y0, x1, y1, depth=1)
LINE = ["clothes_55", "clothes_72", "clothes_74", "clothes_76", "pants", "rag"]
for x, y in ((6, 17), (21, 17), (41, 17), (55, 17), (22, 30), (45, 30)):    # бельё на верёвках во дворах
    for k in range(3):
        od.maybe(LINE[(x + k) % len(LINE)], x + k, y)
for x, y in ((12, 18), (46, 18), (40, 31), (58, 31)):                      # костры в бочках у проулков
    od.maybe("x_fire_barrel", x, y)
# вход в старый акведук — люк у фонтана
od.put("r_water_tower_b", 26, 36, allow_reserved=True)
od.props.append(["x_manhole", 30, 38])
od.portal([(30, 38)], "hub_tunnels", (4, 5), "Старый акведук")


# ================================================================ «Каирский сокол»
fc = CityMap(city, "hub_falcon", "Бар «Каирский сокол»", 28, 22, start=(13, 19), seed=103, interior=True,
             music="saloon")
fc.floor_code("F", *PLANK)
fc.wall_code("W", "pk:bazaar/bazaar_w2_12")
fc.room(1, 6, 18, 21, "W", "F")                    # зал
fc.room(18, 6, 27, 16, "W", "F")                   # задняя комната — карты на деньги
fc.opening(13, 21, 14, 21, "F")
fc.portal([(13, 21), (14, 21)], "hub", (71, 15), "На площадь")
fc.opening(18, 11, 18, 12, "F")
# стойка вдоль северной стены, полки с бутылками за ней; бармен между
fc.put(SHELF_BOTTLES, 3, 9)
fc.put(SHELF_BOTTLES, 8, 9)
fc.put(BAR_COUNTER, 4, 11)
fc.put(CLOCK, 12, 9)
fc.npcs += [["falcon_barkeep", 6, 10]]
# сцена с пианино в северо-восточном углу, певица у пианино
fc.put(PIANO, 14, 9)
fc.put(RUG, 14, 11)
fc.npcs += [["falcon_singer", 15, 12]]
# зал: столы со стульями рядами, проход от двери к стойке свободен
# зал: круглые столы с парой стульев на ковриках, кадки в углах, картины на стене (набор wild-west)
F_TABLE = P("hb_round_table", "pk:west/west_2_020", foot=[2, 1])
F_CH_L, F_CH_R = P("hb_chair_l", "pk:west/west_2_001"), P("hb_chair_r", "pk:west/west_2_002")
F_RUG = P("hb_rug_round", "pk:west/west_2_060", block=False, layer="floor", foot=[2, 2], scale=1.5)
F_PLANT = [P("hb_plant", "pk:west/west_2_031"), P("hb_plant_b", "pk:west/west_2_042")]
F_ART = [P("hb_painting", "pk:west/west_2_030", block=False), P("hb_window", "pk:west/west_2_027", block=False)]
for x, y in ((3, 14), (9, 14), (3, 18), (9, 18), (14, 16)):
    fc.props.append([F_RUG, x, y, 0, -12])
    fc.maybe(F_TABLE, x, y)
    fc.maybe(F_CH_L, x - 1, y)
    fc.maybe(F_CH_R, x + 2, y)
for i, (x, y) in enumerate(((2, 20), (17, 20), (17, 13))):
    fc.maybe(F_PLANT[i % 2], x, y)
for i, x in enumerate((2, 16, 20, 24)):
    fc.props.append([F_ART[i % 2], x, 8, 0, -14])          # на лицевой стороне стены
fc.npcs += [["falcon_drunk", 7, 15]]
# задняя комната: стол для покера, сейф
fc.put(POKER, 21, 11)
fc.put(CHAIR, 23, 11)
fc.box(SAFE, 25, 9, "сейф хозяина", {"крышки": 120}, requires={"item": "отмычка", "msg": "Сейф. Нужна отмычка."})
fc.npcs += [["falcon_gambler", 21, 13]]
fc.folk_spots = {
    "sokolov": (24, 13),
    "rina_f": (9, 12),
    "gonzo": (5, 19),
    "luiza_f": (20, 15),
    "yurka_f": (13, 11),
}


# ================================================================ водная артель
wa = CityMap(city, "hub_water", "Водная артель Веги", 32, 24, start=(15, 21), seed=104, interior=True, music="hub")
wa.floor_code("F", *PLANK)
wa.floor_code("R", "pk:aoffice/p3/3,1,1,1")
wa.floor_code("M", *METAL)
wa.wall_code("W", "pk:bazaar/bazaar_w2_12")
OFFICE = wa.room(1, 12, 31, 23, "W", "F")          # контора у входа
HALL = wa.room(1, 1, 20, 12, "W", "M")             # зал с бочками и насосом
ROOMS = wa.room(20, 1, 31, 12, "W", "R")           # покои Долорес
wa.opening(15, 23, 16, 23, "F")
wa.portal([(15, 23), (16, 23)], "hub", (46, 16), "На площадь")
wa.opening(10, 12, 11, 14, "M")
wa.opening(25, 12, 26, 14, "R")
# контора: стойка учёта лицом к двери, шкафы с бумагами вдоль стены, весы
wa.put("counter", 12, 17)
wa.put("counter", 17, 17)
wa.put(BOOKS, 3, 15)
wa.put(BOOKS, 5, 15)
wa.put(SCALES, 27, 17)
wa.stamp("hub_office_rug", "pk:lhotel/p2/10,12,2,2", 14, 19, water=False)
wa.put(CRATE, 3, 21)
wa.put(WATER_BARREL, 29, 21)
wa.put(WATER_BARREL, 3, 18)                     # весы для бочек — у восточной стены
wa.terminal(21, 15, "hub_water_ledger")
# зал: баки и насос у северной стены, бочки рядами
wa.put(TANKS, 3, 4)
wa.put(TANKS, 6, 4)
wa.put(PUMP, 12, 4)
for x in (3, 6, 9, 12, 15):
    wa.put(WATER_BARREL, x, 9)
for x, y in ((3, 7), (18, 8), (18, 10), (8, 11), (14, 11)):
    wa.put(WATER_BARREL, x, y)
wa.put(PUMP, 9, 4) if False else None
wa.put(CRATE, 2, 11)
wa.box(CRATE, 17, 4, "ящик с фильтрами", {"таблетки для очистки воды": 3, "гаечный ключ": 1})
# покои Долорес: кровать, стол, сейф — жетон Марипозы
wa.put(BED, 22, 4)
wa.put(DESK, 27, 4)
wa.put(CHAIR, 29, 4)
wa.box(SAFE, 29, 9, "сейф Долорес", {"крышки": 200, "армейская фотография": 1},
       requires={"flag": "dolores_trust", "msg": "Сейф Долорес. Открыть может только она."}, owner="dolores")


# ================================================================ акведук
tn = CityMap(city, "hub_tunnels", "Старый акведук", 46, 26, start=(4, 5), seed=105, interior=True, music="caves")
tn.floor_code("M", *COBBLE)
tn.floor_code("~", *WATER)
tn.wall_code("K", "pk:bazaar/bazaar_w1_07")
tn.water_codes = ("~",)
tn.room(1, 1, 45, 25, "K", "M")
tn.paint("~", 10, 11, 44, 13)                     # канал через весь акведук — к оазису на север
for x in (18, 19, 30, 31):                         # мостки через канал
    tn.paint("M", x, 11, x, 13)
tn.props.append(["x_ladder", 4, 4])
tn.portal([(4, 4)], "hub_old", (31, 38), "Наверх, в Старый город")
tn.reserve(2, 4, 7, 8)
tn.enemies += [["ratman", 14, 7], ["ratman", 24, 18], ["ratman", 36, 8], ["ratman_boss", 42, 6]]
tn.put("x_pipe", 12, 4)
tn.put("x_pipe", 26, 4)
# своды: два ряда каменных простенков делят зал на камеры с арочными проходами; канал течёт сквозь арки
tn.wall_code("A", "pk:bazaar/bazaar_w1_07")
for x in (16, 28, 40):
    for y in range(5, 11):
        if y not in (7, 8):
            tn.paint("A", x, y, x, y)
    for y in range(16, 25):
        if y not in (19, 20):
            tn.paint("A", x, y, x, y)
tn.paint("M", 10, 5, 12, 6)
SEW = [P("hb_sew_rubble", "pk:sewer/sewer_1_042", foot=[2, 1]), P("hb_sew_moss", "pk:sewer/sewer_1_041", foot=[2, 1])]
SEW_GATE = P("hb_sew_gate", "pk:sewer/sewer_1_001", foot=[2, 1], sight=True)
SEW_OUT = P("hb_sew_outlet", "pk:sewer/sewer_1_008", foot=[3, 1], sight=True)
tn.maybe(SEW_OUT, 22, 4)
tn.maybe(SEW_GATE, 34, 4)
for x, y in ((6, 15), (12, 20), (20, 16), (24, 22), (33, 21), (43, 15), (8, 9), (22, 8)):
    tn.maybe(SEW[(x + y) % 2], x, y)
# обжитый угол крыс: тряпьё, костёр, объедки у восточной камеры
tn.maybe("campfire", 36, 8)
for x, y in ((34, 9), (38, 9), (35, 6), (38, 6)):
    tn.maybe("pile_rags" if (x + y) % 2 else "pile_junk", x, y)
tn.maybe("x_cross", 43, 10)
tn.maybe("r_bones", 24, 8)
tn.maybe("r_bones", 14, 18)
# шлюз у юго-востока: трубы и вентиль, ящики с чужими метками
for x in (30, 34, 38):
    tn.maybe("x_pipe", x, 24)
LM.decals(tn, "x_vd_wet0", [(8, 18), (22, 20), (30, 8), (14, 7)])
LM.decals(tn, "x_vd_wet1", [(26, 15), (40, 18), (5, 12)])
LM.decals(tn, "x_vd_drip", [(14, 3), (28, 3), (40, 3)])
LM.decals(tn, "x_vd_waterline", [(20, 12), (34, 12)])
# у шлюза: следы недавней работы — бочки с жёлтыми треугольниками и чужой ящик
tn.put(BARREL, 38, 17)
tn.put(BARREL, 40, 17)
tn.box(CRATE, 42, 22, "ящик с печатью круга", {"образец ВНЭ": 1, "листовка Единства": 1})
tn.terminal(34, 16, "hub_sluice")


# пустыри Узла обжиты поштучно (подворья, караван-сарай, стоянки) — случайной россыпи сценок здесь нет:
# она ставила кемпер на площадь и кресты между дворами (заход 3)

# ---- вечерний свет интерьеров: тёплый полумрак и лампы
fc.night, wa.night, tn.night = [128, 112, 100], [116, 120, 132], [78, 82, 98]
LM.lamps(fc, "warm", [(4, 8), (11, 11), (19, 11), (23, 8), (12, 18), (4, 17)])
LM.lamps(wa, "cold", [(6, 8), (14, 8), (22, 8), (8, 15), (20, 15)])
LM.lamps(wa, "warm", [(26, 10), (28, 16)])
LM.lamps(tn, "amber", [(8, 8), (18, 14), (24, 9), (32, 9), (12, 20), (26, 19), (36, 21), (22, 22)])
LM.lamps(tn, "green", [(34, 15), (44, 16)])
LM.lamps(tn, "red", [(38, 18)])
city.save(gap_exempt=("dolores", "water_clerk", "falcon_barkeep", "hub_guard", "decker", "falcon_gambler",
                      "falcon_drunk", "falcon_singer"))
L = json.load(open("data/locations.json", encoding="utf-8"))
L["hub"].update({"world_name": "Узел", "discover": True})
json.dump(L, open("data/locations.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
