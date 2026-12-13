"""Проходимость всей локации на картине: куда герой может зайти. Проверять после каждого нового куска.

  .venv/bin/python -I tools/godot/walk_check.py <локация> <выход.png> [--слой=ext|int] [--от=x,z]
Красное — каркас не пускает, жёлтое — не пускает нарисованный предмет, голубое — свободно, но не дойти.
Без точек — можно ходить. Должно быть: мебель, прилавки, бочки, урны — закрыты; мелкий мусор, люки, настилы — чисто.
Рядом <выход>.json (занятые клетки) и печать: рамка картины в G — чтобы резать по координатам.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mosaic  # noqa: E402
import mosaic_tile as T  # noqa: E402
import pygame  # noqa: E402

a = [v for v in sys.argv[1:] if not v.startswith("--")]
o = dict(v[2:].split("=", 1) for v in sys.argv[1:] if v.startswith("--"))
loc, out = a[0], os.path.abspath(a[1])
js = os.path.splitext(out)[0] + ".json"
with tempfile.TemporaryDirectory() as tmp:
    ox, oy, w, h = T.canvas(loc, tmp)
    pic = pygame.image.load(os.path.join(tmp, o.get("слой", "ext") + ".png"))
log = T.godot(f"--painted=res://painted/{loc}", f"--dumpgrid={js}", "--noactors")
print("\n".join(l[:400] for l in log.splitlines() if l.startswith(("OBJ мелк", "МОЗ", "OBJ пол"))))
g = json.load(open(js))
c = g["cell"]
solid, obj = {tuple(v) for v in g["solid"]}, {tuple(v) for v in g["obj"]}
st = [float(v) for v in o["от"].split(",")] if "от" in o else json.load(open(os.path.join(mosaic.ROOT, loc + ".json")))["start"]
s0 = (int(st[0] / c), int(st[1] / c))
W, H = round(150 / c), round(100 / c)
seen, q = {s0}, [s0]
while q:
    x, y = q.pop()
    for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
        if n not in seen and n not in solid and n not in obj and 0 <= n[0] < W and 0 <= n[1] < H:
            seen.add(n)
            q.append(n)
big = pygame.Surface((w, h))
big.blit(pic, (0, 0))
for x in range(W):
    for y in range(H):
        col = (255, 60, 60) if (x, y) in solid else (255, 220, 0) if (x, y) in obj else None if (x, y) in seen else (80, 200, 255)
        if col:
            px, py = mosaic.g((x + .5) * c, (y + .5) * c)
            pygame.draw.circle(big, col, (round(px - ox), round(py - oy)), 3)
pygame.image.save(big, out)
print("G", ox, oy, w, h)
