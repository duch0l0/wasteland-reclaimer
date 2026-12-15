"""Люк деда в доме Рида: заплатка «крышка сдвинута, под ней лаз с лестницей» из самой картины, без нейросети (питон из Blender, -I).

Пишет godot/painted/amos_open/cellar_hatch.png и контейнер cellar_hatch (переход в cellars/fifteen_cellar) в amos.json.
"""
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../godot/painted/")
X0, Y0, W, H = 490, 420, 140, 90                           # рамка заплатки в кадре 1600×900
K = 4                                                      # рисуем вчетверо крупнее
CX, CY, RX, RY = 534.9 - X0, 473.9 - Y0, 26.5, 14.7        # крышка на картине
DX, DY = 47, -13                                           # куда сдвинута

r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", P + "amos_int.jpg", "-vf", f"crop={W}:{H}:{X0}:{Y0},scale={W * K}:{H * K}:flags=lanczos",
                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, check=True).stdout
img = np.frombuffer(r, np.uint8).reshape(H * K, W * K, 3).astype(np.float32) / 255
Y, X = (np.mgrid[0:H * K, 0:W * K] + .5) / K


def ell(cx, cy, rx, ry, f=.6):
    """мягкий эллипс: 1 внутри, край f пикселей"""
    d = np.hypot((X - cx) / rx, (Y - cy) / ry)
    return np.clip((1 - d) * min(rx, ry) / f + .5, 0, 1)[..., None]


def line(a, b, w):
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip(((X - a[0]) * (b - a)[0] + (Y - a[1]) * (b - a)[1]) / ((b - a) ** 2).sum(), 0, 1)
    d = np.hypot(X - a[0] - t * (b - a)[0], Y - a[1] - t * (b - a)[1])
    return np.clip((w - d) / .5 + .5, 0, 1)[..., None]


o, al = img.copy(), np.zeros((H * K, W * K, 1), np.float32)
rng = np.random.default_rng(3)
n = rng.random((H, W)).repeat(K, 0).repeat(K, 1)[..., None] * .05


def put(c, a):
    global o, al
    o, al = o * (1 - a) + np.asarray(c, np.float32) * a, np.maximum(al, a)


put((.17, .14, .11) + n, ell(CX, CY + .5, RX + 1, RY + 1.2))                         # обойма люка
put((.34, .30, .25) + n, ell(CX, CY, RX - .5, RY - .4) * (1 - ell(CX, CY + .5, RX - 2, RY - 1.2)))
hole = ell(CX, CY + .3, RX - 4, RY - 2.4)
depth = np.clip((Y - (CY - RY)) / (2 * RY), 0, 1)[..., None]
put(np.array((.20, .16, .12)) * (1 - depth) ** 1.6 + n * (1 - depth) * .6, hole)       # дальняя стенка уходит в темноту
for s in (-5.5, 5.5):                                      # тетива лестницы, дальняя стенка лаза
    put((.36, .27, .18), line((CX + s + 4, CY - RY + 1), (CX + s + 4, CY + 3), 1.1) * hole)
for q, y in enumerate((-9, -4.5, 0)):
    put(np.array((.40, .30, .20)) * (1 - q * .25), line((CX - 1.5, CY + y), (CX + 9.5, CY + y), .8) * hole)
put((0.02, .015, .01), hole * np.clip((Y - CY + 2) / 7, 0, 1)[..., None])
# крышка: та же, из картины, рядом, с тенью
put((.05, .035, .02), ell(CX + DX + 1.5, CY + DY + 3, RX + 1.5, RY + 1.5, 4) * .55)
mv = np.roll(img, (DY * K, DX * K), (0, 1))
put(mv, ell(CX + DX, CY + DY + .6, RX - .2, RY + .6))
e = np.minimum.reduce([X, W - X, Y, H - Y])[..., None]
o = np.dstack([o, al * np.clip(e / 3, 0, 1)]).clip(0, 1)
o = o.reshape(H, K, W, K, 4).mean((1, 3))
os.makedirs(P + "amos_open", exist_ok=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-i", "-", P + "amos_open/cellar_hatch.png"],
               input=(o * 255 + .5).astype(np.uint8).tobytes(), check=True)
j = json.load(open(P + "amos.json"))
j["containers"] = [c for c in j["containers"] if c["id"] != "cellar_hatch"] + [
    {"id": "cellar_hatch", "name": "Чугунный люк", "pos": [7.5, 33.5], "hit": [504, 457, 59, 35], "open": "amos_open/cellar_hatch.png", "patch": [X0, Y0],
     "loot": {}, "to": {"scene": "cellars/fifteen_cellar", "start": [2.9, 3.4]}}]
# сундучок у входа стоит снаружи — заплатка с чистого выреза, без земли вокруг
import amos_paint as ap  # noqa: E402
m = ap.poly(ap.PORCH) * 255
ap.wr(P + "amos_open/porch.png", np.dstack([ap.rd(P + ".src/open/amos3_out.png"), m]), ",crop=80:92:122:490")
j["containers"] = [c for c in j["containers"] if c["id"] != "porch"] + [
    {"id": "porch", "name": "Сундучок у входа", "pos": [5.6, 38.6], "hit": [134, 526, 60, 50], "open": "amos_open/porch.png", "patch": [122, 490],
     "out": True, "loot": {"лом": 1}}]
for k in ("bare", "obj"):
    j.pop(k, None)
json.dump(j, open(P + "amos.json", "w"), ensure_ascii=False, indent=1)
