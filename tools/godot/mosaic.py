"""Мозаика нарисованных кадров: у всех кадров одна камера (юго-восток, 30°) и один масштаб — 75 px на метр,
поэтому кадр — это просто окно в общей «картине города». Здесь — общие пиксельные координаты (G) и подбор кадров.

  mosaic.py где <x,z[,h]>...             точка карты → пиксель общей картины G
  mosaic.py кадры <сцена>...              рамки кадров в G (по godot/painted/<сцена>.json: at, zoom, size)
  mosaic.py подобрать <x0,z0,x1,z1> <W>x<H> [--к=<сцена> --перекрытие=300]
        центр кадра W×H, в который влезает прямоугольник карты (дом с крышей ~4 м); с --к — сдвиг так,
        чтобы перекрытие с соседним кадром было не меньше заданного

Кадр в json: "at" — клетка центра (центр = at + 0.5), "zoom" = H / 75, "size" — [W, H] (по умолчанию 1600×900).
"""
import json
import math
import os
import sys

K = 75.0
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "godot", "painted")
C30, S30 = math.cos(math.radians(30)), math.sin(math.radians(30))
D = (C30 / math.sqrt(2), S30, C30 / math.sqrt(2))          # от цели к камере
F = tuple(-x for x in D)
_r = (-F[2], 0.0, F[0])
_n = math.sqrt(sum(x * x for x in _r))
R = tuple(x / _n for x in _r)
U = (R[1] * F[2] - R[2] * F[1], R[2] * F[0] - R[0] * F[2], R[0] * F[1] - R[1] * F[0])


def save_loc(f, j):
    """json локации: "open" и "traced" — по строке на запись, иначе файл растёт на тысячи строк."""
    s = json.dumps({k: v for k, v in j.items() if k not in ("traced", "open")}, ensure_ascii=False, indent=1)
    for k in ("open", "traced"):
        if j.get(k):
            s = s[:-2] + ',\n "%s": [\n' % k + ",\n".join("  " + json.dumps(q, ensure_ascii=False, separators=(",", ":")) for q in j[k]) + "\n ]\n}"
    open(f, "w", encoding="utf-8").write(s)


def g(x, z, h=0.0):
    """точка карты (x, z, высота) → пиксель общей картины"""
    v = (x, h, z)
    return (sum(v[i] * R[i] for i in range(3)) * K, -sum(v[i] * U[i] for i in range(3)) * K)


def frame(name):
    j = json.load(open(os.path.join(ROOT, name + ".json"), encoding="utf-8"))
    w, h = j.get("size", [1600, 900])
    cx, cy = g(j["at"][0] + 0.5, j["at"][1] + 0.5)
    return (cx - w / 2, cy - h / 2, w, h)


def fit(x0, z0, x1, z1, w, h, top=4.5):
    pts = [g(x, z, hh) for x in (x0, x1 + 1) for z in (z0, z1 + 1) for hh in (0.0, top)]
    cx = (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2
    cy = (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2
    bw = max(p[0] for p in pts) - min(p[0] for p in pts)
    bh = max(p[1] for p in pts) - min(p[1] for p in pts)
    return cx, cy, bw, bh


def at_of(cx, cy):
    """центр кадра в G → клетка карты at (на земле)"""
    # g линейна: решаем g(x, z) = (cx, cy) при h = 0
    a = (R[0] * K, R[2] * K, -U[0] * K, -U[2] * K)
    det = a[0] * a[3] - a[1] * a[2]
    x = (cx * a[3] - a[1] * cy) / det
    z = (a[0] * cy - a[2] * cx) / det
    return x - 0.5, z - 0.5


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "где":
        for s in sys.argv[2:]:
            v = [float(t) for t in s.split(",")]
            print(s, "->", tuple(round(c, 1) for c in g(*v)))
    elif cmd == "кадры":
        for n in sys.argv[2:]:
            x, y, w, h = frame(n)
            print(f"{n}: x {x:.0f}..{x + w:.0f}  y {y:.0f}..{y + h:.0f}  ({w}×{h})")
    elif cmd == "подобрать":
        x0, z0, x1, z1 = map(float, sys.argv[2].split(","))
        w, h = map(int, sys.argv[3].split("x"))
        opt = dict(a.lstrip("-").split("=", 1) for a in sys.argv[4:])
        cx, cy, bw, bh = fit(x0, z0, x1, z1, w, h)
        print(f"дом в G: {bw:.0f}×{bh:.0f} px, центр {cx:.0f},{cy:.0f}; запас кадра {w - bw:.0f}×{h - bh:.0f}")
        if "к" in opt:
            nx, ny, nw, nh = frame(opt["к"])
            ov = float(opt.get("перекрытие", 300))
            # сдвигаем центр к соседу в пределах запаса, пока перекрытие по x не станет ≥ ov
            left = cx - w / 2
            if left > nx + nw - ov:
                cx -= min(left - (nx + nw - ov), (w - bw) / 2)
            right = cx + w / 2
            if right < nx + ov:
                cx += min(nx + ov - right, (w - bw) / 2)
            l2 = cx - w / 2
            print(f"перекрытие с {opt['к']} по x: {nx + nw - l2:.0f} px; по y: {min(ny + nh, cy + h / 2) - max(ny, cy - h / 2):.0f} px")
        ax, az = at_of(cx, cy)
        print(f"центр кадра G {cx:.0f},{cy:.0f} → at ≈ [{ax:.2f}, {az:.2f}] (в json — округлить и пересчитать)")
