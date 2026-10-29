"""
Нидлс — переправа через Колорадо, конец первого акта (реальный город на I-40 у границы Аризоны).
Сценарий — docs/story.md, раздел 9.

  needles          «Нидлс: Пристань» (112×78): I-40 с запада и Главная улица — салун «Последний паром»,
                   лавка «Всё для реки», контора Речной стражи; к югу — церковь проповедника Эли, дома,
                   кладбище, стоянка ожидающих; на севере — вокзал Санта-Фе с путями и брошенными
                   вагонами, склад речников с контейнерами, застава на тракте к мосту; на востоке —
                   Колорадо: набережная, рыбный рынок, пристань с паромом «Упрямая Мэри», мастерская,
                   рыбацкие хижины, маяк.
  needles_bridge   «Мост через Колорадо» (100×47): обрушенный пролёт с мостками стражи, блокпост (капитан
                   Морроу, пошлина), баррикады из контейнеров и грузовиков, на том берегу — Аризона.
  needles_saloon   салун «Последний паром» (интерьер): зал со стойкой и четырьмя столами, кухня и кладовая
                   за стойкой, комната Неда с сейфом.
  needles_depot    вокзал Санта-Фе (интерьер): зал ожидания, касса, багажное отделение — логово
                   речных ящеров, выбравшихся через сток.
  needles_shop     лавка «Всё для реки» (интерьер).
  needles_church   церковь проповедника Эли (интерьер).

Наборы: wasteland-port (wport), medieval-coastal-fishing-village (fishv), modern-port (mport),
wasteland-railway-station (wrail), wild-west (west), 1950s town (town50), bazaar (bazaar), desert-town
(destown). Свои вывески, ступени, баржа и обгоревшая лодка — tools/make_props.py (nd_*).
Запуск из папки game_project:  .venv/bin/python tools/build_needles.py
"""
import json
import os
import math as _m

from citykit import City, CityMap
from src import props as _P

city = City("needles", "Нидлс")


def P(name, img, **kw):
    city.prop(name, img, **kw)
    return name


def cells(page, pts):
    return [f"pk:{page}/{x},{y},1,1" for x, y in pts]


# ------------------------------------------------------------ объекты
# рыбацкая деревня (fishv): лодки, хижины, прилавки, сеть, маяк
BOAT = P("nd_boat", "pk:fishv/p3/0,10,2,1", foot=[2, 1], block=False, layer="floor", keybg=True)
BOAT_B = P("nd_boat_b", "pk:fishv/p3/0,11,2,1", foot=[2, 1], block=False, layer="floor", keybg=True)
FISH_STALL = P("nd_fish_stall", "pk:fishv/p3/8,8,2,2", foot=[2, 1], sight=True)      # синий навес
FISH_STALL_B = P("nd_fish_stall_b", "pk:fishv/p3/10,8,2,2", foot=[2, 1], sight=True)  # холщовый навес
MEAT_STALL = P("nd_meat_stall", "pk:fishv/p3/10,10,2,2", foot=[2, 1], sight=True)     # красный навес
FISH_TABLE = P("nd_fish_table", "pk:fishv/p3/8,9,2,1", foot=[2, 1], sight=True)       # стол с рыбой
LIGHTHOUSE = P("nd_lighthouse", "pk:fishv/p3/8,10,1,2", foot=[1, 1], sight=True, keybg=True)
SHED = P("nd_shed", "pk:fishv/p3/6,0,2,2", foot=[2, 2], sight=True)        # сарай с воротами
HOUSE_W = P("nd_house_wood", "pk:fishv/p3/0,0,2,2", foot=[2, 2], sight=True)          # масштаб из prop_scale (buildings): 4×4 клетки
HOUSE_W2 = P("nd_house_wood2", "pk:fishv/p3/2,0,2,2", foot=[2, 2], sight=True)
HOUSE_C = P("nd_house_boarded", "pk:fishv/p3/4,0,2,2", foot=[2, 2], sight=True)   # без двери
HOUSE_T = P("nd_house_thatch", "pk:fishv/p3/0,4,2,2", foot=[2, 2], sight=True)
HOUSE_T2 = P("nd_house_thatch2", "pk:fishv/p3/4,4,3,2", foot=[3, 2], sight=True)   # 6×4, длинная веранда
STABLE = P("nd_stable", "pk:fishv/p3/6,0,2,2", foot=[2, 2], sight=True)   # 4×4: конюшня с воротами
NET = P("nd_net", "pk:fishv/fishv_1_012", block=False)
FISH_RACK = P("nd_fish_rack", "pk:fishv/fishv_1_078", foot=[2, 1])          # вешала с рыбой
FISH_RACK_B = P("nd_fish_rack_b", "pk:fishv/fishv_1_108", foot=[2, 1])
ANCHOR = P("nd_anchor", "pk:fishv/fishv_1_027")
BARREL = P("nd_barrel", "pk:fishv/fishv_1_057", search="junk", title="бочка")
CRATE = P("nd_crate", "pk:fishv/fishv_1_059", search="crate", title="ящик")
WRECK = P("nd_wreck", "pk:fishv/fishv_1_000", foot=[2, 1], scale=0.62)       # брошенный корпус (по масштабу)
ROPE = P("nd_rope", "pk:fishv/p3/13,6,1,1", block=False, layer="floor")     # моток каната
BUOY = P("nd_buoy", "pk:fishv/p3/15,6,1,1", block=False)
CRABPOT = P("nd_crabpot", "pk:fishv/fishv_1_019", foot=[1, 1])              # верша
BUCKET = P("nd_bucket", "pk:fishv/fishv_1_067", block=False, scale=0.5)   # ведро — не с человека
PLANKS = P("nd_planks", "pk:fishv/fishv_1_006", foot=[2, 1])                # штабель досок
RAIL_PIER = P("nd_pier_rail", "pk:fishv/p3/8,7,1,1", foot=[1, 1])           # ограда причала
OARS = P("nd_oar_one", "pk:fishv/p3/12,13,1,1", block=False)                # одно весло
OARS_PAIR = P("nd_oars_pair", "pk:fishv/p1/2,6,2,2", block=False)          # пара вёсел на стене
SIGN_ARROW = P("nd_sign_arrow", "pk:fishv/p3/11,12,1,1", foot=[1, 1], keybg=True)
GULL = P("nd_gull", "pk:fishv/p4/14,1,1,1", block=False)
GULL_B = P("nd_gull_b", "pk:fishv/p4/12,2,1,1", block=False)
ROCK_A = P("nd_rock", "pk:fishv/p3/9,6,1,1", keybg=True)
ROCK_B = P("nd_rock_b", "pk:fishv/p3/13,3,1,1", keybg=True)
ROCK_C = P("nd_rock_c", "pk:fishv/p3/11,13,1,2", keybg=True)
BONES_S = P("nd_bones_s", "r21_027", foot=[1, 1], scale=0.5, block=False, layer="floor")   # кости по масштабу
ROWBOAT = P("nd_rowboat", "pk:fishv/p2/6,12,2,4", foot=[2, 3], block=False, layer="floor")
FERRY = P("nd_ferry", "pk:fishv/p4/12,4,4,2", foot=[4, 2], block=False, layer="floor", keybg=True)
SKIFF = P("nd_skiff", "pk:fishv/p4/12,6,4,2", foot=[4, 2], block=False, layer="floor", keybg=True)
NETS = P("nd_net_rack", "pk:fishv/p2/12,4,2,2", foot=[2, 1])                # вешала под сеть
CRATE_FISH = P("nd_crate_fish", "pk:fishv/p2/4,0,2,1", foot=[2, 1])
HUT = P("nd_fisher_hut", "pk:fishv/p4/12,8,2,3", foot=[3, 2], sight=True, scale=1.4, keybg=True)

# порт (wport): контейнеры, краны, тягачи, кнехты
CONT_R = P("nd_container_r", "pk:wport/wport_2_007", foot=[3, 2], sight=True)
CONT_B = P("nd_container_b", "pk:wport/wport_2_010", foot=[3, 2], sight=True)
CONT_G = P("nd_container_g", "pk:wport/wport_2_045", foot=[3, 2], sight=True)
TRUCK = P("nd_truck", "pk:wport/wport_1_000", foot=[2, 2], sight=True)
TRUCK_B = P("nd_truck_b", "pk:wport/wport_4_004", foot=[4, 2], sight=True)      # цистерна
TIRES = P("nd_tires", "pk:wport/wport_1_013", foot=[2, 1])
BARRELS = P("nd_barrels", "pk:wport/wport_1_055", foot=[2, 1], search="junk", title="бочки")
CRANE = P("nd_crane", "pk:wport/wport_3_045", foot=[2, 2], sight=True)           # кран-балка
JUNK = P("nd_junk", "pk:wport/wport_3_013", foot=[2, 1], search="junk", title="куча хлама")
CLEAT = P("nd_cleat", "pk:wport/wport_1_030", foot=[1, 1])                       # кнехт

# железная дорога (wrail): путь, вагоны, сцеп
TRACK = P("nd_track", "pk:wrail/p1/4,4,4,2", block=False, layer="floor")
WAGON = P("nd_freight", "pk:wrail/p1/10,12,2,1", foot=[2, 1], sight=True)        # платформа
WAGON_TILT = P("nd_wagon_tilt", "pk:wrail/p1/13,14,2,1", foot=[2, 1], sight=True)  # опрокинутая
SUITCASES = P("nd_suitcases", "pk:wrail/wrail_1_014", search="bag", title="чемоданы")

# улица (west / town50 / bazaar / destown)
BENCH = "bench_7"                                          # скамья лицом к камере
LANTERN_POST = "lamp_post"                                 # высокий уличный фонарь
LAMP_ST = P("nd_lamp_street", "pk:town50/town50_1_120", foot=[1, 1],
            light={"r": 190, "color": [255, 176, 96], "at": [0.5, 0.08]})   # фонарь 1950-х
FENCE_RAIL = P("nd_fence_rail", "pk:west/west_1_013", foot=[2, 1])              # звено по горизонтали
FENCE_V = P("nd_fence_v", "pk:west/west_1_015", foot=[1, 1])                    # звено вдоль севера—юга
FENCE_POST = P("nd_fence_post", "pk:west/west_1_014", foot=[1, 1])              # столб, угол
STAGECOACH = P("nd_stagecoach", "pk:west/west_1_012", foot=[6, 2], sight=True)  # крытая повозка
TROUGH = P("nd_trough", "pk:west/p1/12,3,2,1", foot=[2, 1])
WEST_SIGN = P("nd_signboard", "pk:west/p1/12,4,2,2", foot=[2, 1])
CACTUS = P("nd_cactus", "pk:west/p1/12,0,1,2", foot=[1, 1])
CACTUS_B = P("nd_cactus_b", "pk:west/p1/15,0,1,2", foot=[1, 1])
TUMBLE = P("nd_tumbleweed", "pk:west/west_1_004", block=False)
HAY = P("nd_hay", "pk:west/west_1_004", block=False)
FORGE = P("nd_forge", "pk:west/west_7_043", foot=[1, 1],
          light={"r": 120, "color": [255, 130, 60], "at": [0.5, 0.6], "flicker": 0.6})
HITCH = P("nd_hitch", "pk:west/west_7_017", foot=[2, 1])                        # коновязь
WELL = P("nd_well", "pk:west/west_7_024", foot=[1, 1])
PUMP = P("nd_pump", "pk:west/west_7_025", foot=[1, 1])
WAGON_COVER = P("nd_wagon_big", "pk:west/west_1_012", foot=[6, 2], sight=True)
SCALE = P("nd_scale", "pk:bazaar/bazaar_1_022", foot=[2, 1])                    # чашечные весы
CART = P("nd_cart", "pk:bazaar/bazaar_1_023", foot=[2, 1], sight=True)          # ручная тележка
TENT = P("nd_tent", "pk:destown/destown_3_004", foot=[3, 2], sight=True)        # шатёр путников
AWN_TENT = P("nd_tent_awning", "pk:destown/destown_3_011", foot=[4, 2], sight=True)
LAUNDRY = P("nd_laundry", "pk:wfarm/p3/0,0,4,3", foot=[4, 1], keybg=True)       # бельё на верёвке
HERB = P("nd_herb", "pk:wfarm/p1/0,8,2,2", foot=[2, 1], keybg=True)             # грядка с травами
GATE_BAR = "by_site_gate"                                  # шлагбаум-рогатка
BOARD = "x_board"                                          # доска объявлений
BOARD_S = "nd_sign_nofish"                                 # дощечка «не берём»

# мебель и мелочь (те же имена, что в интерьерах салуна и лавки)
BARREL_W = "barrel_wood"
CRATE_A = "crate"
CRATE_B = "crate_b"
SACK = "sack"
CHAIR = "chair"
TABLE = "table_2"
STOOL = "stool_1"
OUTHOUSE = "x_outhouse"
CABINET = P("nd_cabinet", "pk:west/west_2_110", sight=True, search="shelf", title="буфет")
CLOCK = P("nd_clock", "pk:west/west_2_019", sight=True)
SAFE = P("nd_safe", "pk:west/west_2_105", search="military", title="сейф")
BOOKS = P("nd_bookcase", "pk:west/west_2_116", sight=True, search="shelf", title="книжный шкаф")
TABLE_W = P("nd_table", "pk:west/west_2_000", foot=[2, 1])
POKER = P("nd_poker", "pk:west/west_2_020", foot=[2, 1])
POKER_BIG = P("nd_poker_big", "pk:west/west_8_043", foot=[3, 1])          # зелёный овал на 3 клетки
CARDS = P("nd_cards", "pk:west/west_8_082", block=False)                  # карты на столе
CHIPS = P("nd_chips", "pk:west/west_8_081", block=False)                  # фишки
WINDOW_W = P("nd_window", "pk:west/west_2_027", block=False)              # окно (настенное)
PLANT_W = P("nd_plant", "pk:west/west_2_031")                             # кадка с растением
PLANT_W2 = P("nd_plant_c", "pk:west/west_2_033")                          # вторая кадка
RUG_QUILT = P("nd_rug_quilt", "pk:west/west_2_062", block=False, layer="floor", foot=[2, 2])
FIREPLACE = P("nd_fireplace", "pk:west/west_2_010", foot=[2, 1],
              light={"r": 130, "color": [255, 150, 70], "at": [0.5, 0.7], "flicker": 0.4})
BAR_STOOLS = P("nd_bar_counter", "pk:west/west_2_108", foot=[4, 1])
PIANO = P("nd_piano", "pk:west/west_2_012", foot=[2, 1])
BED = P("nd_bed", "pk:west/west_2_005", foot=[2, 2])
STOVE = P("nd_stove", "pk:west/west_2_018")
QUILT_RUG = P("nd_quilt_rug", "pk:west/west_2_062", block=False, layer="floor", foot=[2, 2])  # коврик ≈2 м — по ширине кровати, без пересчёта пикселей
COOKSTOVE = P("nd_cookstove", "x_cookstove_flue", foot=[2, 1], title="плита")    # плита у стены — труба уходит в потолок (tools/make_stove_flue.py)
SKIN = P("nd_skin", "pk:west/west_1_004", block=False, layer="floor")

SAND = ["pk:desnat/p1/0,0,1,1", "pk:desnat/p1/1,0,1,1", "pk:desnat/p1/0,1,1,1"]   # песок под цвет пустыни
DIRT = ["noise:pk:destown/p2/4,0,1,1"]      # укатанный гравий улиц — бесшовный
PLANK = ["pk:seaport/seaport_f1_21"]
STONE = ["pk:seaport/seaport_f1_26"]
WATER = cells("mport/p1", [(8, 4), (9, 4), (10, 4), (11, 4), (8, 5), (9, 5), (10, 5), (11, 5)])
DEEP = WATER
SALOON_FLOOR = ["pk:seaport/seaport_f1_21"]
TILE = ["pk:hotel/hotel_f1_11", "pk:hotel/hotel_f1_12"]


