"""
Проверка расстановки по замечаниям автора (24.10) — то, что раньше находил он, а не я:
  * «на чём стоит»: мелочь на столешнице (6-й элемент пропа) стоит не на столе/полке/тумбе — на терминале,
    стуле, ящике;
  * «лицом в стену»: мебель, которая ставится спиной к стене (верстак, стеллаж, шкаф, прилавок), стоит так,
    что стена у неё спереди (снизу), а сзади пусто;
  * «масштаб»: высота картинки в клетках выходит за рамки, которые предмет имеет в жизни рядом с героем
    (рост героя — 1,67 клетки);
  * «спиной к столу» / «далеко от стола» (29.10): стул/кресло в профиль — куда смотрит, видно по спинке
    (высокая сторона картинки); стол должен быть перед ним и вплотную (зазор картинок ≤ 6 px);
  * «не у стены» (29.10): шкаф, стеллаж, буфет стоит посреди пола, а не спиной к северной стене;
  * «выбился из ряда» (30.10): высокое стоит на клетку от стены (так можно — картинка дотягивается),
    а соседи по той же стене — вплотную;
  * «налезает» (29.10): непрозрачные пиксели двух предметов на полу перекрываются (кресло въехало в столик,
    печь в шкаф). Задуманное — стул, задвинутый к столу, вещь на столе — не считается.
Это подсказка, а не приёмка: после неё всё равно смотрю каждую комнату глазами.

  .venv/bin/python tools/furnish_check.py ruins fifteen_school station …
"""
import json
import os
import re
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))
from src import props, settings as S  # noqa: E402

T = S.TILE
# на что можно ставить мелочь (матрас на полу — можно: псалтырь на одеяле в ризнице Нидлса)
SURFACE = re.compile(r"table|desk|counter|bench|workbench|nightstand|stand|shelf|rack|cabinet|dresser|bar(_[a-z])?\b|"
                     r"barrel|crate|filecab|locker|sideboard|cupboard|stove|fridge|freezer|cooler|piano|chest|"
                     r"box|stash|tanks|safe|lab|vb_|cl_|counter|poker|scales|"
                     r"altar|harmonium|pew|_cot\b|cot_|floor_bed|lounger")   # x_scales — прилавок с весами; на алтарь, фисгармонию и скамью ставят свечу, ноты, молитвенник; на лежак бросают полотенце
DESK_PC = re.compile(r"desk_pc")                     # стол с монитором и местом на столешнице
STORAGE = re.compile(r"crate|milbox|ammo|pallet|_case\b|cl_crates")   # складская тара: член ряда стеллажей
NOT_SURFACE = re.compile(r"terminal|chair|stool|sofa|armchair|(?<!floor_)bed|bunk|door|ladder|lamp|lantern")
# ставится спиной к стене
WALL_BACK = re.compile(r"workbench|filecab|bookcase|bookshelf|shelf|rack|locker|cabinet|cupboard|dresser|wardrobe|"
                       r"fridge|freezer|cooler|toolboard|vending|bottle_shelf|liquor")
FREE_STAND = re.compile(r"net_rack|fish_rack|gun_rack")   # вешала для сетей и рыбы на берегу, стойка с оружием в лагере — рама, стоит сама по себе
# высота в клетках: (шаблон, мин, макс)
HEIGHT = [(r"extinguish|fireext", 0.3, 0.75), (r"lantern(?!_post)", 0.25, 0.8), (r"jerrycan|canister", 0.3, 0.8),
          (r"register", 0.3, 0.9), (r"\bradio\b|_radio", 0.25, 0.9), (r"stool", 0.4, 1.0), (r"bucket", 0.2, 0.7),
          (r"medbox|medkit", 0.2, 0.7), (r"backpack", 0.3, 0.8), (r"phone(?!_booth)", 0.3, 2.0),
          (r"_car\d|car_|wreck|taxi|sedan", 1.3, 3.5), (r"truck|pickup|humvee|camper|^ws_bus$|_bus\b", 1.8, 4.5),
          (r"door", 1.4, 2.6)]


def hung(o):
    """7-й элемент пропа — вещь ВИСИТ: "facade" на наружной стене (фонарь над дверью),
    "top" над проходом (навес над крыльцом). Это не «мелочь на столешнице» — под ней пол.
    Такие записи проверяются как обычные настенные (swall), а не как мелочь на столе."""
    return len(o) > 6 and o[6] in ("facade", "top")


