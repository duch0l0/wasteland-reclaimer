"""
Стулья к столам (29.10, замечания автора): стул в профиль сидит ЗА столом — бортик вплотную, сиденье на
высоте середины столешницы. Руками это забывалось на каждой карте (зазор в пятую клетки, стул ниже стола),
поэтому подгонка делается при сохранении карты (MapKit.save) — для любой карты, сейчас и впредь.

Куда смотрит стул — по спинке: высокая сторона картинки (спинка слева → смотрит вправо). Стол — первый
стол/конторка/покер перед лицом стула на той же высоте не дальше 1,2 клетки. Стул спиной к столу не
трогается — это ловит tools/furnish_check.py («спиной к столу»).

  .venv/bin/python tools/seats.py              # разово подогнать все data/maps/*.json
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import pygame  # noqa: E402

from src import props, settings as S  # noqa: E402

T = S.TILE
SEAT = re.compile(r"chair|stool|bench|pew|armch|sofa|couch|seat")
NOT_SEAT = re.compile(r"workbench|lab_bench|table_chair|table_set")
TABLE = re.compile(r"table|desk|poker|counter|bar\b|_bar_|^bc_bar|piano|terminal|console")
TUCK = 2          # стул чуть задвинут: край сиденья на 2 px под бортиком
LIFT = 14         # низ стула выше низа стола на столько — сиденье на середине столешницы
_FACING = {}


def facing(n):
    """Куда смотрит сиденье в профиль: "R"/"L", None — анфас/спиной (не двигаем)."""
    if n not in _FACING:
        m = pygame.mask.from_surface(props.image(n))
        w, h = m.get_size()

        def top(x0, x1):
            return min((y for x in range(x0, x1) for y in range(h) if m.get_at((x, y))), default=h)
        l, r = top(0, w // 3), top(w - w // 3, w)
        _FACING[n] = ("R" if l < r else "L") if abs(l - r) > h * 0.10 else None
    return _FACING[n]


def is_seat(n):
    return bool(SEAT.search(n)) and not NOT_SEAT.search(n)


def drawn(o):
    """Прямоугольник непрозрачной части картинки в мире — как src/townmap.py кладёт предмет."""
    inf = props.info(o[0])
    fw, fh = inf["foot"]
    ox, oy = o[3:5] if len(o) >= 5 else (0, 0)
    img = props.image(o[0])
    r = pygame.Rect(0, 0, *inf["size"])
    r.midbottom = (int((o[1] + fw / 2) * T + ox), (o[2] + fh) * T + oy)
    b = img.get_bounding_rect()
    return pygame.Rect(r.x + b.x, r.y + b.y, b.w, b.h)


def table_for(o, rect, fd, tables):
    """Стол перед лицом стула: та же высота, ближайший по горизонтали, не дальше 1,2 клетки."""
    best = None
    for t, rt in tables:
        if min(rect.bottom, rt.bottom) - max(rect.top, rt.top) < T // 3:
            continue
        if fd == "R" and rt.centerx > rect.centerx:
            gap = rt.left - rect.right
        elif fd == "L" and rt.centerx < rect.centerx:
            gap = rect.left - rt.right
        else:
            continue
        if -T // 2 < gap < T * 1.2 and (best is None or gap < best[0]):
            best = (gap, rt)
    return best


def fit_seats(prop_list):
    """Сдвигает стулья в профиль к их столам (ox/oy в записи предмета). Повторный вызов ничего не меняет."""
    tables = []
    for o in prop_list:
        if len(o) <= 5 and o[0] in props.CATALOG and TABLE.search(o[0]) and not is_seat(o[0]):
            tables.append((o, drawn(o)))
    moved = 0
    for o in prop_list:
        if len(o) > 5 or o[0] not in props.CATALOG or not is_seat(o[0]) or not facing(o[0]):
            continue
        rect = drawn(o)
        fit = table_for(o, rect, facing(o[0]), tables)
        if not fit:
            continue
        gap, rt = fit
        dx = (gap + TUCK) * (1 if facing(o[0]) == "R" else -1)
        dy = min(0, (rt.bottom - LIFT) - rect.bottom)        # только поднимаем, и не выше нужного
        if abs(dy) > T // 2:
            dy = 0                                            # стол в другом ряду — высоту не трогаем
        if dx or dy:
            ox, oy = (o[3], o[4]) if len(o) >= 5 else (0, 0)
            o[3:5] = [ox + dx, oy + dy]
            moved += 1
    return moved


if __name__ == "__main__":
    import glob
    import json
    os.chdir(ROOT)
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((1, 1))
    total = 0
    for path in sorted(glob.glob("data/maps/*.json")):
        raw = open(path, encoding="utf-8").read()
        d = json.loads(raw)
        if "props" not in d or "ground" not in d:
            continue
        n = fit_seats(d["props"])
        if n:
            compact = "\n" not in raw.strip()
            with open(path, "w", encoding="utf-8") as f:
                if compact:
                    json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
                else:
                    json.dump(d, f, ensure_ascii=False, indent=1 if raw.startswith("{\n ") else 2)
            print(f"{os.path.basename(path)}: стульев подогнано {n}")
            total += n
    print("всего", total, file=sys.stderr)