def helpers(mk, lights):
    """place/pbox/oskin/ptable/swall/lamp/npc/enemy для карты mk (CityMap) и её списка света.

    Те же, что в tools/build_zzyzx.py: явно поставленный предмет обязан встать и остаться там, куда его
    поставили; не встал — ошибка с причиной («блок», «мягкий предмет», «резерв», «заслоняет»)."""
    def pwhy(name, x, y, blocked=None, soft=None, reserved=None):
        foot = mk.footprint(name, x, y)
        blocked = mk.blocked if blocked is None else blocked
        soft = mk.soft_obj if soft is None else soft
        reserved = mk.reserved if reserved is None else reserved
        why = []
        if any(c in blocked for c in foot):
            who = {}
            for c in foot:
                if c in blocked:
                    who[str(c)] = next((p[0] for p in mk.props if c in mk.footprint(p[0], p[1], p[2])), "вода/стена")
            why.append("блок: " + str(who))
        if any(c in soft for c in foot):
            why.append("мягкий предмет: " + str([c for c in foot if c in soft]))
        if any(c in reserved for c in foot):
            why.append("резерв")
        h = mk.hides(name, x, y)
        if h:
            why.append(f"заслоняет {h[0]} ({h[1]}, {h[2]})")
        if not why:
            why.append("put отказал: перекрыл бы проход или мягкий предмет под ним")
        why.append("земля: " + "".join(mk.ground[b][a] for a, b in foot))
        return f"«{name}» не встал в ({x}, {y}): " + "; ".join(why)

    def _undo(snap):
        n_props, n_conts, blocked, soft_obj, reserved = snap
        del mk.props[n_props:], mk.containers[n_conts:]
        mk.blocked, mk.soft_obj, mk.reserved = blocked, soft_obj, reserved
        mk._reach = None

    def place(name, x, y, **kw):
        """Явная расстановка: предмет обязан встать и остаться там, куда его поставили (logic.md §2)."""
        snap = (len(mk.props), len(mk.containers), set(mk.blocked), set(mk.soft_obj), set(mk.reserved))
        try:
            ok = mk.put(name, x, y, **kw)
        except AssertionError:                 # CityMap.put падает сам — считаем это отказом
            ok = False
        if ok and mk.props and mk.props[-1][1:3] == [x, y]:
            return True
        why = pwhy(name, x, y, blocked=snap[2], soft=snap[3], reserved=snap[4])
        _undo(snap)
        if os.environ.get("NEEDLES_SOFT") == "1":      # собрать все отказы разом, не падая на первом
            place.fails.append(why)
            print("  ОТКАЗ:", why)
            return False
        raise AssertionError(why)

    def pbox(name, x, y, title, loot, **kw):
        """Ящик с нужной добычей — как place(): не встал, так с причиной."""
        snap = (len(mk.props), len(mk.containers), set(mk.blocked), set(mk.soft_obj), set(mk.reserved))
        try:
            mk.box(name, x, y, title, loot, **kw)
        except AssertionError:
            _undo(snap)
            why = pwhy(name, x, y, blocked=snap[2], soft=snap[3], reserved=snap[4])
            if os.environ.get("NEEDLES_SOFT") == "1":
                place.fails.append(why)
                return False
            raise AssertionError(why) from None
        if mk.props[-1][1:3] == [x, y]:
            return True
        moved = mk.props[-1][1:3]
        _undo(snap)
        why = pwhy(name, x, y, blocked=snap[2], soft=snap[3], reserved=snap[4]) + f"; встал в ({moved[0]}, {moved[1]})"
        if os.environ.get("NEEDLES_SOFT") == "1":
            place.fails.append(why)
            return False
        raise AssertionError(why)

    def oskin(name, x, y):
        """Мелочь на земле, которую топчут (лужа, пятно): не блокирует, но и в стену не лезет."""
        if not mk.put(name, x, y, check=False) or mk.props[-1][1:3] != [x, y]:
            raise AssertionError(pwhy(name, x, y))

    def ptable(name, x, y, dx=0, dy=-34):
        """Мелочь на столешнице: на клетке мебели, поднята в глубину столешницы (logic.md §2)."""
        assert (x, y) in mk.blocked, f"«{name}» в ({x}, {y}): под ним нет стола"
        mk.props.append([name, x, y, dx, dy, 1 - dy])

    def swall(name, x, y0, dx=0, dy=-40):
        """Настенное — только на целой стене (logic.md §2а)."""
        fw, fh = _P.info(name)["foot"]
        cells = [(x + i, y0 + j) for i in range(fw) for j in range(fh)]
        assert all(c in mk.blocked for c in cells), f"«{name}» в ({x}, {y0}): там нет целой стены"
        mk.props.append([name, x, y0 + 1, dx, dy])
        mk.soft_obj.add((x, y0 + 1))
        mk._reach = None

    def facade(name, x, y, dx=0, dy=-74):
        """Фонарь на НАРУЖНОЙ стене: висит на фасаде над крыльцом, а ключ сортировки берётся
        по клетке перед стеной (7-й элемент "facade" в карте — src/townmap.py), иначе картинка
        уходит за фасад. y — клетка перед стеной: крыльцо, тротуар, платформа."""
        assert (x, y - 1) in mk.blocked, f"«{name}» в ({x}, {y}): за ней нет стены"
        assert (x, y) not in mk.blocked, f"«{name}» в ({x}, {y}): на клетке перед стеной стоит предмет"
        mk.props.append([name, x, y, dx, dy, 0, "facade"])
        mk._reach = None

    def lamp(x, y, r=130, color=(255, 176, 96), flick=0.03):
        """Потолочная лампа без картинки — только для интерьеров."""
        lights.append([x * 48 + 24, y * 48 + 24, r, list(color), flick])

    def npc(nid, x, y):
        why = f"NPC {nid} в ({x}, {y}) — клетка занята"
        if (x, y) in mk.blocked:
            if os.environ.get("NEEDLES_SOFT") == "1":
                place.fails.append(why)
                return False
            raise AssertionError(why)
        mk.npcs.append([nid, x, y])
        mk.reserve(x, y, x, y)

    def enemy(kind, x, y):
        why = f"{kind} в ({x}, {y}) — клетка занята"
        if (x, y) in mk.blocked:
            if os.environ.get("NEEDLES_SOFT") == "1":
                place.fails.append(why)
                return False
            raise AssertionError(why)
        mk.enemies.append([kind, x, y])
        mk.reserve(x, y, x, y)

    place.fails = []
    return place, pbox, oskin, ptable, swall, lamp, npc, enemy, facade


def river(m, x0, y0, x1, y1):
    """Река: клетки воды (код «~», непроходимы), у середины — глубже. Для карты моста."""
    m.water_codes = ("~", "≈")
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            m.ground[y][x] = "≈" if x0 + 2 < x < x1 - 1 else "~"
            m.blocked.add((x, y))
    m._reach = None


def fence_h(x0, x1, y, gaps=()):
    """Ограда по строке: звенья по две клетки, нечётный хвост — столбом."""
    x = x0
    while x <= x1:
        if x in gaps:
            x += 1
            continue
        if x + 1 <= x1 and (x + 1) not in gaps:
            place(FENCE_RAIL, x, y)
            x += 2
        else:
            place(FENCE_POST, x, y)
            x += 1


def fence_v(x, y0, y1, gaps=()):
    for y in range(y0, y1 + 1):
        if y in gaps:
            continue
        place(FENCE_POST if y in (y0, y1) else FENCE_V, x, y)


# ================================================================ Пристань
# Уличная карта выросла ×1.56 по каждой стороне: 72×50 → 112×78. Нидлс — последний город перед
# Невадой: с запада I-40, от неё Главная улица к переправе через Колорадо. Севернее — вокзал Санта-Фе
# с путями и брошенными вагонами, товарная пристань со складом речников; от перекрёстка на север
# уходит тракт к мосту Морроу, на нём — застава Речной стражи. Южнее Главной — церковь проповедника
# Эли, дома горожан, кладбище, стоянка тех, кто ждёт переправы, лодочная мастерская, рыбацкие хижины.
#
# Две цены на одну реку: паром Кейт — пять крышек, мост Морроу — пятьдесят. Кейт стоит у парома,
# стражник — у шлагбаума; на дощечке у воды обе цены рядом.
W, H = 112, 78
n = CityMap(city, "needles", "Нидлс: Пристань", W, H, start=(3, 46), seed=91, music="hub",
            world_pos=(2470, 1470))
n.floor_code("s", *SAND)
n.floor_code("t", *DIRT)
n.floor_code("w", "pk:fishv/p4/6,10,1,1", "pk:fishv/p4/6,11,1,1")   # доски: две полосы настила, без примеси
n.floor_code("~", *WATER)
n.floor_code("≈", *DEEP)
n.piers = ("w",)
n.water_codes = ("~", "≈")
n.paint("s", 0, 0, W - 1, H - 1)
place, pbox, oskin, ptable, swall, lamp, npc, enemy, facade = helpers(n, [])
n._near_scaled = lambda x, y, r=6: False     # поштучно: никаких «сдвинул рядом» — не встал, так с причиной


# ------------------------------------------------------------ грунт
# Утоптанная земля — только там, где по ней ходят (замечание автора 28.10): тропа-полоса от двери к улице,
# двор внутри забора (ровно по контуру, ни клеткой шире) и круг у костра. Пятен-клякс на песке нет:
# нет забора и дела — остаётся песок.

def yard(x0, y0, x1, y1):
    """Двор за оградой: грунт ровно внутри контура забора."""
    n.paint("t", x0, y0, x1, y1)


def trail(pts, width=1):
    """Тропа — полоса в шаг шириной по точкам, а не облако: от двери к улице, от ворот к делу."""
    n.tunnel("t", pts, width=width, wobble=0)


def worn(cx, cy, r=2.0, ry=None):
    """Утоптанный круг — там, где топчутся на месте: у костра, у горна, у стапеля."""
    n.blob("t", cx, cy, r, ry if ry is not None else r * 0.85, wobble=0.14)


# ------------------------------------------------------------ река и берег
def bank(y):
    """Первая клетка воды в строке y: берег Колорадо гуляет плавно, 92..96."""
    return int(round(94 + 2.0 * _m.sin(y / 7.0) + 1.0 * _m.sin(y / 2.7 + 1.5)))


for y in range(H):
    for x in range(bank(y), W):
        n.ground[y][x] = "≈" if x >= bank(y) + 4 else "~"
        n.blocked.add((x, y))
for y in range(4, 17):                                   # мыс с маяком выдаётся в реку на севере
    for x in range(bank(y), bank(y) + max(0, 4 - abs(y - 10))):
        n.ground[y][x] = "s"
        n.blocked.discard((x, y))
n.paint("a", 76, 12, 89, 31)                             # бетонный контейнерный двор товарной пристани
n._reach = None