SEAT = re.compile(r"chair|stool|bench|pew|armch|sofa|couch|seat")
NOT_SEAT = re.compile(r"workbench|lab_bench|table_chair|table_set")
TABLE = re.compile(r"table|desk|poker|counter|bar\b|_bar_|^bc_bar|piano|terminal|console")
# не мебель на полу, а то, что законно лезет на соседа: висит на стене/потолке (бра x_vd_wl_*, люстра, камера,
# трубы) или собирается из кусков встык (решётка камеры, клетка, перегородка)
OVERLAP_OK = re.compile(r"clerk|_wl_|wall_lamp|tally|_map\b|_sheet|poster|painting|_chart|calendar|photo|mirror|clock|_sign|sconce|chandelier|camera|pipe|cell_bars|cage|^x_part|pillar|_tube|lab_arm|cable|waterline")
# завал: обломки, плиты, доски, арматура лежат грудой друг на друге — это и есть завал (ливнёвка)
DEBRIS = re.compile(r"rubble|concrete_block|planks|rebar|debris|scrap_pile")
_FACING = {}


def facing(n):
    """Куда смотрит сиденье в профиль: "R"/"L" (спинка — более высокая сторона картинки), None — анфас."""
    if n not in _FACING:
        m = pygame.mask.from_surface(props.image(n))
        w, h = m.get_size()
        def top(x0, x1):
            return min((y for x in range(x0, x1) for y in range(h) if m.get_at((x, y))), default=h)
        l, r = top(0, w // 3), top(w - w // 3, w)
        _FACING[n] = ("R" if l < r else "L") if abs(l - r) > h * 0.10 else None
    return _FACING[n]


def drawn(o):
    """Прямоугольник картинки в мире и её маска — как src/townmap.py кладёт предмет."""
    inf = props.info(o[0])
    fw, fh = inf["foot"]
    ox, oy = o[3:5] if len(o) >= 5 else (0, 0)
    r = pygame.Rect(0, 0, *inf["size"])
    r.midbottom = (int((o[1] + fw / 2) * T + ox), (o[2] + fh) * T + oy)
    return r, pygame.mask.from_surface(props.image(o[0]))


def walls_of(d):
    codes = {"x", "_"} | set(d.get("walls", {}))
    out = {(x, y) for y, row in enumerate(d["ground"]) for x, c in enumerate(row) if c in codes}
    for o in d["props"]:                                  # в городах стены зданий — предметы wall_* / vwall_*
        if o[0].startswith(("wall_", "vwall_")) and o[0] in props.CATALOG:
            fw, fh = props.info(o[0])["foot"]
            out |= {(o[1] + i, o[2] + j) for i in range(fw) for j in range(fh)}
    return out


def check(loc):
    d = json.load(open(f"data/maps/{loc}.json", encoding="utf-8"))
    if "ground" not in d or "props" not in d:            # не карта клеток (мир, сцена) — проверять нечего
        return []
    walls = walls_of(d)
    term_idx = {t["prop"] for t in d.get("terminals", [])}
    cells = {}                                            # клетка -> [(индекс, имя)] мебели на полу
    for i, o in enumerate(d["props"]):
        n, x, y = o[0], o[1], o[2]
        if len(o) > 5 and not hung(o):
            continue
        try:
            fw, fh = props.info(n)["foot"]
        except Exception:
            fw, fh = 1, 1
        for dx in range(fw):
            for dy in range(fh):
                cells.setdefault((x + dx, y + dy), []).append((i, n))
    out = []
    # стена без среза (interior_design.md §1): движок рисует 2 нижние клетки ряда стены лицом, выше — тёмный
    # срез. Горизонтальная стена в 1–2 ряда между полами = лицо без верха → «кирпичная коробка на полу».
    wcodes = set(d.get("walls", {}))
    g, H = d["ground"], len(d["ground"])
    def wall(x, y):
        return not (0 <= y < H and 0 <= x < len(g[y])) or g[y][x] in wcodes or g[y][x] in "x_"
    # 30.10: тонкая стена (мотель Бейкера) — 2 ряда лица и полоса верха x_wall_cap в полклетки на верхнем ряду:
    # срез есть, просто тоньше клетки — это не «коробка на полу»
    capped = {(o[1], o[2]) for o in d["props"] if o[0] == "x_wall_cap"}
    for y in range(H):
        for x in range(len(g[y])):
            if (x, y - 1) in capped:
                continue
            if g[y][x] in wcodes and not wall(x, y + 1):            # нижний ряд лица
                if wall(x, y - 1) and not wall(x, y - 2):        # лицо в полный рост (2 ряда), над ним сразу пол
                    # (1 ряд — низкая перегородка, как в мотеле Бейкера, принята автором; 3+ — стена со срезом)
                    last = out[-1] if out else None              # соседние клетки одной стены — одной строкой
                    if last and last[0] == "стена без среза" and last[3] == y and last[5] == x - 1:
                        out[-1] = last[:5] + (x,)
                    else:
                        out.append(("стена без среза", g[y][x], x, y, "", x))
    out = [r if r[0] != "стена без среза" else
           (r[0], r[1], r[2], r[3], f"x {r[2]}–{r[5]}: над лицом стены сразу пол — нужен ряд тёмного среза (≥3 рядов)")
           for r in out]
    # мебель на полу (без мелочи на столах, настенного, стен и ковров): для «налезает» и стульев
    interior = any("_" in row for row in d["ground"])
    roofs = d.get("roofs", [])
    def indoor(x, y):                                     # на улице кусты и трава законно лезут друг на друга
        return interior or d.get("dark") or any(r["x0"] <= x <= r["x1"] and r["y0"] <= y <= r["y1"] for r in roofs)
    floor = []
    for o in d["props"]:
        if o[0] not in props.CATALOG or len(o) > 5 or o[0].startswith(("wall_", "vwall_")):
            continue
        if len(o) >= 5 and o[4] <= -20:                   # поднято на стену (часы, картина) — не на полу
            continue
        if not indoor(o[1], o[2]):
            continue
        if props.info(o[0]).get("layer") == "floor":
            continue
        floor.append((o, *drawn(o)))
    for k, (a, ra, ma) in enumerate(floor):
        sa = SEAT.search(a[0]) and not NOT_SEAT.search(a[0])
        if sa and facing(a[0]):                            # сиденье в профиль: стол перед ним и вплотную
            fd = facing(a[0])
            best = None
            for b, rb, mb in floor:
                if b is a or not TABLE.search(b[0]) or SEAT.search(b[0]):
                    continue
                if min(ra.bottom, rb.bottom) - max(ra.top, rb.top) < T // 3:
                    continue                               # не на одной высоте
                gap = rb.left - ra.right if rb.centerx > ra.centerx else ra.left - rb.right
                if gap < T * 1.2 and (best is None or gap < best[0]):
                    best = (gap, b, "R" if rb.centerx > ra.centerx else "L")
            if best:
                gap, b, side = best
                if side != fd:
                    out.append(("спиной к столу", a[0], a[1], a[2], f"смотрит {'вправо' if fd == 'R' else 'влево'}, а {b[0]} с другой стороны"))
                elif gap > 6:
                    out.append(("далеко от стола", a[0], a[1], a[2], f"до {b[0]} {gap} px — придвинуть (ox) вплотную"))
        for b, rb, mb in floor[k + 1:]:
            if not ra.colliderect(rb):
                continue
            sb = SEAT.search(b[0]) and not NOT_SEAT.search(b[0])
            if (sa and TABLE.search(b[0])) or (sb and TABLE.search(a[0])):
                continue                                   # стул задвинут к столу — задумано
            if a[0] == b[0] or OVERLAP_OK.search(a[0]) or OVERLAP_OK.search(b[0]) \
                    or (DEBRIS.search(a[0]) and DEBRIS.search(b[0])):
                continue
            px = ma.overlap_area(mb, (rb.x - ra.x, rb.y - ra.y))
            share = px / max(1, min(ma.count(), mb.count()))
            if px > 40 and share > 0.08:                   # край в край (пара пикселей у шкафов вдоль стены) — не брак
                out.append(("налезает", a[0], a[1], a[2], f"перекрывает {b[0]} ({b[1]}, {b[2]}) на {share:.0%}"))
    # ряды стеллажей на складе (30.10): высокая мебель стоит в ряд по 3+ с зазором до 3 клеток (проход) —
    # так задуманы проходы склада, это не «шкаф посреди пола»
    tall = {}
    for o in d["props"]:
        if o[0] in props.CATALOG and WALL_BACK.search(o[0]) and not (len(o) > 5 and not hung(o)):
            inf = props.info(o[0])
            if inf.get("layer") != "floor":            # и низкий стеллаж — член ряда (ряд из goods/metal/parts вперемешку)
                tall.setdefault(o[2], []).append((o[1], o[1] + inf["foot"][0]))
        elif o[0] in props.CATALOG and STORAGE.search(o[0]) and not (len(o) > 5 and not hung(o)):
            # тара в том же ряду (ящики, короба, поддон) — часть ряда склада, а не разрыв в нём
            tall.setdefault(o[2], []).append((o[1], o[1] + props.info(o[0])["foot"][0]))
    def in_aisle(x, y, fw):
        row = sorted(tall.get(y, []))
        groups, cur = [], []
        for x0, x1 in row:
            if cur and x0 - cur[-1][1] > 3:
                groups.append(cur); cur = []
            cur.append((x0, x1))
        if cur:
            groups.append(cur)
        return any(len(gr) >= 3 and gr[0][0] <= x < gr[-1][1] for gr in groups)
    for i, o in enumerate(d["props"]):
        n, x, y = o[0], o[1], o[2]
        if n not in props.CATALOG:
            continue
        if len(o) > 5 and not hung(o):                    # мелочь на столешнице
            under = [(j, m) for j, m in cells.get((x, y), []) if m != n]
            # терминал — монитор на тумбе, места нет; но стол оператора с монитором (`*_desk_pc`) — стол
            term = [j for j, m in under if j in term_idx and not DESK_PC.search(m)]
            bad = [m for j, m in under if j in term or NOT_SURFACE.search(m)]
            ok = [m for j, m in under if j not in term and SURFACE.search(m) and not NOT_SURFACE.search(m)]
            if bad or not ok:
                out.append(("на чём стоит", n, x, y, "под ним: " + (", ".join(m for _, m in under) or "пол")))
            continue
        info = props.info(n)
        fw, fh = info["foot"]
        h = info["size"][1] / T
        if WALL_BACK.search(n) and not info.get("layer") == "floor":
            front = all((x + k, y + fh) in walls for k in range(fw))
            back = any((x + k, y - 1) in walls for k in range(fw))
            # высокое (от двух клеток) ставят на клетку от северной стены, иначе картинка залезает на стену
            # (правило подземелий): картинка всё равно дотягивается до стены — это «у стены»
            off = not back and info["size"][1] >= 1.85 * T and any((x + k, y - 2) in walls for k in range(fw))
            # …но если соседи по той же стене стоят вплотную к ней, этот выбился из ряда (стеллаж Марипозы)
            row = [m for m in d["props"] if m is not o and m[2] == y - 1 and abs(m[1] - x) <= 4 and len(m) < 6
                   and m[0] in props.CATALOG and WALL_BACK.search(m[0])
                   and any((m[1] + k, y - 2) in walls for k in range(props.info(m[0])["foot"][0]))
                   and not any((c, y - 1) in walls for c in range(min(x, m[1]), max(x, m[1]) + 1))]   # та же комната
            if off and row:
                out.append(("выбился из ряда", n, x, y, f"соседи у стены на ряд выше: {row[0][0]} ({row[0][1]}, {row[0][2]})"))
            back = back or off
            if front and not back:
                out.append(("лицом в стену", n, x, y, "стена спереди, сзади пусто"))
            elif not back and info["size"][1] > T * 1.4 and (len(o) < 5 or o[4] > -20) and not in_aisle(x, y, fw) \
                    and not FREE_STAND.search(n):
                # 29.10: шкаф/стеллаж/буфет посреди пола — высокое ставится спиной к северной стене
                # (у вертикальной стены лица нет — сбоку шкаф не «прислонён»)
                out.append(("не у стены", n, x, y, "высокая мебель посреди пола — к северной стене"))
        for pat, lo, hi in HEIGHT:
            if re.search(pat, n):
                if not lo <= h <= hi:
                    out.append(("масштаб", n, x, y, f"высота {h:.2f} кл., в жизни {lo}–{hi}"))
                break
    return out


if __name__ == "__main__":
    total = 0
    for loc in sys.argv[1:]:
        res = check(loc)
        total += len(res)
        print(f"== {loc}: {len(res)}")
        for kind, n, x, y, why in res:
            print(f"   {kind:14} {n:24} ({x}, {y})  {why}")
    print("всего:", total)
