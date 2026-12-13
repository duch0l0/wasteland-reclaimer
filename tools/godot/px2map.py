"""Пиксель нарисованного кадра (1600×900) ↔ точка карты; камера — из godot/painted/<имя>.json.

  px2map.py laundry 401,505 крат=445,520      пиксель низа предмета → x,y карты (на земле)
  px2map.py laundry --map 34.5,46.5 24.3,42.7,1.6   точка карты (и высота, м) → пиксель

Нужен, чтобы ставить в 3D то, что дорисовал художник: низ предмета на картине → место на карте.
Центр круглой вещи — на её радиус дальше от камеры: вычесть r·0.7 из обеих координат.
"""
import json
import math
import os
import sys

W, H = 1600, 900
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "godot", "painted")


class Cam:
    def __init__(self, name):
        j = json.load(open(os.path.join(ROOT, name + ".json"), encoding="utf-8"))
        self.t = (j["at"][0] + 0.5, 0.0, j["at"][1] + 0.5)
        self.k = H / float(j["zoom"])
        c30, s30 = math.cos(math.radians(30)), math.sin(math.radians(30))
        d = (c30 / math.sqrt(2), s30, c30 / math.sqrt(2))   # от цели к камере (юго-восток, 30° сверху)
        self.f = tuple(-x for x in d)
        r = (self.f[1] * 0 - self.f[2] * 1, self.f[2] * 0 - self.f[0] * 0, self.f[0] * 1 - self.f[1] * 0)
        n = math.sqrt(sum(x * x for x in r))
        self.r = tuple(x / n for x in r)
        f, r = self.f, self.r
        self.u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])

    def proj(self, x, y, h=0.0):
        v = (x - self.t[0], h - self.t[1], y - self.t[2])
        return (W / 2 + sum(v[i] * self.r[i] for i in range(3)) * self.k,
                H / 2 - sum(v[i] * self.u[i] for i in range(3)) * self.k)

    def unproj(self, px, py, h=0.0):
        a, b = (px - W / 2) / self.k, (H / 2 - py) / self.k
        p0 = tuple(self.t[i] + self.r[i] * a + self.u[i] * b for i in range(3))
        s = (h - p0[1]) / self.f[1]
        return (p0[0] + self.f[0] * s, p0[2] + self.f[2] * s)


if __name__ == "__main__":
    cam = Cam(sys.argv[1])
    if len(sys.argv) > 2 and sys.argv[2] == "--map":
        for s in sys.argv[3:]:
            v = [float(x) for x in s.split(",")]
            print(s, "->", tuple(round(c) for c in cam.proj(v[0], v[1], v[2] if len(v) > 2 else 0.0)))
    else:
        for s in sys.argv[2:]:
            name, _, xy = s.rpartition("=")
            x, y = cam.unproj(*map(float, xy.split(",")))
            print(f"{name or xy}: {x:.2f},{y:.2f}")