def deck(x0, y0, x1, y1):
    """Дощатый настил поверх воды или песка: снова проходим."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            n.ground[y][x] = "w"
            n.blocked.discard((x, y))
    n._reach = None


def deck_to(x0, y0, x1, y1):
    """Настил до самой кромки воды: каждая строка тянется до bank(y)-1 — в настиле не остаётся
    песчаных дыр между досками и водой."""
    for y in range(y0, y1 + 1):
        deck(x0, y, max(x1, bank(y) - 1), y)


def quay(y0, y1, width=3):
    """Набережная вдоль воды: полоса досок у самой кромки, повторяет изгиб берега."""
    for y in range(y0, y1 + 1):
        deck(bank(y) - width, y, bank(y) - 1, y)


quay(18, 71)                                             # набережная вдоль воды, три клетки
for y in range(12, 32):                                  # товарная пристань: широкая полоса досок у воды
    deck(bank(y) - 4, y, bank(y) - 1, y)
deck(84, 42, 92, 50)                                     # площадка переправы
deck(90, 43, 104, 46)                                    # главный причал — паром Кейт
deck_to(82, 50, 95, 58)                                  # рыбный рынок — доски до самой воды
deck_to(86, 59, 92, 62)                                  # слип на воду
deck(90, 54, 100, 55)                                    # рыбацкие мостки
n._reach = None

# ------------------------------------------------------------ дороги
# I-40 не кончается на въезде: она идёт через весь город Главной улицей до самой набережной —
# асфальт с разметкой, а тротуары-мостки по сторонам остаются досками.
n.paint("a", 0, 44, 92, 47)                              # I-40 → Главная улица
for x in range(0, 92, 4):
    if n.ground[45][x] == "a" and n.ground[45][x + 1] == "a":
        n.ground[45][x] = n.ground[45][x + 1] = "h"      # разметка
n.exits = [(0, y) for y in range(44, 48)]
n.paint("w", 13, 42, 83, 43)                             # северный тротуар: доски
n.paint("w", 13, 48, 83, 49)                             # южный тротуар
n.paint("w", 84, 42, 92, 50)                             # площадка переправы — целиком доски
n.paint("t", 44, 0, 46, 41)                              # тракт на север, к мосту Морроу
n.paint("w", 44, 10, 46, 11)                             # переезд через пути — доски
n.paint("t", 30, 18, 31, 43)                             # переулок к кузне и задним дворам
n.paint("t", 66, 35, 67, 43)                             # проезд к товарной пристани
n.paint("t", 65, 50, 66, 51)                             # сход с тротуара на стоянку
n.paint("t", 15, 50, 16, 66)                             # проулок между кладбищем и церковью
n.paint("t", 79, 49, 80, 58)                             # к рыбному рынку с улицы
for zone in ((0, 44, 83, 47), (44, 0, 46, 11), (44, 12, 46, 43), (30, 18, 31, 43), (66, 35, 67, 43),
             (65, 50, 66, 51), (15, 50, 16, 66), (79, 49, 80, 58)):
    n.reserve(*zone)                                     # по проезжей части ничего не ставим
n.portal([(x, 0) for x in (44, 45, 46)], "needles_bridge", (5, 24), "Мост через Колорадо")

# ================================================================ I-40: въезд в город
# Трасса входит с запада и кончается там, где начинается утоптанная Главная улица. По обочинам — то,
# что осталось от придорожного городка: щит, мёртвый мотель, брошенная машина, сухие кусты.
n.paint("t", 0, 42, 12, 43)
n.paint("t", 0, 48, 12, 49)
place("r_billboard", 4, 41, allow_reserved=True)         # щит на въезде
place("r_car_wreck", 4, 50, allow_reserved=True)         # брошенная машина на обочине
place(WEST_SIGN, 9, 43, allow_reserved=True)             # доска «добро пожаловать»
place(CACTUS, 1, 40, check=False)
place(CACTUS_B, 2, 51, check=False)
place(TUMBLE, 6, 53, check=False)
place("r_dry_bush", 7, 40, check=False)
place("r_dry_grass", 11, 52, check=False)

# мёртвый мотель «Колибри»: дом с верандой за осевшей оградой, вывеска, сгоревшая машина постояльца.
# Двор не держится — ограда упала, огороженного пятака нет: по песку идёт только тропа от номеров к улице.
trail([(6, 30), (6, 31), (8, 31), (8, 43)])             # от двери первого номера — к обочине
place(HOUSE_W, 4, 26)                                    # тот самый дом с шестью номерами
place(HOUSE_C, 10, 28)                                   # соседняя хижина с заколоченным окном
trail([(11, 32), (11, 36), (8, 36)])                     # от второго номера — на ту же тропу
fence_h(4, 8, 31)                                        # остаток ограды: три звена и столб
place(WEST_SIGN, 5, 33, allow_reserved=True)             # вывеска мотеля на двух столбах
place("r_car_wreck", 9, 32, allow_reserved=True)
place("r_trash", 4, 32, allow_reserved=True)
place("r_dry_bush", 11, 26, check=False)
place(TUMBLE, 3, 34, check=False)

# прачечная Насти: корыта, бочки, верёвки с бельём, колонка; тут же сортир и поленница.
# Двор за низким плетнем, открыт только на улицу — по нему и вытоптано.
fence_v(3, 35, 41)                                       # плетень с запада
fence_h(4, 12, 35)                                       # и с севера
yard(4, 36, 12, 41)                                      # грунт ровно в ограде
place(LAUNDRY, 4, 39)                                    # бельё на верёвке поперёк двора
place(PUMP, 10, 36)                                      # колонка — вода для стирки
place(BARREL_W, 11, 37)
place(BARREL_W, 12, 37)
place(BUCKET, 9, 40)
place(CRATE_A, 12, 39)
place(OUTHOUSE, 11, 40)
place(PLANKS, 8, 41)
place(LANTERN_POST, 9, 36, allow_reserved=True)
place(SACK, 9, 38)

# ================================================================ Главная улица
# Северная сторона: салун, лавка, контора стражи. У каждого своё лицо — ширина, материал, вывеска,
# крыльцо со ступенями; портал стоит ровно под дверью (стрелок у дверей движок не рисует).
n.building(14, 30, 16, 12, "planks", south=(6,))         # салун «Последний паром»
n.portal([(20, 41), (21, 41)], "needles_saloon", (14, 18), "Салун «Последний паром»")
place("nd_steps", 20, 42)                                # ступени на тротуар — крыльцо
facade("nd_wall_lamp", 22, 42)                           # фонарь на стене, справа от двери
place("nd_sign_ferry", 15, 43, allow_reserved=True)      # вывеска на краю тротуара
place(LAMP_ST, 23, 43, allow_reserved=True)
place(LAMP_ST, 28, 43, allow_reserved=True)
place(HITCH, 18, 43, allow_reserved=True)                # коновязь у салуна
place(BARREL_W, 14, 42)
place(BENCH, 27, 42)                                     # скамья для тех, кто не дошёл до двери
place(CRATE_A, 13, 43, allow_reserved=True)
place(SACK, 24, 42)

n.building(33, 33, 10, 9, "brick", south=(4,))           # лавка «Всё для реки»
n.portal([(37, 41), (38, 41)], "needles_shop", (7, 12), "Лавка «Всё для реки»")
place("nd_steps", 37, 42)                                # крыльцо под дверью
facade("nd_wall_lamp", 41, 42)                           # фонарь на стене, справа от двери
place("nd_sign_shop", 34, 43, allow_reserved=True)
place(LAMP_ST, 40, 43, allow_reserved=True)
place(CRATE_A, 32, 42)                                   # товар у лавки
pbox(CRATE_B, 32, 43, "ящик у лавки", {"консервы": 2, "верёвка": 1, "крышки": 10})
place(ROPE, 36, 42)                                      # бухта верёвки у двери
place(NET, 34, 42)                                       # сеть — на просушку у двери
place(OARS, 33, 42)                                      # весло прислонено к стене
place(BARREL_W, 42, 43, allow_reserved=True)

n.building(48, 34, 10, 8, "concrete", south=(4,))        # контора Речной стражи — дверь заперта
place("nd_steps", 52, 42)                                # крыльцо
facade("nd_wall_lamp", 51, 42, dx=-4)                    # фонарь на стене, слева от двери
place("nd_sign_watch", 58, 43, allow_reserved=True)      # знак стражи на краю тротуара
place("x_flag_vt", 50, 42)                               # флаг стражи на крыльце
place(BENCH, 48, 43)                                     # скамья караульного
place(LAMP_ST, 57, 43, allow_reserved=True)
place("nd_board_watch", 55, 42)                          # своя доска конторы: «досмотр · груз по списку»

# южная сторона: церковь, дома горожан
n.building(19, 51, 12, 9, "concrete", north=(6,))        # церковь
n.portal([(25, 51), (26, 51)], "needles_church", (6, 15), "Церковь")
place("nd_steps", 25, 50)
place("nd_sign_church", 28, 50, allow_reserved=True)
place(LAMP_ST, 20, 49)
place(BENCH, 23, 49)
place(BENCH, 30, 49)
place(CRATE_A, 32, 50)

# ================================================================ церковный двор и могилы
# Ограда с трёх сторон, калитка со стороны улицы; за церковью — свежие маленькие могилы: дети пьют
# воду из реки (docs/story.md §9). Грунт — ровно внутри ограды, от тротуара до задней калитки.
fence_v(17, 50, 63)
fence_v(33, 50, 63)
fence_h(18, 32, 63, gaps=(24, 25))
yard(18, 50, 32, 62)                                     # церковный двор — по контуру ограды
trail([(24, 64), (24, 66), (17, 66)])                    # задняя калитка — на проулок у кладбища
place("x_cross", 22, 62)                                 # крест над свежими могилами
place("x_cross", 28, 62)
for x in (20, 24, 26, 30):
    place("x_grave", x, 62)                              # детские могилки — свежая земля
place("x_tombstone", 21, 60)
place("r_dry_grass", 29, 60, check=False)
place(LANTERN_POST, 18, 61, allow_reserved=True)         # фонарь у могил
place(BENCH, 19, 60)
place(BUCKET, 31, 55)
place(BUCKET, 32, 56)
place("x_board", 32, 49, allow_reserved=True)            # доска объявлений у церкви

# ================================================================ кладбище
# Старое кладбище западнее церкви: ограда, проход с тротуара, кресты вразброс, скамья, фонарь.
fence_v(3, 51, 66)
fence_v(14, 51, 66)
fence_h(4, 13, 51, gaps=(8, 9))
fence_h(4, 13, 66)
yard(4, 52, 13, 65)                                      # внутри ограды
n.paint("t", 8, 50, 9, 50)                               # протоптано от калитки к тротуару
for x, y, k in ((5, 54, "x_cross"), (8, 54, "x_tombstone"), (11, 54, "x_cross"), (5, 57, "x_tombstone"),
                (9, 57, "x_grave"), (12, 57, "x_cross"), (4, 60, "x_grave"), (7, 60, "x_tombstone"),
                (11, 60, "x_grave"), (6, 63, "x_cross"), (10, 63, "x_grave"), (13, 60, "x_cross"),
                (8, 65, "x_grave")):
    place(k, x, y)
place(BENCH, 4, 64)
place(LANTERN_POST, 13, 64, allow_reserved=True)
place("r_dry_grass", 6, 62, check=False)
place("r_bones", 12, 65, check=False)

# ================================================================ дома горожан
# Три дома 4×4 южнее улицы; у каждого свой огороженный двор с делом: у рыбака — сети и верша,
# у лодочника — лодка на козлах и смола, у третьего — огород. Дворы выходят в два прохода,
# по ним и протоптано от дверей к тротуару.
# двор рыбака
fence_v(36, 54, 59)
fence_v(42, 54, 59, gaps=(56,))
fence_h(37, 41, 59)
yard(37, 55, 41, 58)
trail([(42, 56), (43, 56), (43, 50)])
place(HOUSE_T, 37, 51)                                   # 37..40 × 51..54
place("nd_steps", 38, 55)
place(NETS, 37, 57)                                      # вешала с сетью
place(NET, 40, 57)                                       # сеть на земле — не блокирует
place(CRABPOT, 37, 55)                                   # верша у стены
place(CRATE_FISH, 38, 58, check=False)
place(BUCKET, 37, 58)
place(OARS, 40, 58)
# двор лодочника
fence_v(44, 55, 59)
fence_v(48, 54, 59, gaps=(56,))
fence_h(45, 47, 59)
yard(45, 55, 47, 58)
trail([(48, 56), (49, 56), (49, 50)])
place(HOUSE_W2, 44, 51)                                  # 44..47 × 51..54
place("nd_steps", 45, 55)
place(BOAT_B, 45, 56, force=True)                        # днищем вверх на подкладках
place("barrel_lying_a", 45, 57)                          # подпёрли бочками — их же катают на спуск
place("barrel_lying_b", 46, 57)
place(BARREL_W, 47, 55)                                  # смола
place(ROPE, 47, 58)                                      # бухта верёвки — конопатить швы
# двор с огородом
fence_v(54, 57, 61)
fence_h(50, 53, 61)
yard(50, 57, 53, 60)
trail([(49, 56), (49, 60)])                                # проход между дворами
place(HOUSE_W, 50, 53)                                   # 50..53 × 53..56
place("nd_steps", 51, 57)
place("x_garden", 50, 60)                                # огород — вдоль южного плетня
place(HERB, 52, 60)                                      # грядка с травами
place(BUCKET, 52, 58)
place(SACK, 51, 59)
place(BARREL_W, 53, 58)

# ------------------------------------------------------------ колодец за дворами (полоса y61..66)
# Речная вода несёт лихорадку (за церковью — детские могилы), поэтому и дворы горожан, и табор берут воду
# здесь: колодец с крышкой, корыто, ведро. Полоса песка живёт одной дорогой — две тропы сходятся к колодцу.
trail([(49, 60), (49, 62), (47, 63)])                    # от прохода между дворами к колодцу
trail([(46, 64), (46, 66), (43, 68), (40, 71), (36, 72), (33, 73)])   # и вниз, к костру табора
place(WELL, 46, 63)                                      # колодец: сюда ходят и дворы, и табор
place(TROUGH, 44, 64)                                    # корыто — напиться и постирать
place(BUCKET, 47, 64)                                    # ведро на земле у сруба
place(ROPE, 48, 64)                                      # бухта верёвки для бадьи

# ================================================================ стоянка ожидающих
# Те, кому не хватает пяти крышек и кто не пойдёт на мост, живут тут неделями: две кучки шатров вокруг
# своих костров, сквозной проход между ними, доска с очередью и бельё на верёвке. Грунт — круги у огня
# и проход, остальное песок.
trail([(65, 50), (65, 61)])                              # сквозной проход с улицы к южным воротам
trail([(65, 57), (61, 57)])
worn(60, 57, 1.3)                                        # круг у западного костра
worn(69, 58, 1.2)                                        # круг у котла
place(WAGON_COVER, 57, 51)                               # фургон без колёс, стоит у самой улицы
place(TENT, 56, 54)
place("campfire", 60, 57)                                # костёр — свет и люди
place(TABLE, 62, 56)
place(STOOL, 61, 56)
place(LAUNDRY, 57, 58, allow_reserved=True)              # бельё на верёвке
place(BENCH, 58, 60)
place(SACK, 63, 55)
place(CRATE_B, 56, 57)
place(BUCKET, 61, 58)
place(TENT, 69, 51)
place(AWN_TENT, 71, 55)
place("x_cauldron", 69, 58)                              # котёл на всю стоянку
place(BENCH, 72, 58)
place("nd_board_queue", 67, 60)                          # список очереди на паром
place(SACK, 69, 60)
place(CRATE_B, 70, 60)
place(BARREL_W, 75, 54)
place(SACK, 74, 59)
place(LANTERN_POST, 76, 52, allow_reserved=True)
fence_h(56, 76, 61, gaps=(65, 66))

# ================================================================ пристань и паром
# Главный причал: доски поверх воды, кнехты, канат; у южной кромки — «Упрямая Мэри», на досках —
# Мамаша Кейт. Рядом ящики, якорь, скамья и дощечка с ценами.
for x in (91, 95, 99, 103):
    place(CLEAT, x, 46)
place(ROPE, 92, 45)
place(CRATE_A, 93, 46)
pbox(CRATE_B, 92, 44, "ящик у причала", {"верёвка": 2, "вяленое мясо": 1, "крышки": 6})
place(ANCHOR, 91, 45)
place("r_streetlamp", 89, 42, allow_reserved=True)
place("r_streetlamp", 101, 43, allow_reserved=True)
place(BENCH, 94, 43)
place("nd_board_prices", 85, 42)
place(FERRY, 97, 47, force=True)                        # «Упрямая Мэри» у причала
place(ROWBOAT, 103, 47, force=True)
place(SKIFF, 95, 49, force=True)
place(BUOY, 93, 48, check=False)
place("nd_charred_boat", 86, 45)                        # обгоревший остов лодки Кейт
place("nd_bones_s", 88, 45, check=False)                 # птичьи кости под настилом — по масштабу
place(RAIL_PIER, 89, 46)
place(RAIL_PIER, 94, 46)
place(CRATE_A, 101, 44)                                  # груз к парому
place(ROPE, 99, 44)
place(BENCH, 103, 44)                                    # скамья на конце причала

# ================================================================ рыбный рынок
# Рыба приходит на настил с рыбацких мостков: прилавки лицом к покупателю, весы, бочки, сеть на
# просушке. На отдельном столике — светящийся карп и дощечка «не берём».
for name, x, y in ((FISH_STALL, 84, 51), (FISH_STALL_B, 87, 51), (MEAT_STALL, 90, 51)):
    place(name, x, y)
place(FISH_TABLE, 84, 52)
place(SCALE, 86, 53)
pbox(BARREL, 91, 52, "бочка с рыбой", {"вяленое мясо": 2})
place(CRATE_FISH, 82, 53)
place(NET, 89, 52)
place(NETS, 82, 57)
place(CRATE_A, 88, 55)
place("nd_glow_fish", 86, 55)                           # светящаяся рыба на доске
place("nd_sign_nofish", 87, 55)                         # «не берём»
place("r_streetlamp", 91, 50, allow_reserved=True)
place("r_streetlamp", 89, 57, allow_reserved=True)
for x, y in ((84, 56), (88, 57)):
    place(GULL if x % 2 else GULL_B, x, y, check=False)
place(CRATE_B, 90, 53)
place(OARS, 85, 57)

# ================================================================ лодочная мастерская
# Слип на воду, перевёрнутый корпус на козлах, смола, доски, вёсла, сеть на вешалах.
place(SHED, 78, 60)
place(BOAT, 87, 61, force=True)                          # корпус на слипе
place(PLANKS, 84, 60)
place(BARREL_W, 83, 62)
place(OARS, 80, 62)
place(CRATE_A, 81, 63)
place(NET, 79, 63)
place("r_streetlamp", 82, 59, allow_reserved=True)
place(NETS, 85, 63)

# ================================================================ рыбацкие хижины
# Южный берег: две хижины на песке, вытащенные лодки, сети, верша, костёр, сушёная рыба.
place(HUT, 79, 68)
place(HUT, 84, 69)
place(ROWBOAT, 88, 70, force=True)
place(WRECK, 86, 73, force=True)                         # брошенный корпус на песке
place(FISH_RACK, 81, 71)
place(FISH_RACK_B, 85, 72)
place(CRABPOT, 82, 66)
place(NET, 82, 70)
place(BARREL_W, 78, 71)
place("x_fire_barrel", 89, 72)
place(BOAT_B, 90, 69, force=True)                        # вторая лодка у хижин
place("r_streetlamp", 89, 67, allow_reserved=True)

# ================================================================ баржа ниже по течению
# Армейская баржа с бочками стоит ниже переправы; из проржавевшей бочки в воду уходит след.
place("nd_barge", 97, 64, force=True)
place(SKIFF, 92, 67, force=True)
place(GULL, 92, 63, check=False)

# ================================================================ вокзал Санта-Фе и пути
# Вокзал — кирпичный, лицом на платформу; впереди доски платформы, за ними пути. На платформе
# расписание поезда 24.10.2077, который не пришёл, чемоданы и скамьи.
n.paint("w", 16, 8, 42, 9)                               # платформа
n.building(24, 2, 16, 6, "brick", south=(8,))
n.portal([(32, 7), (33, 7)], "needles_depot", (9, 18), "Вокзал Санта-Фе")
place("nd_steps", 32, 8)                                 # ступени к двери вокзала
facade("nd_wall_lamp", 34, 8, dy=-80)                    # фонарь на стене вокзала, над платформой
place("nd_sign_station", 23, 9, allow_reserved=True)     # вывеска станции
place("nd_board_train", 29, 9, allow_reserved=True)      # расписание: 24.10.2077 — не пришёл
place(BENCH, 18, 8)
place(BENCH, 38, 8)
place(SUITCASES, 35, 8)
place(SUITCASES, 40, 8)
place(LAMP_ST, 16, 9, allow_reserved=True)
place(LAMP_ST, 41, 9, allow_reserved=True)
place(CRATE_A, 21, 9)
for name, x, y in [(TRACK, x0, 10) for x0 in list(range(-3, 44, 4)) + list(range(48, 92, 4))]:
    n.props.append([name, x, y])                          # путь — плоская земля, кладём напрямую
place(WAGON, 52, 10)
place(WAGON, 56, 10)
place(WAGON_TILT, 62, 10)
place(WAGON, 68, 10)
place(WAGON, 84, 10)                                     # брошенный вагон у самого тупика
place("nd_buffer", 92, 10, allow_reserved=True)          # путь кончается упором, а не обрывом
place("r_dry_grass", 60, 11, check=False)
place("r_logs", 50, 11, check=False)
# водокачка у путей и запас шпал — станция, которая когда-то поила паровозы
place("r_water_tower_tall", 12, 6)
place(PLANKS, 14, 11)
place(PLANKS, 16, 11)
place(BARREL_W, 18, 11)
place(CRATE_A, 10, 11)
place("r_dry_bush", 8, 9, check=False)

# ================================================================ кузня Устина
# Открытый двор у переулка: горн, вода для закалки, коновязь, телега с железом. Дело одно — кузня,
# поэтому всё стоит вокруг горна, а середина двора свободна.
trail([(29, 21), (24, 21)])                              # от переулка к горну
place(FORGE, 20, 20)                                     # горн
place(BARREL_W, 21, 20)                                  # бочка с водой для закалки
place(CRATE_A, 19, 20)                                   # ящик с заготовками
place(HITCH, 24, 21)                                     # коновязь: ждут, пока подкуют
place(CART, 19, 24)                                      # телега с железом
place("planks", 22, 24)                                  # доски под заказ
place("r_barrels", 25, 23)
place("firewood", 18, 22)                                # дрова для горна
place(LANTERN_POST, 27, 19, allow_reserved=True)
place("r_dry_bush", 16, 26, check=False)

# ================================================================ застава на тракте к мосту
# Шлагбаум поперёк западной половины тракта, мешки по краю полосы, прожектор на столбе, доска
# с правилами. Здесь проверяют всех, кто идёт с моста, — и здесь же пропускают белые фургоны.
# Дело одно — досмотр: стол с весами у фургона, середина проезда свободна.
trail([(44, 30), (38, 30)])                              # с тракта к фургону
worn(40, 27, 1.2, 1.0)                                   # у стола, где пишут опись
place(GATE_BAR, 44, 38, allow_reserved=True)             # шлагбаум
place("r_sandbags", 43, 36)                              # мешки по краю полосы
place("r_sandbags_b", 43, 40)
place("r_streetlamp", 43, 34)                            # прожектор на столбе
place(TRUCK_B, 38, 30)                                   # белый фургон «Детей Единства» — без досмотра
place(TABLE, 39, 27)
place(STOOL, 38, 27)
place(SCALE, 40, 28)                                     # весы у стола
place(CRATE_B, 41, 26)
place(SACK, 41, 29)
place(BOARD, 36, 25)                                     # правила досмотра на столбах
place(CRATE_A, 59, 38)
place(BUCKET, 43, 41)
place(LANTERN_POST, 43, 21, allow_reserved=True)

# ================================================================ склад речников и товарная пристань
# Склад стоит у самой товарной пристани: ворота — на бетонный двор с контейнерами, за двором —
# узкая полоса досок у воды, где швартуются баржи. Контейнерный двор и грузовик — на земле.
n.building(76, 20, 12, 7, "metal", south=(4,))           # склад: 76..87 × 20..26, ворота в южной стене
place("nd_steps", 80, 27)                                # ступени из ворот на двор
place(CRATE_A, 77, 27)                                   # груз у ворот
pbox(CRATE_A, 85, 27, "ящик со склада", {"верёвка": 2, "патроны": 6, "крышки": 12})
place(TRUCK, 77, 29)                                     # тягач на земле у ворот, не на настиле
place(BARRELS, 87, 28)
place(TIRES, 84, 30)
place(BOARD, 73, 19)                                     # доска склада: что принято, что ждёт баржу
for name, x, y in ((CONT_R, 78, 13), (CONT_B, 82, 13), (CONT_G, 86, 13),
                   (CONT_B, 78, 17), (CONT_R, 82, 17), (CONT_G, 86, 17),
                   (CONT_R, 82, 28)):
    place(name, x, y)
place(CRANE, 88, 22)                                     # кран-балка у воды
place(PLANKS, 87, 12)
place(JUNK, 84, 12)
place(CRATE_A, 89, 27)
place(CLEAT, 95, 16)                                     # кнехты на полосе у воды
place(CLEAT, 92, 24)
place(CLEAT, 91, 30)
place(LAMP_ST, 75, 13)
place(LAMP_ST, 75, 31)

# ================================================================ колодец и доска объявлений
place(WELL, 58, 48)                                      # колодец городской
place(BENCH, 60, 49)
place(TROUGH, 56, 48)
place(LAMP_ST, 62, 48, allow_reserved=True)
place(BOARD, 43, 50, allow_reserved=True)                # доска объявлений у лавки — у её двери
place(BARREL_W, 55, 49)
place(CRATE_A, 63, 49)

# уличная жизнь: фонари через равные промежутки, коновязи, повозка у обочины, лужи в колее
for x in (26, 46, 66, 74, 84):
    place(LAMP_ST, x, 42, allow_reserved=True)
for x in (36, 50, 66, 80, 88):
    place(LAMP_ST, x, 49, allow_reserved=True)
place(STAGECOACH, 24, 44, allow_reserved=True)           # дилижанс у северного края улицы
place(WEST_SIGN, 12, 42, allow_reserved=True)            # доска «ГЛАВНАЯ УЛИЦА»
place(HITCH, 44, 49, allow_reserved=True)
place(HITCH, 46, 49, allow_reserved=True)
place("r_trash", 72, 48, check=False)
place("x_puddle", 20, 47, check=False)                   # лужа в колее
place("x_puddle", 56, 47, check=False)

# ================================================================ маяк на мысу
place(LIGHTHOUSE, bank(10) + 1, 9, force=True)
place(ROCK_A, bank(8) - 2, 13)
place(ROCK_B, bank(12) + 1, 12, force=True)
place(ROCK_C, bank(10), 10, force=True)
place(CRATE_A, bank(10) - 1, 13)
place(BARREL_W, bank(10) - 3, 13)
place("r_streetlamp", bank(10) - 3, 12, allow_reserved=True)
place("r_dry_bush", bank(7) - 1, 7, check=False)

# ================================================================ пустошь по краям
# Не свалка, а редкие кучки: кактус, сухой куст, камни, кости — там, где им и положено быть.
for cx, cy, pair in ((2, 12, (CACTUS, "r_dry_bush")), (1, 68, (CACTUS, "r_rocks")),
                     (1, 58, (CACTUS_B, "r_dry_bush"))):
    for i, nm in enumerate(pair):
        place(nm, cx + i, cy + (i % 2), check=False)
for x, y in ((1, 20), (1, 33), (2, 61), (52, 63), (58, 64)):
    place(TUMBLE, x, y, check=False)

# ================================================================ конюшня с загоном (северо-восток)
# Лошади для переправы и для тех, кто едет дальше: конюшня с воротами, жердяной загон, сено в тюках,
# колода-поилка, телега. Хозяин держит тут и лошадей тех, кто ушёл на мост пешком, — с него и корм.
# Грунт: протоптанная полоса от ворот конюшни к воротам загона и сам загон внутри жердей.
trail([(60, 20), (60, 22), (68, 22), (68, 25)])          # от ворот конюшни к воротам загона
yard(59, 24, 74, 27)                                     # загон — ровно внутри жердей
place(STABLE, 59, 15)                                    # 59..62 × 15..18
place("nd_steps", 60, 19)                                # сход из ворот во двор
place(HITCH, 64, 17)                                     # коновязь у стены конюшни
place(TROUGH, 65, 18)                                    # колода-поилка (её набирают из бочки)
place(BARREL_W, 63, 20)
place(BUCKET, 64, 20)
place(HAY, 59, 21)                                       # сено в тюках у стены
place(HAY, 61, 21)
place(CART, 66, 21)                                      # телега под сено
place(LANTERN_POST, 58, 21, allow_reserved=True)
fence_v(58, 23, 28)
fence_h(59, 74, 23, gaps=(68, 69))                       # ворота загона — со стороны проезда
fence_v(75, 23, 28)
fence_h(59, 74, 28)
for x, y in ((63, 26), (67, 27), (72, 26)):
    place(HAY, x, y)
place(TROUGH, 60, 27)
place(BARREL_W, 59, 27)
place("r_trash", 70, 26, check=False)                    # навоз и объедки в загоне

# ================================================================ огороды у прачечной (северо-запад)
# Полив из реки и из колонки: грядки за низким плетнем, бочки, корзины; между грядками — тропа
# к прачечной, где Настя стирает на весь город. Огород закрыт плетнем со всех сторон — потому
# и земля внутри вытоптана, и только там.
fence_h(3, 15, 14)
fence_v(3, 15, 22)
fence_v(15, 15, 22)
fence_h(3, 15, 23, gaps=(9, 10))
yard(4, 15, 14, 22)
trail([(9, 24), (9, 22)])                                # от калитки к грядкам
for x, y in ((4, 16), (7, 16), (10, 16), (13, 16), (4, 20), (7, 20), (10, 20), (13, 20)):
    place(HERB, x, y)
place(BARREL_W, 13, 17)                                  # бочка с водой для полива
place(BUCKET, 14, 18)
place(CRATE_A, 4, 21)
place(SACK, 6, 22)
place("r_dry_grass", 9, 22, check=False)
place("nd_hitch", 1, 17)                                 # колышек, к которому привязан осёл (осла нет)

# ================================================================ двор задержанного груза (центр севера)
# За колючей оградой стража держит то, что сняли с фургонов и с барж: ящики с описью, бочки,
# мешки; стол с описью под фонарём — тут дежурят по очереди. Двор закрыт с четырёх сторон,
# ворота — с юга, и грунт вытоптан ровно внутри ограды.
fence_v(47, 13, 22)
fence_v(57, 13, 22)
fence_h(48, 56, 13)
fence_h(48, 56, 22, gaps=(51, 52))
yard(48, 14, 56, 21)
trail([(51, 23), (51, 25)])                              # от ворот — на плац стражи
pbox(CRATE_A, 50, 15, "задержанный ящик", {"патроны": 8, "крышки": 15, "бинт": 1})
place(CRATE_B, 53, 15)
place(BARRELS, 55, 15)
place(SACK, 55, 17)
place(BARREL_W, 49, 18)
place(TABLE, 52, 19)
place(STOOL, 51, 19)
place(BOARD, 48, 20)
place("x_sandbags", 53, 20)
place(LANTERN_POST, 49, 14, allow_reserved=True)

# ================================================================ свалка (юг, за кладбищем)
# Городская свалка у края: то, что не сгнило и не ушло в реку. Кучи разобраны по сортам — металл,
# шины, доски, техника, — а между ними одна тропа: по ней ходят сборщики с тачкой.
# Двора тут нет и забора нет — песок, вытоптан только проход.
trail([(16, 67), (13, 70), (10, 72), (7, 74), (5, 76)])  # тропа с проулка через свалку к навесу
place("metal_sheets", 5, 69)                             # металл: листы искореженные
place("metal_sheets_b", 7, 69)
place("pile_scrap", 9, 69)                               # скрап
place("pile_appliances", 15, 70)                         # техника: холодильники и стиральные
place("pile_tires", 12, 71)                              # шины
place("pile_tires_cans", 14, 72)
place("r_barrels", 12, 74)
place("r_planks", 5, 73)                                 # доски — то, что не сгнило
place("plank_block", 7, 74)
place("r_car_wreck", 4, 72, allow_reserved=True)         # остов машины, сданный на металл
place("r_bones", 2, 76, check=False)
place("r_trash", 12, 68, check=False)
place(OUTHOUSE, 17, 70)
place("r_barrels", 16, 74)
place("r_burning_rubble", 10, 76, allow_reserved=True)   # свалка ещё тлеет
# навес сборщика: стол под ржавой крышей, весы, мешки — сюда несут сдавать
place("shelter_a", 13, 76)
place(SCALE, 16, 76)
place(SACK, 12, 75)
place(BUCKET, 17, 75)

# ================================================================ табор ожидающих (юг)
# Те, кому не хватает на паром и кто не пойдёт на мост, живут тут неделями: три костра, шатры кучками,
# фургон без колёс, котёл, сушилка, загончик для козы. Свой маленький город у самой воды — и он живёт
# не вокруг площади, а вокруг огня.
trail([(16, 68), (21, 68), (25, 70)])                    # от свалки к первому костру
trail([(25, 70), (29, 73), (33, 73)])                    # костёр — костёр
trail([(25, 70), (22, 76)])                              # к котлу у края
worn(25, 70, 1.3)                                        # утоптанный круг у первого костра
worn(33, 73, 1.3)                                        # у второго
worn(22, 76, 1.2)                                        # у котла
place(TENT, 21, 67)                                      # шатёр первой кучки
place("r_tent_beige", 26, 68)
place("x_fire_barrel", 25, 70)
place(BENCH, 23, 71)
place(AWN_TENT, 29, 70)                                  # навес второй кучки
place("campfire", 33, 73)
place(WAGON_COVER, 34, 75)                               # фургон, с которого сняли колёса
place("x_cauldron", 22, 76)                              # котёл на весь табор
place(LAUNDRY, 24, 76, allow_reserved=True)              # верёвка с бельём
place(CART, 28, 74)
place(TABLE, 31, 76)
place(STOOL, 30, 76)
place("pile_bags", 30, 68)                               # мешки со скарбом
place(SACK, 23, 72)
place(CRATE_B, 27, 73)
place(FISH_RACK, 37, 74)                                 # сушилка с рыбой
place(LANTERN_POST, 40, 72, allow_reserved=True)
# загончик для козы: жерди в четыре столба, внутри сено и поилка; козы нет — увели на паром
fence_h(36, 40, 67)
fence_v(36, 68, 70)
fence_v(40, 68, 70)
fence_h(37, 39, 70, gaps=(39,))
place(HAY, 37, 68)
place(TROUGH, 37, 69)
place(BUCKET, 38, 68)

# ================================================================ лодочный двор (юг-восток)
# За мастерской — работа, а не склад: корпус на козлах, смола варится в котле, стружка под пилой,
# сети на вешалах. Грунт вытоптан только у стапеля и у котла.
trail([(43, 66), (46, 68), (50, 70)])                    # от мастерской вниз, к стапелю
worn(53, 71, 1.3)                                        # у стапеля и котла
place("crossed_planks", 50, 69, check=False)             # козлы под корпусом
place(BOAT_B, 51, 70, force=True)                        # лодка на стапеле
place("crossed_planks", 53, 69, check=False)
place("x_cauldron", 55, 72)                              # смола варится
place(BARREL_W, 56, 72)                                  # смола в бочке — на конопатку
place("wood_debris", 53, 72, check=False)                # стружка
place("tool_rack", 57, 70)                               # инструмент у стапеля
place(PLANKS, 44, 68)
place(PLANKS, 47, 68)
place(WRECK, 44, 72)                                     # старый корпус, который всё ещё чинят
place(NETS, 58, 68)                                      # сеть на вешалах
place(CRATE_A, 61, 74)
place(NET, 48, 74)
place("nd_oar_one", 60, 71)

# ================================================================ плотбище (юг, за лодочным двором)
# Ниже мастерской вяжут плоты и пилят лес: навес над ямой с пилой, штабеля брёвен и досок,
# опилки под пилой, телега под погрузку. Отсюда лес уходит вниз по реке.
# Грунт — тропа через двор и пятак у пилы.
trail([(64, 66), (67, 70), (71, 72), (75, 74)])
place(HOUSE_C, 66, 67)                                   # сарай без двери: пилорама
place("shelter_b", 70, 70)                               # навес над ямой с пилой
place("crossed_planks", 71, 72, check=False)             # козлы, на которых держат бревно
place("wood_debris", 69, 72, check=False)                # опилки и стружка
place("wood_debris", 71, 71, check=False)
place("r_logs", 73, 67, check=False)
place("r_logs_b", 75, 68, check=False)
place("r_planks", 74, 70)                                # штабель досок на плоты
place(CART, 73, 74)                                      # телега под брёвна
place(BARREL_W, 65, 71)
place(SACK, 76, 72)
place("r_dry_grass", 77, 76, check=False)
place(LANTERN_POST, 64, 68, allow_reserved=True)
place(PLANKS, 58, 70)                                    # штабель между двором и плотбищем
place("r_dry_grass", 56, 75, check=False)

# задворки у переулка: сухая трава, лужа после дождя, старая бочка — полоса между переулком и плацем.
# Забора тут нет и дела нет, поэтому и грунта нет: песок, а по нему только переулок.
place(BARREL_W, 33, 21)
place("r_dry_grass", 32, 26, check=False)
place("x_puddle", 33, 30, check=False)
place("r_trash", 32, 32, check=False)

# ================================================================ станционный склад (север, за путями)
# Станция топилась дровами и шпалами: штабеля под открытым небом, шпалы в накат, угольная яма,
# весы и ручная тележка. Запас, который никто не пересчитывал с 2077-го. Дело одно — топливо,
# поэтому всё стоит вдоль путей, а середина двора пустая.
trail([(30, 18), (30, 14), (40, 14)])                    # с переулка — вдоль штабелей к весам
place("planks", 17, 13)                                  # штабель досок
place("plank_block", 20, 13)                             # шпалы в накат
place("r_planks", 23, 13)                                # доски, снятые с вагона
place("planks", 26, 13)
place("firewood", 29, 13)                                # бревна на растопку
place(JUNK, 37, 14)                                      # угольная яма
place(SCALE, 35, 15)                                     # весы: уголь отпускали на вес
place(CART, 33, 16)                                      # тачка, которой уголь возят
place(BARRELS, 40, 16)
place(SACK, 38, 17)
place("r_trash", 42, 13, check=False)
place("r_dry_grass", 25, 17, check=False)

# ================================================================ плац и задний двор стражи
# За конторой — двор, где стража строится перед сменой: мешки, мишени на столбах, стол для чистки
# оружия, поленница и сортир. Сюда не заходят ни рыбаки, ни путники. Середина плаца пустая —
# на ней и строятся, поэтому всё лишнее стоит у стены конторы.
trail([(48, 25), (56, 25)])                              # переход от ворот задержанного груза
trail([(52, 25), (52, 33)])                              # и вниз, к задней стене конторы
place("x_sandbags", 49, 26)
place("x_sandbags", 51, 26)
place(CRATE_A, 55, 25)
place(BARREL_W, 56, 26)
place(TABLE, 51, 32)                                     # стол для чистки оружия — у стены
place(STOOL, 50, 32)
place(PLANKS, 48, 32)
place(OUTHOUSE, 57, 31)
place(BUCKET, 55, 31)
place(LANTERN_POST, 47, 33, allow_reserved=True)

# ------------------------------------------------------------ водопой у конторы (проулок x58..59)
# Лошади тех, кто пришёл в контору за пропуском или ждёт досмотра, стоят в глухом проулке у её восточной
# стены, а не на плацу: коновязь, колода-поилка, ведро и клок сена. Протоптано от тротуара.
trail([(59, 42), (59, 40)])                              # от тротуара в проулок
place(HITCH, 58, 36)                                     # коновязь у стены конторы
place(TROUGH, 58, 39)                                    # поилка: воду носят из городского колодца
place(HAY, 58, 41, check=False)                          # сено, пока хозяин внутри

# ================================================================ топливный двор у переправы
# Дрова и уголь для пароходов и для города: поленницы, бочки со смолой, телега. Проезд к товарной
# пристани (x66..67) остаётся свободным — по нему и возят.
place("planks", 61, 33)
place("plank_block", 63, 33)
place("firewood", 61, 35)
place(BARRELS, 69, 33)
place(BARREL_W, 72, 34)
place(CART, 62, 38)
place("plank_block", 70, 36)                             # штабель шпал — под пароход
place(JUNK, 73, 37)                                      # угольная куча
place(BARRELS, 64, 40)                                   # бочки со смолой и маслом
place("r_logs", 75, 39, check=False)
place(HAY, 62, 41)
place(CRATE_B, 69, 42)
place("r_dry_grass", 73, 41, check=False)
place(LANTERN_POST, 60, 35, allow_reserved=True)

# ================================================================ сетевой двор у рынка
# Сети вяжут и сушат тут, а не на прилавке: вешала в два ряда, бочки со смолой, вёсла, корзины.
# Дело одно — сети, поэтому всё стоит у вешал, а проход от рынка свободен.
trail([(80, 42), (80, 32)])                              # с рынка наверх, к вешалам
place(NETS, 79, 33)
place(NETS, 83, 32)
place(FISH_RACK, 87, 32)
place(BARREL_W, 80, 34)
place(OARS, 82, 34)
place(ROPE, 84, 34)
place(CRATE_FISH, 88, 33)
place(TABLE, 86, 37)                                     # стол, на котором вяжут сеть
place(STOOL, 85, 37)                                     # табурет сетивщика
place(CRABPOT, 81, 37)                                   # верша в работе
place(NET, 79, 40)
place(CRABPOT, 83, 40)
place(CRATE_A, 90, 40)
place(LANTERN_POST, 78, 34, allow_reserved=True)

# ------------------------------------------------------------ жители
npc("kate", 96, 46)                    # на причале, у сходни парома
npc("fisher_joe", 94, 54)              # на рыбацких мостках
npc("morrow_scout", 43, 39)            # у шлагбаума, сбоку от полосы
npc("preacher_eli", 22, 49)            # перед церковью
npc("needles_girl", 88, 56)            # у рыбного прилавка, смотрит на светящуюся рыбу
npc("fishmonger", 86, 51)              # за прилавком
npc("drunk_vic", 25, 42)               # на крыльце салуна

n.enemies += [["river_lizard", 89, 72], ["rat", 6, 68], ["rat", 9, 65]]

if os.environ.get("NEEDLES_SOFT") == "1":
    for f in place.fails:
        print("  ОТКАЗ:", f)

# ничего, кроме лодок, кнехтов и чаек, не стоит в воде
for e in n.props:
    if e[0] in (ROWBOAT, FERRY, SKIFF, BOAT, BOAT_B, "nd_pile", GULL, GULL_B, LIGHTHOUSE, "nd_barge", ANCHOR,
                SKIFF, RAIL_PIER, BUOY):
        continue
    if _P.CATALOG.get(e[0], {}).get("layer") == "floor":
        continue
    for t in n.footprint(e[0], e[1], e[2]):
        assert n.ground[t[1]][t[0]] not in "~≈", f"needles: «{e[0]}» стоит в воде у {t}"


# ================================================================ мост
# Мост I-40 через Колорадо держит капитан Морроу: пошлина 50 крышек, у парома Кейт — пять.
# Карта выросла ×1.56: 64×30 → 100×47. Полотно в десять клеток: две полосы, обочины и бетонный
# бортик с ограждением; посередине — обрушенный пролёт (вода), через него узкие дощатые мостки
# стражи (две доски). Западный берег — блокпост Речной стражи: контейнеры под казарму и склад,
# навес караула, будка сборщика пошлины с терминалом журнала, доска тарифа, стол досмотра с весами,
# шлагбаум на северной полосе, очередь у бочки с огнём, задержанный груз за колючей сеткой.
# Восточный берег — ничья земля и аванпост рейдеров Аризоны: баррикада напротив, костёр, тотем,
# клетка, следы перестрелки; между постами — пустая простреливаемая полоса моста.
W, H = 100, 47
b = CityMap(city, "needles_bridge", "Мост через Колорадо", W, H, start=(5, 24), seed=92,
            music="raiders", night=[170, 152, 160])
b.floor_code("s", *SAND)
b.floor_code("~", *WATER)
b.floor_code("≈", *DEEP)
b.floor_code("k", "pk:fishv/p4/6,10,1,1", "pk:fishv/p4/6,11,1,1")   # дощатые мостки через пролом
b.piers = ("a", "h", "k")                                  # полотно моста и мостки — над водой, без берега
b.paint("s", 0, 0, W - 1, H - 1)
# Колорадо не течёт по линейке: берега гуляют на клетку-две, у середины — глубина
b.water_codes = ("~", "≈")
bank_w = lambda y: int(round(22 + 1.0 * _m.sin(y / 5.3) + 0.7 * _m.sin(y / 2.4 + 2.1)))
bank_e = lambda y: int(round(80 + 1.0 * _m.sin(y / 4.6 + 1.2) + 0.7 * _m.sin(y / 2.9)))
for y in range(H):
    w, e = bank_w(y), bank_e(y)
    for x in range(w, e + 1):
        b.ground[y][x] = "~" if (x < w + 3 or x > e - 3) else "≈"
        b.blocked.add((x, y))
ROAD0, ROAD1 = 19, 28                                      # бортик, две полосы, бортик
b.paint("a", 0, ROAD0, W - 1, ROAD1)                       # полотно моста и подъезды к нему
for x in range(W):
    for y in range(ROAD0, ROAD1 + 1):
        b.blocked.discard((x, y))
GAP = (50, 55)                                             # обрушенный пролёт: дыра в полотне до воды
# Края пролома рваные: обрыв съел по клетке-две там, где рухнули плиты (не прямоугольник).
RAGGED = {19: (0, 0), 20: (0, 1), 21: (1, 1), 22: (1, 0), 23: (0, 0), 24: (0, 0),
          25: (0, 1), 26: (1, 0), 27: (1, 1), 28: (0, 0)}
for y, (wl, er) in RAGGED.items():
    for x in range(GAP[0] - wl, GAP[1] + er + 1):
        b.ground[y][x] = "≈"
        b.blocked.add((x, y))
for x in range(GAP[0] - 1, GAP[1] + 2):                    # мостки стражи через пролом — две доски
    for y in (23, 24):
        b.ground[y][x] = "k"
        b.blocked.discard((x, y))
for x in range(2, W - 2, 4):                               # разметка по оси — обрывается у дыры
    if b.ground[23][x] == b.ground[23][x + 1] == "a":
        b.ground[23][x] = b.ground[23][x + 1] = "h"

place_b, pbox_b, oskin_b, ptable_b, swall_b, lamp_b, npc_b, enemy_b, facade_b = helpers(b, [])
b._near_scaled = lambda x, y, r=6: False                   # поштучно: не встал — так с причиной


bput, bpbox = place_b, pbox_b


def btrail(pts, width=1):
    b.tunnel("t", pts, width=width, wobble=0)


def bworn(cx, cy, r=2.0, ry=None):
    b.blob("t", cx, cy, r, ry if ry is not None else r * 0.85, wobble=0.14)


def bwater(name, x, y):
    """Свая, обломок плиты, камыш в воде: клетки остаются непроходимыми, предмет рисуется поверх."""
    cells = b.footprint(name, x, y)
    for t in cells:
        b.blocked.discard(t)
    ok = b.put(name, x, y, check=False)
    b.blocked.update(cells)
    if not ok:
        raise AssertionError(f"«{name}» не встал в воду ({x}, {y})")


# ------------------------------------------------------------ ограждение, фонари, опоры моста
P("nd_helmet", "pk:mbase/p1/6,8,1,1", keybg=True)          # каска без песочного фона — вещь, а не квадрат
P("nd_lamp_bridge", "r12_033", light={"r": 110, "color": [255, 176, 96], "at": [0.82, 0.1]})
RAIL = [P("nd_rail", "pk:wrail/p2/12,6,2,1", foot=[2, 1], keybg=True),
        P("nd_rail_b", "pk:wrail/p2/14,6,2,1", foot=[2, 1], keybg=True),
        P("nd_rail_broken", "pk:wrail/p2/10,7,2,1", foot=[2, 1], keybg=True)]
# Фонарь стоит НА полотне, а не на бортике: пятно света рисуется у подошвы спрайта, и у бортика
# оно падало в воду. Северные — в ряду y20, южные — y27, бортик рядом остаётся целым.
LAMPS = [(26, 20), (40, 20), (62, 20), (78, 20), (36, 26), (66, 26)]
for x, y in LAMPS:
    bput("nd_lamp_bridge", x, y)
LAMP_COLS = {(x, y) for x, y in LAMPS}
for x in range(22, 81, 2):                                 # ограждение: целое, местами сорвано; у пролома нет
    if GAP[0] - 2 <= x <= GAP[1] + 1:
        continue
    for y in (19, 28):
        if y == 28 and (x, y - 1) in LAMP_COLS:
            continue                                       # под южным фонарём — проём в ограждении
        k = 2 if (x * 7 + y) % 11 == 0 else (x // 2) % 2
        bput(RAIL[k], x, y, force=True)
        if y == 19:                                        # северное — основанием на самую кромку полотна,
            e = b.props[-1]                                # без полосы асфальта за ним (автор 29.10)
            e[3:5] = [0, -42]

# быков нет: подходящего спрайта опоры в наборах нет, а куски бетона в воде читались плавающими камнями (автор 29.10)

# ------------------------------------------------------------ мост: машины сдвинуты к ограждению
# Полоса проезда свободна: машины приткнуты к бортику и превращены в баррикады — за ними прячутся.
for name, x, y in (("r_car_wreck", 24, 21), ("r_car_b", 36, 21), ("r_car_wreck", 58, 21),
                   ("r_car_c", 68, 21), ("r_car_wreck", 42, 26), ("r_car_b", 62, 25),
                   ("r_car_a", 30, 26), ("r_car_d", 74, 26)):
    bput(name, x, y)
for x, y in ((26, 22), (39, 23), (60, 22)):                # шины между машинами — их баррикады
    bput(TIRES, x, y)

# ------------------------------------------------------------ пролом: рваные края, мостки на тросах
# Плиты повисли над водой (спрайт уходит в дыру), арматура торчит, внизу — рухнувшие плиты и машина.
for x, y in ((49, 21), (55, 20), (49, 26), (55, 27)):
    bput("concrete_slab", x, y, force=True)               # край пролома повис над водой, а не ровный срез
for x, y in ((47, 21), (56, 19), (47, 26), (56, 28)):
    bput("rubble_rebar", x, y)                             # арматура торчит из кромки
bput("r_planks", 48, 22, force=True)                       # кусок настила свисает в пролёт
bput("x_wire_coil", 47, 22)                               # бухта троса, которым тянули мостки
bput("nd_helmet", 48, 23)                                 # каска на тросу: тот, кто упал
oskin_b("x_vd_blood0", 48, 25)
oskin_b("x_vd_oil0", 57, 24)
for x0 in (50, 52, 54):                                    # перила-верёвка вдоль мостков, с двух сторон
    bwater("nd_rope_rail", x0, 22)
    bwater("nd_rope_rail", x0, 25)
b.props.append(["nd_boat", 51, 25, 0, -14])                # понтон под досками — на нём и стоят мостки
b.props.append(["nd_boat", 54, 25, 0, -14])
bwater("r_car_d", 51, 26)                                  # машина, ушедшая в воду вместе с пролётом
for x, y in ((50, 27), (54, 28)):
    bwater("concrete_slab", x, y)                          # плиты на дне под мостками
bwater("rubble_rebar", 53, 27)
bput("nd_wreath", 51, 23)                                 # венок на досках — по тому, кто ушёл под воду
bput("nd_wreath", 55, 24)

# ------------------------------------------------------------ западный блокпост: стена из контейнеров
# Стена поперёк берега: контейнеры стоят вплотную к полотну с севера и с юга, до самой воды.
# Пройти можно только через ворота: будка сборщика окном на полосу, шлагбаум-стрела на северной
# половине проезда, грузовик поперёк южной — пешком остаётся полоса у самой будки.
WALL_X = 13
for i, y in enumerate(range(0, 20, 2)):                    # север: контейнеры y0..19
    bput([CONT_R, CONT_G, CONT_B][i % 3], WALL_X, y, force=(y == 0), allow_reserved=(y == 18))
for i, y in enumerate(range(29, 47, 2)):                   # юг: y29..46
    bput([CONT_G, CONT_B, CONT_R][i % 3], WALL_X, y, force=(y > 43))
bput("pr_booth0", 16, 19, allow_reserved=True)              # будка сборщика в створе ворот
b.terminal(17, 21, "needles_toll")                          # журнал пошлин — на стойке будки, под окном
facade_b("ht_photo", 16, 21, 2, -50)                        # фотография Билли в форме стражи
b.props.append(["nd_note", 18, 21, -34, -40])               # «фургон — без досмотра» карандашом
for x in (13, 14, 15):
    bput("r_sandbags", x, 20, allow_reserved=True)          # мешки по линии стены, вплотную к будке
bput("nd_truck_b", 11, 26, allow_reserved=True)             # грузовик поперёк южной полосы — ровно, вдоль борта
bput("plate", 15, 21, allow_reserved=True)                  # ржавая крышка у окна: «первые 50»
bput("nd_sign_watch", 11, 18, allow_reserved=True)          # «РЕЧНАЯ СТРАЖА» на обочине перед воротами
b.props.append(["nd_board_prices", 14, 20, 0, -34, 0, "facade"])   # «ПАРОМ 5 · МОСТ 50» — на стене над воротами
bput("x_board", 8, 17)                                      # приколотые бумаги: кому отказано
bpbox(CRATE, 18, 20, "ящик Речной стражи", {"патроны": 15, "дробь": 6, "бинт": 2},
      owner="captain_morrow")                               # пошлина и патроны — у стены, а не в конторе
bpbox("x_safe", 19, 20, "сейф Морроу", {"крышки": 240, "патроны": 12, "стимулятор": 2},
      owner="captain_morrow")
# ------------------------------------------------------------ пулемётное гнездо у ворот
# Одно, полукругом мешков: два ряда по бокам, ствол в проём на восток — на рейдеров.
# Внутри пулемёт, табурет наводчика, коробки с лентой и гильзы у бруствера.
bput("nd_mg", 18, 26, allow_reserved=True)                  # пулемёт стволом на мост
bput("stool_1", 17, 26, allow_reserved=True)                # табурет наводчика — за стволом
bput("mp_ammo", 17, 27, allow_reserved=True)                # лента в коробках
bput("sl_shells", 20, 27, allow_reserved=True)              # гильзы у проёма
bput("sl_sandbag_wall", 17, 25, allow_reserved=True)        # северная стенка полукруга
bput("sl_sandbag_wall", 19, 25, allow_reserved=True)
bput("sl_sandbag_wall", 17, 28, allow_reserved=True)        # южная, вплотную к бортику
bput("sl_sandbag_wall", 19, 28, allow_reserved=True)

# Шлагбаум — настоящий: стрела на четыре клетки перекрывает проезд за будкой (x19, y21..24), пока не уплачено.
# Будка, журнал пошлин и Морроу — ДО стрелы: заплатить и прочесть журнал можно, не проходя пост.
# Линия x19 закрыта целиком: мешки (19,19), сейф (19,20), стрела, стенка гнезда (19,25), гнездо, бортик.
bput("r_sandbags", 19, 19, allow_reserved=True)
b.gate("nd_boom", 19, 21, "bridge_paid",
       "Шлагбаум опущен. Пятьдесят крышек — и стрелу поднимут. Дешевле — паромом у Мамаши Кейт.")
b.gates[-1].update(toll=50, open_as="nd_boom_up",
                   open_msg="Отдаёте пятьдесят крышек. Караульный, не глядя, поднимает стрелу: «Проходи. Мост должен стоять».")

# ------------------------------------------------------------ караул за стеной, у воды
bput("r_tent_big", 16, 3)                                   # палатка караула
bput("table_2", 17, 7)                                      # стол, на котором чистят оружие
bput(BENCH, 19, 6)                                          # скамья караульного
bput(CRATE, 16, 9)                                          # ящик стражи
bput("mp_ammo", 18, 9)
bput("sl_shells", 16, 11)
bput("x_fire_barrel", 20, 10)                               # бочка с огнём — караул греется
bput("nd_generator", 20, 16)                                # генератор у прожектора
bput("by_floodlight", 20, 17)                               # прожектор у кромки воды светит на мост
bput("x_wire_coil", 19, 16)                                 # провод от генератора к прожектору
bput("nd_lamp_bridge", 17, 11)                              # фонарь над караулом

# ------------------------------------------------------------ очередь перед воротами (песок, не полотно)
# Очередь стоит на обочине южнее асфальта: телега, поклажа, табурет, бочка с огнём. На проезжей части — пусто.
bput("x_fire_barrel", 3, 29)                                # у огня греются
bput("x_cart", 5, 29)                                       # телега того, кто с грузом
bput("bag", 8, 29)                                          # поклажа
bput("sack", 4, 30)
bput("stool_1", 7, 30)                                      # старуха села ждать
bput("crate_broken", 2, 30)                                 # этот развернулся к парому и бросил поклажу
bput("sack", 4, 16)                                         # брошенное у дороги — до ворот не дошёл

# ------------------------------------------------------------ площадка досмотра под навесом
# Досмотр — на песке у ворот двора: навес, стол с описью, весы. За ней — двор задержанного груза.
bput("nd_tent_awning", 4, 31)                               # навес над площадкой
bput("table_2", 5, 33)                                      # стол с описью
bput("nd_scale", 7, 33)                                     # весы: по ним и берут пятьдесят
ptable_b("w_newspaper", 5, 33, 10, -40)                     # опись, придавленная гильзой
bput("crate_open", 9, 32)
bput("crate_broken", 10, 33)
bput("sack", 9, 30)

# ------------------------------------------------------------ двор задержанного груза (за забором)
# Грунт — ровно по контуру забора (x4..11, y35..41), ни клеткой шире: за забором песок снова песок.
b.paint("t", 4, 35, 11, 41)
for x in range(4, 12, 2):
    bput("chain_broken_a", x, 35)                          # сетка по северу двора
    bput("chain_broken_a", x, 41)                          # и по югу
for y in range(36, 41):
    if y != 38:
        bput(FENCE_V, 4, y)                                # западная сторона — жерди
        bput(FENCE_V, 11, y)                               # восточная, с воротами на y38
for y in range(29, 39):                                    # одна тропа: от ворот двора (11,38) к дороге —
    b.ground[y][12] = "t"                                  # ровная полоса в клетку, без лесенки tunnel()
bput("r_army_truck", 5, 38)                                # задержанный грузовик стоит ровно, вдоль борта
bput(CRATE_A, 10, 36)                                      # ящики с описью
bput(CRATE_B, 10, 40)
bput(BARRELS, 5, 40)
bput("sack", 9, 39)

# ------------------------------------------------------------ тропа к парому Кейт (вниз по течению)
# Кому пятьдесят не по карману — разворачивается и идёт берегом к парому за пять. Тропа — колея на песке,
# а не заплатка грунта: грунт на карте только во дворе и на одной тропе от его ворот.
for x, y in ((3, 32), (2, 38), (3, 43)):
    bput("x_vd_ruts_h", x, y)                               # колея от тачки: здесь идут к парому
bput("x_cart", 2, 37)                                       # брошенная тачка: дальше не поехала
bput("sack", 3, 41)
bput("nd_boat", 7, 45)                                      # вытащенная на песок лодка у тропы
bput("x_fire_barrel", 3, 44)                                # кто-то ждал здесь до темноты

# ------------------------------------------------------------ въезд с запада: I-40 и обочины
bput("nd_sign_arizona", 3, 18)                              # щит «АРИЗОНА» на въезде
for x in (1, 6, 9):
    bput("r_pole_wire", x, 16)                              # столбы ЛЭП вдоль обочины
bput("r_car_wreck", 2, 12)                                  # брошенная машина в кювете

# ------------------------------------------------------------ восточный берег: лагерь рейдеров
# Баррикада из машин поперёк полотна — напротив ворот стражи: дальше только пешком и под стволом.
# За ней лагерь собран вокруг одного костра: шатры входом к огню, стойка с оружием, бочка с водой,
# котёл, клетка с каской стража, тотем с черепом, вышка у самой дороги. Утоптанный круг — только у огня.
for name, x, y in (("r_car_wreck", 82, 20), ("r_car_b", 85, 23), ("r_car_a", 82, 26)):
    bput(name, x, y, allow_reserved=True)                   # машины поперёк полотна, проход — между ними
bput("sl_barbed", 88, 19, allow_reserved=True)
bput("sl_barbed", 88, 28, allow_reserved=True)
bput("sign_stop", 84, 19, allow_reserved=True)              # сбитый набок STOP
bput("x_sandbags", 89, 26)
bput("sl_shells", 87, 22)
bput("sl_shells", 88, 24)
bput("x_fire_barrel", 89, 29)

for dx, dy in ((-28, -14), (26, -10), (0, 18), (-30, 22), (30, 24)):
    b.props.append(["dirt_patch", 91, 12, dx, dy])        # утоптанное у костра — круглыми пятнами, а не клетками
bput("ar_campfire", 91, 12)                                 # костёр в середине лагеря
bput("x_cauldron", 92, 13)                                  # котёл на углях
bput("r_logs", 89, 12)                                      # бревно, на котором сидят
bput("r_logs", 92, 14)
bput("r_tent_big", 88, 8)                                   # большой шатёр входом к огню
bput("r_tent_green", 94, 9)                                 # второй — с другой стороны
bput("r_tent_low", 84, 9)                                   # третий, поменьше — в том же ряду, входом к огню
bput("w_gun_rack", 93, 11)                                  # стойка с оружием у огня
bput("r_barrels", 94, 12)                                   # бочка с водой
bput("barrel_wood", 95, 13)
bput("mp_cage", 95, 15)                                     # клетка: в ней держали стражника, дверь открыта
bput("x_fs_wood_post", 94, 14)                              # кол у её двери
b.props.append(["nd_helmet", 94, 14, 2, -32, 0, "facade"])   # каска стражи на колу — трофей хозяев лагеря
bput("np_skull_pole", 97, 12)                               # тотем с черепом на границе Аризоны
bput("sl_watchtower", 96, 16)                               # вышка у дороги, над баррикадой
bput("mp_ammo", 90, 15)
bput("crate_broken", 86, 11)
bput("sack", 92, 10)
bput("sl_shells", 90, 11)
bput("x_wire_coil", 98, 10)
oskin_b("x_vd_blood0", 88, 18)

# ------------------------------------------------------------ южнее дороги: мастерская и свалка добычи
# Одна куча у навеса: разобранные машины, шины, сорванные двери — всё, что сняли с чужих машин и фургонов.
bput("nd_tent_awning", 90, 31)                              # навес мастерской
bput("table_b", 91, 33)                                     # верстак
bput("tool_rack", 89, 32)                                   # инструмент под рукой
bput("rack_parts", 94, 32)                                  # стеллаж с запчастями
bput("crate_open", 88, 33)
bput("r_car_wreck", 85, 36)                                 # разобранный остов — с него и сняли всё
bput("nd_tires", 90, 36)                                    # шины в стопке
bput("pile_tires", 93, 36)
bput("r_junk_mound", 89, 40)                                # гора хлама — середина кучи
bput("nd_autopanel", 85, 38)                                 # сорванные двери брошены тут же
bput("nd_autopanel", 86, 39)
bput("nd_autopanel", 92, 39)
bput("r_shack_g", 96, 31)                                   # их укрытие у дороги
bput("r_burning_rubble", 96, 38)                            # тлеет с тех пор, как сюда пришли
bput("r_bones", 84, 42)
bput("pile_scrap", 95, 41)

# ------------------------------------------------------------ река: две отмели по течению
for cx, cy, rx, ry in ((31, 8, 1.6, 5.0), (69, 37, 1.5, 4.6)):   # вытянуты вдоль русла, не блинчики
    b.blob("s", cx, cy, rx, ry, wobble=0.22)
for cx, cy, rx, ry in ((24, 13, 1.6, 2.2), (78, 41, 1.5, 2.0), (25, 34, 1.4, 1.8)):
    b.blob("s", cx, cy, rx, ry, wobble=0.26)               # отмели у самой кромки берега
for x, y in ((33, 8), (67, 37)):
    bwater("nd_gull" if x % 2 else "nd_gull_b", x, y)
for y in range(0, H):                                     # камыш и камни по кромке отмелей
    for x in range(23, 80):
        if b.ground[y][x] != "s":
            continue
        edge = any(0 <= x + dx < W and 0 <= y + dy < H and b.ground[y + dy][x + dx] in "~≈"
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if not edge:
            continue
        r = b.rnd.random()
        if r < 0.46:
            b.maybe(["zz_reeds0", "zz_reeds1"][(x + y) % 2], x, y, check=False)
        elif r < 0.60:
            b.maybe("r_rocks", x, y, check=False)
        elif r < 0.68:
            b.maybe("rock_grass", x, y, check=False)
for x, y in ((31, 6), (69, 39)):                          # коряги на отмелях
    b.maybe("r_logs", x, y, check=False)

# ------------------------------------------------------------ кто где
b.npcs += [["captain_morrow", 12, 22], ["river_guard", 19, 27], ["billy", 9, 26]]
b.enemies += [["raider_elite", 87, 22], ["sniper", 96, 15], ["raider", 92, 29], ["raider", 86, 30]]
b.walk_zones = {"captain_morrow": [10, 20, 12, 23], "river_guard": [17, 26, 20, 28],
                "billy": [7, 25, 10, 27]}

b.portal([(0, y) for y in range(ROAD0, ROAD1 + 1)], "needles", (45, 2), "Нидлс")
b.exits = [(W - 1, y) for y in range(ROAD0, ROAD1 + 1)]
b.reserve(0, ROAD0, W - 1, ROAD1)

# берега: редкий мусор там, где он у места, — не одинаковые кучи
b.scatter(["r_rocks", "r_dry_bush", "r_dry_grass", "rock_grass"], 1, 1, 9, 8, 3)
b.scatter(["r_rocks", "r_trash", "r_bones", "r_dry_bush"], 1, 43, 9, 45, 2)
b.scatter(["r_rocks", "r_bones", "r_trash", "pile_scrap"], 82, 1, 98, 6, 3)
b.scatter(["r_rocks", "r_bones", "r_trash"], 92, 40, 98, 45, 2)

if os.environ.get("NEEDLES_SOFT") == "1":
    for f in place_b.fails:
        print("  ОТКАЗ (мост):", f)


# ================================================================ салун
# «Последний паром» — речной салун у переправы (docs/story.md §9). Сделан заново 29.10 по
# docs/furnish/interior_design.md после того, как автор забраковал прежний («стены — кирпичные
# квадраты, фишки в воздухе, печка посреди комнаты»).
# Планировка 24×20 (клетка ≈ 1 м):
#   зал x9..22 × y3..18 — вход с юга (14..15,19), к стойке ведёт прямой проход;
#   крыло служб на западе за стеной x8: кухня с запасами x1..7 × y3..8 и комната Неда
#   x1..7 × y12..18; между ними стена в ТРИ ряда (y9..11: тёмный срез + 2 ряда лица) — иначе
#   движок рисует лицо без верха, «коробку на полу». Дверь зал→кухня за стойкой (8,4..5),
#   кухня→Нед проходом сквозь стену (6,9..11): гость в службы не попадает.
# Акцент зала — стойка (якорь, тёмное дерево, бутылки за ней); второй центр — камин у северной
# стены с ковром перед ним. Столы — островками по компаниям, между ними проходы; у входа —
# пустая «посадочная полоса» (y16..18 вокруг двери).
sl = CityMap(city, "needles_saloon", "Салун «Последний паром»", 24, 20, start=(14, 18), seed=93,
             interior=True, music="saloon", furnish=False)
sl.night = [128, 112, 96]
sl.floor_code("F", *SALOON_FLOOR)                          # зал и комната Неда — доски
sl.floor_code("K", *TILE)                                  # кухня — кафель
sl.wall_code("W", "pk:motel/motel_w1_04")                  # тёмный срез с кромкой, лицо — доска
sl.room(8, 0, 23, 19, "W", "F")                            # зал: пол x9..22, y3..18
sl.paint("W", 0, 0, 8, 19)                                 # крыло служб — массив стены
sl.paint("K", 1, 3, 7, 8)                                  # кухня 7×6
sl.paint("F", 1, 12, 7, 18)                                # комната Неда 7×7; y9..11 — стена в 3 ряда
sl.opening(14, 19, 15, 19, "F")                            # вход с Главной улицы
sl.portal([(14, 19), (15, 19)], "needles", (20, 42), "На улицу")
sl.opening(8, 4, 8, 5, "K")                                # зал → кухня, за стойкой
sl.opening(6, 9, 6, 11, "F")                               # кухня → комната Неда, сквозь толстую стену
place_sl, pbox_sl, oskin_sl, ptable_sl, swall_sl, lamp_sl, npc_sl, enemy_sl, facade_sl = helpers(sl, [])
sl._near_scaled = lambda x, y, r=6: False
TILL = P("nd_till", "pk:town50/town50_2_104", block=False, scale=0.5, title="касса")   # с коробку, на стойке

# ------------------------------------------------------------ зал: стойка (якорь)
# За стойкой у северной стены — два шкафа с бутылками и бочки: всё, что наливают, под рукой у Неда.
# Стойка с кранами от западной стены, проход за неё — с восточного торца (13,7). Нед стоит за ней
# лицом в зал; дверь на кухню — у него за спиной слева.
place_sl("gs_bottle_shelf", 9, 3)
place_sl("w_liquor", 11, 3)
place_sl("w_barrels", 9, 5)                                # бочонки эля под рукой, у западной стены
place_sl("w_bar_b", 9, 7)                                  # стойка с кранами, 4 клетки
for _x, _st in ((9, "w_stool_red"), (10, "w_stool_grey"), (11, "w_stool_red")):
    place_sl(_st, _x, 8)                                   # табуреты по одному (w_bar_stools — со своей второй столешницей)
ptable_sl(TILL, 9, 7, dx=22, dy=-54)                       # касса — на левой части стойки, ближе к Неду
ptable_sl("zz_mug", 12, 7, dx=-14, dy=-54)                 # кружка, только что налитая — в глубине стойки, не на краю
npc_sl("barkeep_ned", 11, 5)                                # за стойкой, ряд выше её столешницы

# ------------------------------------------------------------ зал: камин, пианино, стена
# Камин у северной стены — дымоход уходит в стену. Перед ним ковёр и кресло-место для тех, кто
# пришёл мокрым с парома. Пианино в северо-восточном углу.
place_sl("nd_fireplace", 16, 3)
sl.props.append(["w_rug_red", 16, 4])                      # ковёр перед камином связывает уголок
place_sl("w_chair_r", 15, 4)                               # два стула по бокам ковра, развёрнуты к огню
place_sl("w_chair_l", 18, 4)                               # и друг к другу — тут сушатся после парома
place_sl(PIANO, 20, 3)
place_sl("w_stool_grey", 20, 4)                            # табурет пианиста — по оси пианино (2 клетки: 20–21)
sl.props[-1] += [24, 0]
# на лице северной стены (y1..2), там, где её не закрывает высокое: доска долгов между бутылками
# и камином — её видно от двери; фото парома над пианино нельзя (пианино его закроет) — у камина;
# зеркало — в углу у восточной стены
sl.props.append(["nd_board_debts", 13, 2, 0, -6])
sl.props.append(["nd_ferry_photo", 18, 2, 0, -6])          # «Упрямая Мэри» в лучшие годы
sl.props.append(["w_mirror", 22, 2, 0, -6])

# ------------------------------------------------------------ зал: столы по компаниям
# Стража Морроу — круглый стол у восточной стены, подальше от стойки; паромщики — длинный стол
# у западной стены, ближе к двери; покер Лу — в юго-восточном углу; тихий стол у входа — для
# того, кто ждёт парома. Между островами — проходы в 2 клетки, у двери свободно.
place_sl("w_round_table", 19, 8)                           # стража
place_sl("w_chair_r", 18, 8)
place_sl("w_chair_l", 21, 8)
ptable_sl("nd_cards", 19, 8, dx=24, dy=-44)                # колода и фишки посреди круглой столешницы
npc_sl("river_guard_off", 18, 9)
place_sl("w_table_long", 10, 12)                           # паромщики
place_sl("w_chair_r", 9, 12)
place_sl("w_chair_l", 12, 12)
ptable_sl("zz_mug", 10, 12, dx=12, dy=-38)
ptable_sl("zz_mug", 11, 12, dx=-8, dy=-34)
place_sl(POKER_BIG, 18, 15)                                # покер в юго-восточном углу; карты нарисованы на сукне
place_sl("w_chair_r", 17, 15)
place_sl("w_chair_l", 21, 15)
npc_sl("gambler_lou", 19, 14)                              # Лу за сукном, лицом к двери
# стол путников: ждут парома с вещами — чемодан и узел у ног, не на проходе
place_sl("w_round_table", 16, 11)
place_sl("w_chair_r", 15, 11)
place_sl("w_chair_l", 18, 11)
place_sl("nd_luggage", 15, 12)                             # чемодан у стула — всё, что увезли с собой
place_sl("nd_bundle", 18, 12)
ptable_sl("zz_mug", 16, 11, dx=30, dy=-36)
place_sl("w_table_plain", 10, 16)                          # тихий стол у входа
place_sl("w_chair_r", 9, 16)
ptable_sl("zz_mug", 10, 16, dx=30, dy=-38)                 # недопитая — ушёл на паром
place_sl("barrel_wood", 22, 11)                            # бочка-столик у восточной стены
place_sl("w_stool_red", 21, 11)
sl.ceiling(11, 6, r=200, color=(255, 198, 138), flick=0.03)    # над стойкой
sl.ceiling(19, 8, r=190, color=(255, 198, 138), flick=0.03)    # над стражей
sl.ceiling(11, 12, r=190, color=(255, 196, 134), flick=0.03)   # над паромщиками
sl.ceiling(19, 15, r=190, color=(255, 196, 134), flick=0.03)   # над покером
sl.ceiling(16, 11, r=180, color=(255, 196, 134), flick=0.03)   # над путниками

# ------------------------------------------------------------ кухня с запасами
# Плита у северной стены — труба в стену; рядом шкаф с посудой. Разделочный стол — у плиты.
# Запасы (бочки, мешки, ящики, полка) — вдоль западной и южной стен; середина свободна:
# Нед ходит от двери к плите и к двери в свою комнату.
place_sl(COOKSTOVE, 1, 3)
sl.props[-1] += [0, -12]                                   # вплотную к стене
place_sl("w_cupboard", 3, 3)
sl.props[-1] += [0, -12]                                   # вплотную к стене
place_sl("shelf_goods", 5, 3)                              # стеллаж с припасами: банки, крупа, инструмент
sl.props[-1] += [24, -12]                                  # в две клетки (5–6), вплотную к стене                                   # вплотную к стене
place_sl("w_table_long", 2, 5)                             # разделочный стол у плиты
ptable_sl("zz_pot1", 2, 5, dx=22, dy=-38)                  # котёл с похлёбкой
place_sl("barrel_wood", 1, 8)                              # бочка с водой
place_sl("w_sacks", 2, 8)
place_sl("crate", 3, 8)
place_sl("w_barrels", 4, 8)                                # бочонки эля на запас — низкие, у южной стены можно
sl.ceiling(4, 5, r=165, color=(255, 198, 138), flick=0.04)

# ------------------------------------------------------------ комната Неда
# Вдоль северной стены: кровать изголовьем к ней, тумбочка с лампой, шкаф; сейф — по другую сторону двери.
# Лоскутный коврик у изножья, стол со свечой у южной стены; середина свободна. От двери (6,12) до кровати и стола свободно.
place_sl(BED, 1, 12)
place_sl("w_nightstand", 3, 12)
ptable_sl("w_table_lamp", 3, 12, dy=-44)                  # посреди крышки тумбочки, не на краю
place_sl("w_wardrobe", 4, 12)                              # шкаф спиной к северной стене, рядом с тумбочкой
sl.props[-1] += [8, -10]                                   # шире клетки: не налезает на тумбочку, к стене вплотную
place_sl("w_table_plain", 3, 17)                           # стол у южной стены
place_sl("w_chair_r", 2, 17)
ptable_sl("candles", 3, 17, dx=30, dy=-38)
sl.props.append([QUILT_RUG, 1, 14, 0, -16])                # лоскутный коврик по оси кровати, краем под изножьем — память о жене
pbox_sl("x_safe", 7, 12, "сейф салуна", {"крышки": 140, "сигареты": 3},
        requires={"items_any": ["отмычка", "ключ от сейфа салуна"],
                  "msg": "Старый банковский сейф. Без отмычки — никак."}, owner="barkeep_ned")
sl.ceiling(4, 15, r=150, color=(255, 196, 134), flick=0.05)

# ================================================================ вокзал
# Вокзал Санта-Фе (docs/story.md §9): станция, с которой поезд 24.10.2077 так и не пришёл.
# Планировка — три ОТДЕЛЬНЫХ помещения, а не зал с кирпичными обрубками (замечание автора 29.10):
# севернее зала, за ДВУМЯ клетками стены, — касса (окошко кассы в её стене, лицом в зал, кассир
# внутри за окошком; дверь — служебная, из кабинета) и кабинет начальника станции (дверь из зала,
# стол, журнал, картотека, сейф); за восточной стеной — багажное отделение, где свили гнездо речные
# ящеры. Табло «ЗАДЕРЖАН», «ПРИБЫТИЕ», вывеска «СТАНЦИЯ» и часы висят на НАСТОЯЩЕЙ северной стене
# зала. Две клетки стены дают верх и фасад — граница комнат читается, а не теряется в полу.
dp = CityMap(city, "needles_depot", "Вокзал Санта-Фе", 30, 20, start=(9, 18), seed=94,
             interior=True, music="caves", furnish=False)
dp.night = [104, 100, 96]
dp.floor_code("T", *TILE)
dp.floor_code("P", *PLANK)
dp.wall_code("W", "pk:hotel/hotel_w1_14")                  # кирпич, верх почти чёрный с тонкой кромкой (как в мотеле Бейкера)
dp.room(1, 1, 28, 19, "W", "T")                           # корпус: пол x2..27, y4..18
dp.paint("P", 21, 4, 27, 18)                              # багажное — доски
dp.paint("P", 10, 4, 18, 8)                               # кабинет начальника — доски
dp.paint("W", 9, 4, 9, 11)                                # стена касса / кабинет — ОДНА клетка: две давали чёрный квадрат-пустоту
dp.paint("W", 1, 9, 19, 11)                               # стена служб и зал (три ряда: срез + лицо в два)
dp.paint("W", 19, 4, 20, 19)                              # стена зал / багажное (две клетки)
dp.opening(9, 19, 10, 19, "T")                            # вход с привокзальной площади
dp.portal([(9, 19), (10, 19)], "needles", (32, 8), "На привокзальную площадь")
dp.opening(10, 9, 10, 11, "P")                            # проём в кабинет — доски кабинета до самого порога                            # зал -> кабинет начальника
dp.opening(9, 7, 9, 8, "P")                               # кабинет -> касса: дверь ниже, иначе над ней оставался чёрный обрез стены
dp.opening(19, 14, 20, 14, "P")                           # зал -> багажное
place_dp, pbox_dp, oskin_dp, ptable_dp, swall_dp, lamp_dp, npc_dp, enemy_dp, facade_dp = helpers(dp, [])
dp._near_scaled = lambda x, y, r=6: False
# чемоданы, скамья и сорванное сиденье — из набора railway-station, как и до переделки зала
P("nd_luggage", "pk:wrail/p2/0,12,1,1")
P("nd_luggage_b", "pk:wrail/p2/2,12,2,1", foot=[2, 1])
P("nd_luggage_c", "pk:wrail/p2/2,13,1,1")
P("nd_seat_fallen", "pk:wrail/p2/2,4,2,1", foot=[2, 1])
P("nd_threshold_v", "x_threshold_v", block=False, layer="floor", foot=[1, 1])   # tools/make_threshold.py
P("nd_threshold_h", "x_threshold_h", block=False, layer="floor", foot=[1, 1])
BONES_S = P("nd_bones_small", "r21_027", block=False, layer="floor", foot=[1, 1], scale=0.5)
SKULL_S = P("nd_skull_small", "pk:sewer/sewer_1_027", block=False, foot=[1, 1], scale=0.35)
STOVE_FLUE = P("nd_stove_flue", "x_stove_flue", foot=[1, 1], title="печка")     # с трубой в потолок (tools/make_stove_flue.py)
P("nd_stove_plate", "x_stove_plate", block=False, layer="floor", foot=[1, 1])

# ------------------------------------------------------------ касса
# Окошко в стене кассы, за ним стол кассира: компостер, билет с датой 24.10.2077, ящик с выручкой.
# Кассир остался на месте: пустой стул за столом, у стула его кости, на столе последний билет —
# он ждал поезд вместе со всеми.
# Внутрь — служебная дверь из кабинета, поэтому в зале у окошка очередь, а не проходной двор.
dp.props.append(["nd_ticket_window", 6, 11, 0, -24])      # окошко кассы — в стене, лицом в зал
place_dp("w_desk", 6, 8)                                  # стол кассира под окошком (2 клетки)
ptable_dp("nd_composter", 6, 8, dx=12, dy=-46)            # компостер — посреди столешницы
ptable_dp("nd_ticket", 7, 8, dx=2, dy=-44)                 # билет 24.10.2077 рядом с компостером
place_dp("w_chair", 6, 7)                                 # стул кассира за столом, по оси стола
dp.props[-1][3:5] = [24, 0]
place_dp(BONES_S, 5, 7)                                   # всё, что осталось от кассира: горсть костей у стула
dp.props.append([SKULL_S, 5, 7, 10, -6])                  # и череп — в жизнь, с ладонь
place_dp("filecab_2", 2, 4)                               # шкаф с бланками и корешками билетов
dp.props[-1][3:5] = [0, -12]
place_dp("filecab_2", 3, 4)
dp.props[-1][3:5] = [0, -12]                               # спиной к стене, вплотную
pbox_dp("cabinet_small", 4, 4, "касса", {"крышки": 30, "билет до Барстоу": 1})
dp.props[-1][3:5] = [0, -12]                               # спиной к стене, вплотную
place_dp("w_table_plain", 2, 6)                           # стол, где кассир считал выручку
ptable_dp("ht_ledger", 2, 6, dx=24, dy=-46)              # тетрадь учёта билетов
place_dp("nd_luggage_c", 5, 8)                            # чей-то чемодан, брошенный у окошка
dp.ceiling(4, 6, r=150, color=(255, 186, 118), flick=0.05)

# ------------------------------------------------------------ кабинет начальника станции
# Стол с журналом станции и лампой, его стул — тот, с которого он вышел и не вернулся; у северной
# стены картотека, шкафчик и станционный сейф, у двери чемодан, который так и не доехал.
place_dp("w_desk", 13, 7)
place_dp("w_chair", 13, 6)                                # его стул за столом, лицом в комнату
dp.props[-1][3:5] = [24, 0]                                # по оси стола (2 клетки)
ptable_dp("ht_ledger", 13, 7, dx=-10, dy=-36)             # журнал станции
ptable_dp("w_table_lamp", 14, 7, dx=12, dy=-38)
place_dp("filecab_2", 10, 4)                              # картотека с делами
dp.props[-1][3:5] = [0, -12]
place_dp("filecab_2", 11, 4)
dp.props[-1][3:5] = [0, -12]                               # спиной к стене, вплотную
place_dp("w_locker", 16, 4)                               # шкафчик начальника
dp.props[-1][3:5] = [0, -12]                               # спиной к стене, вплотную
pbox_dp("x_safe", 18, 4, "сейф начальника станции", {"крышки": 40, "билет до Флагстафа": 1})
dp.props[-1][3:5] = [0, -12]                               # спиной к стене, вплотную
place_dp("nd_luggage_c", 11, 8)                           # чемодан, доставленный в кабинет
dp.props.append(["cl_map", 14, 3, 0, -14])                # карта путей с отметками на стене за столом
place_dp("nd_bench_n", 16, 8)                             # скамья для посетителей у южной стены
ptable_dp("nd_letters", 16, 8, dx=10, dy=-30)             # жалобы пассажиров, так и не разобранные
place_dp("vg_office_plant_a", 18, 8)                      # засохший фикус в углу
dp.ceiling(14, 7, r=155, color=(255, 196, 138), flick=0.04)    # над столом

# ------------------------------------------------------------ стены зала: табло, вывеска, часы
# Всё по-русски и всё на настоящей северной стене, лицом в зал: часы по центру, табло отправления
# и прибытия, вывеска станции. Скамьи стоят лицом сюда — на табло и смотрят ожидающие.
dp.props.append(["w_wall_clock", 9, 11, 0, -36])          # часы станции (встали вместе с поездом)
dp.props.append(["nd_board_delayed", 11, 11, 0, -50])     # «ЗАДЕРЖАН» — 24.10.2077
dp.props.append(["nd_board_arrivals", 13, 11, 0, -32])     # табло прибытия (выше — лезло бы над стеной)
dp.props.append(["nd_sign_hall", 16, 11, 0, -50])         # «СТАНЦИЯ · САНТА-ФЕ»

# ------------------------------------------------------------ зал ожидания
# Камера хранения — у северной стены, внутри зала: три шкафчика, один открыт, чемодан вытащен
# на пол. Дальше два ровных ряда скамей спиной к входящему, лицом к табло; между рядами и по
# центру — проход от двери к кассе и к кабинету. Вещи, которые так и не уехали: кукла, связка
# писем, фуражка проводника.
place_dp("locker_1", 2, 12)
dp.props[-1][3:5] = [0, -12]
place_dp("locker_2", 3, 12)
dp.props[-1][3:5] = [4, -12]
place_dp("locker_open_a", 4, 12)                          # открытая камера хранения
dp.props[-1][3:5] = [20, -12]
place_dp("nd_luggage_c", 5, 13)                           # чемодан из неё, на полу
for y in (14, 16):
    for x in (4, 6, 12, 14):
        place_dp("nd_bench_n", x, y)
ptable_dp("nd_letters", 4, 14, dx=0, dy=-30)
ptable_dp("nd_doll", 14, 14, dx=0, dy=-30)
ptable_dp("nd_cap", 12, 16, dx=0, dy=-30)
place_dp("nd_luggage_b", 15, 18)                          # поклажа у восточной стены
# печка-буржуйка в юго-западном углу, дымоход вверх: вокруг неё зимой и живут те, кому некуда ехать
dp.props.append(["nd_stove_plate", 18, 12, -16, 6])        # железный лист под печкой
place_dp(STOVE_FLUE, 18, 12)                              # буржуйка в северо-восточном углу зала, спиной к стене:
dp.props[-1][3:5] = [-11, -12]                              # шире клетки — не заходит на восточную стену                               # труба по стене уходит в потолок, скамьи — лицом к ней
place_dp("bucket", 16, 12)                                # ведро с углём у печки
dp.props[-1][3:5] = [0, -12]
# лампы висят над проходами, а не над скамьями: абажур на шнуре рисуется клеткой выше пятна
# и над скамьёй читался бы лампой, забытой на спинке
dp.ceiling(8, 13, r=195, color=(255, 198, 138), flick=0.03)
dp.ceiling(14, 13, r=195, color=(255, 198, 138), flick=0.03)
dp.ceiling(9, 16, r=190, color=(255, 196, 134), flick=0.03)

# ------------------------------------------------------------ багажное отделение: логово ящеров
# Как было при станции: от двери из зала (19..20,14) — стойка выдачи багажа с весами, за ней тележка
# носильщика с неразобранными чемоданами; у северной стены — стеллажи с забытым багажом и штабель
# ящиков. Ящеры пришли с реки через сырой юго-восточный угол (лужа, вздутые доски) и свили гнездо в
# дальнем северо-восточном углу, подальше от двери: вокруг — разодранные чемоданы, кости. Почтовый мешок
# 2077 года — за стойкой, его так и не выдали. Ламп нет: свет — только из зала и тусклый аварийный
# над стойкой (мигает).
dp.props.append(["nd_threshold_v", 19, 14, -20, 0])       # порог: плитка зала -> доски багажного
dp.props.append(["nd_threshold_h", 10, 11, 0, 4])          # порог по линии стены: доски кабинета -> плитка зала
dp.props.append(["nd_threshold_v", 9, 7, -20, 0])         # порог из кассы в кабинет
dp.props.append(["nd_threshold_v", 9, 8, -20, 0])
place_dp("w_shelf", 21, 4)                                # стеллаж с забытым багажом
dp.props[-1][3:5] = [0, -12]
ptable_dp("nd_luggage_c", 21, 4, dx=4, dy=-58)            # чемодан на верхней полке
ptable_dp("nd_luggage", 22, 4, dx=-8, dy=-26)             # саквояж на нижней
place_dp("w_shelf", 23, 4)
dp.props[-1][3:5] = [0, -12]
ptable_dp("nd_luggage", 23, 4, dx=8, dy=-58)
place_dp("jt_crates", 25, 4)                              # штабель ящиков — грузовой багаж
dp.props[-1][3:5] = [0, -12]
place_dp("ar_nest_b", 26, 7)                              # гнездо ящеров в дальнем углу: тряпьё из чемоданов, кладка
place_dp("by_cloth_pile", 24, 5)                          # одежда, выдранная из чемоданов, — натаскана к гнезду
dp.props[-1][3:5] = [0, -6]
place_dp("nd_luggage_torn", 24, 9)                        # разодранные ими чемоданы — кольцом у гнезда
place_dp("nd_luggage_torn_b", 26, 9)
place_dp(BONES_S, 26, 10)                                  # обглоданные кости у гнезда — горсть, а не курган
place_dp("x_scales", 21, 16)                              # стойка выдачи багажа с весами — у двери
pbox_dp(CRATE, 21, 17, "почтовый мешок 2077 года",
        {"письмо": 1, "плюшевый мишка": 1, "консервы": 1, "кинолента «Пески Мохаве»": 1})
place_dp("bk_trolley", 23, 16)                            # тележка носильщика с неразобранными чемоданами
place_dp("nd_luggage_torn_c", 23, 12)                     # чемодан, сорванный с тележки и протащенный к гнезду
place_dp("pile_rags", 24, 11)                             # клочья по пути
place_dp("nd_wet", 26, 17)                                # сырой угол: отсюда ящеры и пришли с реки
enemy_dp("river_lizard", 25, 6)
enemy_dp("river_lizard", 22, 10)
enemy_dp("river_lizard", 26, 14)
enemy_dp("radroach", 22, 13)
dp.ceiling(22, 15, r=120, color=(220, 160, 100), flick=0.35)   # аварийная лампа над стойкой, мигает

# ================================================================ лавка
# «Всё для реки» — лавка Роуз (docs/story.md §9). Планировка: покупатель входит с улицы в торговый
# зал (x2..8 × y4..12), поперёк зала — одна линия прилавка: за ним Роуз, лицом к двери, за её спиной
# у северной стены склад (верёвки бухтами, противогазы на доске, сеть, бочки смолы, верши, поплавки).
# Вёсла — в стойке у восточной стены, а не посреди зала. Каморка Роуз — отдельная комната в
# северо-восточном углу (x11..14 × y4..9, четыре клетки шириной), отделённая от зала ДВУМЯ
# клетками стены (x9 — стена зала, x10 — стена каморки); дверь в неё — за прилавком (9..10,6),
# гость туда не заходит. Карта 17 клеток: 3 клетки каморки аудит читал «проёмом» (узкая сторона
# ≤3), и кровать со шкафом попадали во флаги «предмет в проёме».
# Стена — motel_w1_04 (верх тёмный с тонкой кромкой, лицо — средняя доска): светлая штукатурка
# west_w1_20 в деревянной лавке чужая (замечание автора 29.10). Окно с занавесками — в стене
# каморки, над кроватью.
sh = CityMap(city, "needles_shop", "Лавка «Всё для реки»", 17, 14, start=(7, 12), seed=95,
             interior=True, music="hub", furnish=False)
sh.night = [132, 118, 104]
sh.floor_code("F", *SALOON_FLOOR)
sh.wall_code("W", "pk:motel/motel_w1_04")                   # верх тёмный с кромкой, лицо — средняя доска
sh.room(1, 1, 9, 13, "W", "F")                              # торговый зал: пол x2..8, y4..12
sh.paint("W", 10, 1, 16, 13)                                # каморка Роуз — стена целиком (до края карты)
sh.paint("F", 11, 4, 14, 9)                                 # пол каморки: x11..14, y4..9
sh.opening(7, 13, 8, 13, "F")                               # вход с улицы
sh.portal([(7, 13), (8, 13)], "needles", (37, 42), "На улицу")
sh.opening(9, 6, 10, 6, "F")                                # зал -> каморка, за прилавком
place_sh, pbox_sh, oskin_sh, ptable_sh, swall_sh, lamp_sh, npc_sh, enemy_sh, facade_sh = helpers(sh, [])
sh._near_scaled = lambda x, y, r=6: False
QUILT_BED = P("nd_bed_quilt", "x_bed_quilt", foot=[2, 2])                    # кровать с лоскутным одеялом (tools/make_bed_quilt.py)

# ------------------------------------------------------------ прилавок с Роуз
# Одна линия поперёк лавки: прилавок из двух комодов с ящиками (не барная стойка с бокалами — это лавка,
# а не салун), в его конце — весы. Роуз за прилавком, лицом к двери; покупатель — с лица. На прилавке
# тетрадь долгов и масляная лампа: лавка торгует и после заката.
place_sh("w_sideboard", 2, 7)                               # прилавок: комод с ящиками — гвозди, крючки, леска
place_sh("w_sideboard", 4, 7)
place_sh("x_scales", 6, 7)                                  # весы в конце прилавка (2 клетки)
ptable_sh("ht_ledger", 3, 7, dx=-6, dy=-50)                 # тетрадь долгов в глубине столешницы
ptable_sh("w_oil_lamp", 5, 7, dx=0, dy=-50)                 # масляная лампа на прилавке, ближе к весам
npc_sh("shopkeeper_rosa", 3, 5)                             # за прилавком, лицом к двери (проход в две клетки)

# ------------------------------------------------------------ склад за спиной Роуз
# Всё — спиной к северной стене, вплотную: стеллаж с товаром, бочка смолы, мешок муки, верши,
# вёсла, прислонённые к стене. Между складом и прилавком — проход, по нему Роуз и ходит.
place_sh("shelf_goods", 2, 4)                               # стеллаж с товаром в две клетки (2–3)
sh.props[-1][3:5] = [24, -12]
place_sh("barrel_wood", 4, 4)                               # бочка смолы
sh.props[-1][3:5] = [0, -12]
place_sh("w_sacks", 5, 4)                                   # мешок муки
sh.props[-1][3:5] = [0, -12]
place_sh("nd_crabpot", 6, 4)                                # верши
sh.props[-1][3:5] = [0, -12]
place_sh("nd_oar_rack", 8, 4)                               # вёсла в стойке, спиной к стене
sh.props[-1][3:5] = [0, -12]

# ------------------------------------------------------------ торговый зал
# Покупателю — свободный пол от двери до прилавка. Товар, которому место на полу, — у стен: ящик с
# поплавками у восточной, бочка у западной, бухта верёвки, кадка в углу. У двери, у южной стены, ящик,
# на нём детский противогаз с биркой «не продаётся»: противогаз её сына, он не товар.
place_sh("crate_b", 8, 10)                                  # ящик с поплавками — у восточной стены, не на проходе за прилавок (x8)
ptable_sh("nd_buoy", 8, 10, dx=0, dy=-44)
place_sh("barrel_wood", 2, 10)                              # бочка у западной стены
place_sh("crate", 3, 12)                                    # ящик у южной стены, рядом с кадкой — не у самой двери
ptable_sh("nd_kidmask", 3, 12, dx=0, dy=-40)                # детский противогаз, не продаётся
place_sh("nd_plant", 2, 12)                                 # кадка в углу
place_sh("nd_rope", 8, 11)                                  # бухта верёвки на полу у восточной стены
sh.props.append(["nd_sign_swap", 8, 3, 0, -16])             # «рыбу не меняем» — над вёслами, у входа в склад
sh.props.append(["nd_gasmasks", 4, 3, 0, -16])              # противогазы на крюках — над бочкой смолы
sh.props.append(["nd_net", 6, 3, 0, -18])                   # сеть на стене над вершами
sh.props.append(["nd_window", 11, 3, 0, -14])               # окно с занавесками — в каморке, над кроватью
sh.ceiling(4, 7, r=170, color=(255, 200, 140), flick=0.04)    # над прилавком (источник — лампа на нём)
sh.ceiling(5, 10, r=190, color=(255, 200, 140), flick=0.04)   # над торговым залом

# ------------------------------------------------------------ каморка Роуз
# За прилавком: её кровать с лоскутным одеялом и узкая койка сына — изголовьями к северной стене.
# У койки сына тумбочка с кувшином и таз на полу: он кашляет от реки, Роуз меняет воду каждый вечер.
# Середина свободна — от двери (11,6) до кроватей три шага.
place_sh(QUILT_BED, 11, 4)                                  # кровать Роуз под лоскутным одеялом (2×2)
sh.props[-1][3:5] = [0, -12]                                # изголовьем вплотную к стене
place_sh("ht_bed_single", 13, 4)                            # койка сына
sh.props[-1][3:5] = [0, -12]                                # изголовьем вплотную к стене
place_sh("mo_chest", 14, 4)                                 # тумбочка у изголовья койки
sh.props[-1][3:5] = [0, -12]
ptable_sh("ht_jug", 14, 4, dx=0, dy=-38)                    # кувшин с водой на тумбочке
place_sh("zz_basin", 13, 6)
place_sh("cu_chest", 14, 9)                                # сундук Роуз в углу: низкий, у стены можно                                # таз у изножья койки сына, на полу
sh.ceiling(12, 7, r=160, color=(255, 196, 134), flick=0.05)


# ================================================================ церковь
# Церковь проповедника Эли (docs/story.md §9): «Река — это граница». Планировка: с юга входишь
# в неф; по сторонам прохода — четыре ровных ряда скамей лицом к алтарю, дорожка от порога до
# алтаря без разрыва; алтарь, кафедра и фисгармония — у северной стены, свет из окна над ней.
# За восточной стеной — ОТДЕЛЬНАЯ ризница, она же комната Эли (дверь из нефа у алтаря), за
# ризницей, через вторую стену, — каморка: там прячется Ноа, её одеяло, котомка и брошенная
# белая роба культа. От входной двери каморку не видно — за двумя стенами и двумя дверями.
# Между комнатами ДВЕ клетки стены (как в салуне и в мотеле Бейкера): стена читается, а не
# теряется в полу. Стена — ghouse_w2_12: верх почти чёрный с тонкой кромкой, лицо — тёсаный
# камень (170 против 75 у дощатого пола): белая штукатурка west_w1_20 забракована автором 29.10.
ch = CityMap(city, "needles_church", "Церковь проповедника Эли", 22, 18, start=(6, 15), seed=96,
             interior=True, music="vats", furnish=False)
ch.night = [118, 106, 96]
ch.floor_code("F", *SALOON_FLOOR)
ch.wall_code("W", "pk:ghouse/ghouse_w2_12")                 # верх почти чёрный с кромкой, лицо — тёсаный камень (170 против 75 у пола)
ch.room(1, 1, 13, 16, "W", "F")                            # неф: пол x2..12, y4..15
ch.paint("W", 14, 1, 21, 16)                               # крыло: стена целиком (x14 — вторая клетка стены нефа)
ch.paint("F", 15, 4, 19, 8)                                # ризница и комната Эли: пол x15..19, y4..8 (стена y9..11 — три ряда: срез + лицо)
ch.paint("F", 15, 12, 19, 15)                              # каморка Ноа: пол x15..19, y12..15
ch.opening(6, 16, 7, 16, "F")                              # вход с улицы
ch.portal([(6, 16), (7, 16)], "needles", (25, 50), "На улицу")
ch.opening(13, 5, 14, 5, "F")                              # неф -> ризница, у алтаря
ch.opening(17, 9, 17, 11, "F")                             # ризница -> каморка
place_ch, pbox_ch, oskin_ch, ptable_ch, swall_ch, lamp_ch, npc_ch, enemy_ch, facade_ch = helpers(ch, [])
ch._near_scaled = lambda x, y, r=6: False

# ------------------------------------------------------------ алтарь, свечи за утонувших, кафедра
# Алтарь по центру прохода, над ним крест. Слева — стол со свечами и доска с именами: сюда ставят
# свечу за того, кого забрала река; у иконы пустая колыбель. Кафедра — справа от алтаря, лицом
# в неф; фисгармония — в северо-восточном углу, клавишами в зал (у неё поёт хор).
place_ch("w_table_long", 2, 4)                            # стол со свечами за утонувших (2 клетки)
ptable_ch("candles", 2, 4, dx=14, dy=-46)                  # свечи — в глубине столешницы, не по краям
ptable_ch("candles", 3, 4, dx=-12, dy=-44)
place_ch("nd_cradle", 4, 4)                               # пустая колыбель у иконы
place_ch("nd_altar", 6, 4)                                # алтарь (2 клетки)
place_ch("nd_pulpit", 10, 4)                              # кафедра у стены, лицом в неф (не перед картой)
ch.props[-1][3:5] = [-8, 0]                                # не налезает на фисгармонию
place_ch("nd_harmonium", 11, 4)                           # фисгармония в углу, клавиатурой в неф
ch.props.append(["nd_names_board", 2, 3, 0, -14])         # имена утонувших — над свечами
ch.props.append(["nd_icon", 4, 3, 0, -16])                # икона — над колыбелью
ch.props.append(["x_cross", 6, 3, 24, -20])               # крест над алтарём
ch.props.append(["nd_river_map", 8, 3, 0, -14])           # карта реки с крестиками у бродов

# ------------------------------------------------------------ неф: скамьи, дорожка
# Четыре ровных ряда по обе стороны прохода, все лицом к алтарю (спинка к камере). Проход x6..7
# свободен от двери до алтаря, дорожка лежит без разрыва; хор — первые скамьи справа, у фисгармонии.
for y in (7, 9, 11, 13):
    for x in (2, 4, 8, 10):
        place_ch("nd_pew", x, y)
ch.props.append(["nd_carpet_run", 6, 5])                  # дорожка-ковёр одной полосой: от алтаря до порога

# ------------------------------------------------------------ у двери: пожертвования, кадки, свет
# Ящик для пожертвований — у входа справа, кадки по углам, свечи на столе и алтаре сами дают свет.
pbox_ch("cabinet_small", 2, 14, "ящик для пожертвований", {"крышки": 35, "бинт": 1})
place_ch("nd_plant", 2, 15)                               # кадка у западной стены
place_ch("nd_plant_c", 12, 15)                            # вторая у двери
# свет — по проходу и перед алтарём: абажур на шнуре рисуется клеткой выше пятна, над скамьёй
# он читался бы лампой на скамье
ch.ceiling(7, 6, r=190, color=(255, 190, 120), flick=0.05)
ch.ceiling(7, 10, r=190, color=(255, 186, 116), flick=0.05)
ch.ceiling(7, 14, r=185, color=(255, 186, 116), flick=0.05)

# ------------------------------------------------------------ ризница и комната Эли
# За дверью у алтаря. У северной стены, спиной к ней: книжный шкаф, тумбочка с лампой и койка
# изголовьем к стене под окном, платяной шкаф с его чёрным сюртуком. У западной стены стол с
# приходской книгой и свечой, у восточной — низкий ларец с облачением и таз. Середина свободна:
# от двери нефа (15,5) к столу и в каморку (17,9). Он живёт здесь же — церковь кормит его, он её.
place_ch("w_bookcase", 15, 4)                             # книги (2 клетки)
ch.props[-1][3:5] = [0, -12]
place_ch("w_nightstand", 17, 4)                           # тумбочка у изголовья
ch.props[-1][3:5] = [0, -12]
ptable_ch("w_table_lamp", 17, 4, dy=-56)                  # лампа посреди крышки тумбочки
place_ch("ht_bed_single", 18, 4)                          # койка изголовьем к северной стене, под окном
ch.props[-1][3:5] = [0, -12]                               # изголовьем вплотную к стене
place_ch("w_wardrobe", 19, 4)                             # его чёрный сюртук
ch.props[-1][3:5] = [4, -12]                                 # вплотную к восточной стене, не на койку и окно
place_ch("w_table_plain", 15, 7)                          # стол у западной стены
place_ch("w_chair_b", 15, 8)                              # стул спинкой к нам, лицом к столу
ch.props[-1][3:5] = [0, -16]                               # задвинут под столешницу
ptable_ch("candles", 15, 7, dx=-14, dy=-44)
ptable_ch("ht_ledger", 16, 7, dx=10, dy=-46)              # приходская книга
pbox_ch("cu_chest", 19, 7, "церковный ларец", {"крышки": 22, "бинт": 2, "ткань": 1})   # облачение
place_ch("zz_basin", 19, 8)                               # таз у восточной стены
ch.props.append(["nd_window", 17, 3, 12, -14])            # окно над тумбочкой и койкой
ch.ceiling(16, 7, r=160, color=(255, 192, 128), flick=0.05)    # над столом, где он пишет

# ------------------------------------------------------------ каморка за ризницей: здесь Ноа
# Чулан для церковного хлама, куда Эли спрятал беглянку из культа (dialogues: «вжимается в угол каморки
# за ризницей»). Посыл угла: её прячут и о ней заботятся. У северной стены — то, ради чего чулан и есть:
# штабель ящиков с хламом и шкаф со старыми псалтырями (в нём её припасы). Её угол — юго-западный, в
# глубине, вне взгляда из двери: тюфяк на полу вдоль западной стены (не кровать — её здесь прячут),
# на нём раскрытый псалтырь (Эли учит её петь: «остаться у Эли и петь»); рядом ящик-тумбочка, на нём
# то, что принёс Эли: тарелка с хлебом, кружка воды и огарок свечи — единственный свет.
ch.props.append(["jt_crates", 15, 12, 0, -12])            # штабель ящиков с хламом, спиной к стене
pbox_ch("w_bookcase", 18, 12, "шкаф с псалтырями", {"святая вода": 1, "бинт": 1})   # старые книги и её припасы
ch.props[-1][3:5] = [0, -12]
FLOOR_BED = P("nd_floor_bed", "x_floor_bed", foot=[1, 2], block=True)   # tools/make_floor_bed.py
BREAD = P("nd_bread", "x_bread", foot=[1, 1], block=False)
place_ch(FLOOR_BED, 15, 14)                               # тюфяк у западной стены, изголовьем к северу
ptable_ch("ws_book_open", 15, 15, dx=0, dy=-20)           # раскрытый псалтырь на одеяле
place_ch("crate", 16, 15)                                 # ящик у постели вместо тумбочки
ptable_ch("candles", 16, 15, dx=-12, dy=-30)              # огарок
ptable_ch(BREAD, 16, 15, dx=2, dy=-28)                   # хлеб от Эли
ptable_ch("zz_mug", 16, 15, dx=13, dy=-32)                # кружка воды
place_ch("chair_broken", 19, 14)                          # сломанный стул из нефа — хлам чулана
npc_ch("noa_runaway", 16, 14)                             # сидит у своей постели, лицом к двери
ch.ceiling(16, 14, r=110, color=(255, 176, 100), flick=0.08)


city.save(gap_exempt=("captain_morrow", "river_guard", "barkeep_ned", "gambler_lou", "river_guard_off",
                      "kate", "fisher_joe", "fishmonger", "shopkeeper_rosa"))
L = json.load(open("data/locations.json", encoding="utf-8"))
L["needles"].update({"world_name": "Нидлс", "discover": True})
json.dump(L, open("data/locations.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
