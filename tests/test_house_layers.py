"""
Слои нарисованного дома по ТЗ 01б (docs/art/01б_Пятнадцатая_дома_и_интерьеры.docx), без окна:
  walls     — стены во всю высоту, {"roof": i, "occludes": true}: гаснут, когда герой внутри;
  walls_low — те же стены срезом (дальние 1.8 м, ближние 0.9 м), {"interior": i, "occludes": true}:
              проявляются вместо них; room/мебель — {"interior": i}; крыша — {"roof": i}.
Проверка на копии двора у колодца: снаружи видно полные стены и крышу, внутри — срез и комнату.

    .venv/bin/python tests/test_house_layers.py
"""
import json
import os
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pygame  # noqa: E402
pygame.display.set_mode((64, 64))
from src.isomap import IsoMap  # noqa: E402

FAILS = []
def ok(c, msg):
    print(("  ok " if c else "FAIL ") + msg)
    c or FAILS.append(msg)

d = json.load(open("data/maps/fifteen_yard.json"))
walls = next(i for i, o in enumerate(d["objs"]) if o["t"].endswith("washhouse_walls"))
d["objs"][walls]["roof"] = 0                          # полные стены прачечной — по ТЗ слой walls
low = dict(d["objs"][walls], roof=None, interior=0)   # срез (пока та же картинка как заместитель)
low.pop("roof")
d["objs"].append(low)
path = tempfile.mktemp(suffix=".json")
json.dump(d, open(path, "w"))
m = IsoMap(path)
os.unlink(path)

class Cam:
    x = y = -10 ** 5
    def p(self, x, y): return x, y
cam = Cam(); cam.x = cam.y = -10 ** 5
size = (10 ** 6, 10 ** 6)

def drawn(obj, inside):
    """Сколько кусков слоя движок отдаёт на отрисовку (остальные объекты на время скрыты)."""
    m.update_roofs((7, 5) if inside else (0, 0), 10 ** 5)
    keep = [o.get("hidden") for o in m.objects]
    for o in m.objects:
        o["hidden"] = o is not obj
    n = len(m.drawables(cam, size))
    for o, h in zip(m.objects, keep):
        o["hidden"] = h
    return n

def shown(inside):
    return drawn(m.objects[walls], inside) > 0, drawn(m.objects[-1], inside) > 0

f, c = shown(False)
ok(f and not c, "снаружи: стены во весь рост, среза нет")
f, c = shown(True)
ok(not f and c, "внутри: полные стены погасли, виден срез walls_low")
ok(m.roof_over((7, 5)) is m.roofs[0], "клетка (7,5) — внутри прачечной")
print("\nВСЁ ОК" if not FAILS else f"\nПРОВАЛЕНО: {len(FAILS)}")
sys.exit(1 if FAILS else 0)
