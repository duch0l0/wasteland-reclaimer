"""Силуэт тонкой нарисованной вещи (дерево, столб, арматура) — прямо с картины: в игре она закрывает героя точно по веткам.
Нужен, когда картина и модель каркаса не совпадают (куски, рисованные с генплана).

  trace_prop.py <локация> <имя> <ext.png из --dumpcanvas> Ox,Oy  База_x,База_y  "x,y x,y …" [--порог=75] [--дыра=9]
      Ox,Oy — начало полотна (строка CANVAS); база — точка, где вещь стоит на земле; многоугольник — границы вещи. Всё в px G.
      → "traced" локации: at [x,z], r — полоски [u0, v0, u1, v1] в метрах: вправо по экрану и вверх от базы.
  Старую модель каркаса убрать (DROP в export_map.py), преграду поставить в dress ("cyl:0.25,0.4").
"""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mosaic  # noqa: E402
import pygame  # noqa: E402

a = [v for v in sys.argv[1:] if not v.startswith("--")]
o = dict(v[2:].split("=", 1) for v in sys.argv[1:] if v.startswith("--"))
loc, name, pic = a[:3]
ox, oy = map(int, a[3].split(","))
bx, by = map(float, a[4].split(","))
poly = [tuple(map(int, p.split(","))) for p in a[5].split()]
x0, y0 = min(p[0] for p in poly), min(p[1] for p in poly)
w, h = max(p[0] for p in poly) - x0, max(p[1] for p in poly) - y0
img = pygame.image.load(pic)
zone = pygame.Surface((w, h))
pygame.draw.polygon(zone, (255, 255, 255), [(x - x0, y - y0) for x, y in poly])
T, gap = float(o.get("порог", 75)), int(o.get("дыра", 9))
m = pygame.mask.Mask((w, h))
for y in range(h):
    for x in range(w):
        q = (x + x0 - ox, y + y0 - oy)
        if zone.get_at((x, y))[0] and img.get_rect().collidepoint(q):
            c = img.get_at(q)
            if c.r * .5 + c.g * .35 + c.b * .15 < T and c.r + c.g + c.b > 12:
                m.set_at((x, y))
keep = pygame.mask.Mask((w, h))
for c in m.connected_components(40):
    keep.draw(c, (0, 0))
K, KV = mosaic.K, mosaic.K * mosaic.C30
rects, open_ = [], {}
for y in range(h + 1):
    runs, x = [], 0
    while y < h and x < w:
        if keep.get_at((x, y)):
            s = e = x
            while x < w and x - e <= gap:
                if keep.get_at((x, y)):
                    e = x
                x += 1
            runs.append((s, e + 1))
        else:
            x += 1
    new = {}
    for r in runs:           # похожую полоску строкой выше продолжаем — меньше прямоугольников
        k = next((k for k in open_ if abs(k[0] - r[0]) <= 1 and abs(k[1] - r[1]) <= 1), None)
        new[k or r] = open_.pop(k) if k else y
    for k, s in open_.items():
        rects.append([round((k[0] + x0 - bx) / K, 3), round((by - y - y0) / KV, 3), round((k[1] + x0 - bx) / K, 3), round((by - s - y0) / KV, 3)])
    open_ = new
at = [round(v + .5, 2) for v in mosaic.at_of(bx, by)]
f = os.path.join(mosaic.ROOT, loc + ".json")
j = json.load(open(f, encoding="utf-8"))
j["traced"] = [t for t in j.get("traced", []) if t["name"] != name] + [{"name": name, "at": at, "r": rects}]
s = json.dumps({k: v for k, v in j.items() if k not in ("traced", "open")}, ensure_ascii=False, indent=1)
if j.get("open"):
    s = s[:-2] + ',\n "open": [\n' + ",\n".join("  " + json.dumps(q, separators=(",", ":")) for q in j["open"]) + "\n ]\n}"
s = s[:-2] + ',\n "traced": [\n' + ",\n".join("  " + json.dumps(t, ensure_ascii=False, separators=(",", ":")) for t in j["traced"]) + "\n ]\n}"
open(f, "w", encoding="utf-8").write(s)
print(name, "стоит на", at, "полосок", len(rects))
