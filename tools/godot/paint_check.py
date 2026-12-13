"""Сверка картины с 3D: следы предметов карты и обстановки дома (dress/add/lines) поверх картины.

  .venv/bin/python tools/godot/paint_check.py laundry godot/painted/laundry_int_rich.jpg /tmp/check.png

Красное — препятствия карты, синее — проходимое, жёлтое — dress дома, зелёное — верёвки.
Нарисованный предмет без следа под ним — в 3D его нет (Рид пройдёт насквозь): поставить в dress
по px2map.py. След без предмета — убрать из 3D или дорисовать правкой картины.
"""
import json
import math
import os
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from px2map import Cam  # noqa: E402

G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "godot")


def main(name, src, out):
    cam = Cam(name)
    pj = json.load(open(os.path.join(G, "painted", name + ".json"), encoding="utf-8"))
    sign = pj["house"]
    m = json.load(open(os.path.join(G, "data", "maps", "town.json"), encoding="utf-8"))
    hr = json.load(open(os.path.join(G, "data", "prop_models.json"), encoding="utf-8"))["houses"].get(sign, {})
    pygame.init()
    img = pygame.transform.smoothscale(pygame.image.load(src), (1600, 900))
    ov = pygame.Surface((1600, 900), pygame.SRCALPHA)
    font = pygame.font.SysFont("dejavusans", 10)
    labels = []

    def quad(x0, y0, x1, y1, col, label):
        pts = [cam.proj(x0, y0), cam.proj(x1, y0), cam.proj(x1, y1), cam.proj(x0, y1)]
        if all(not (-50 < p[0] < 1650 and -50 < p[1] < 950) for p in pts):
            return
        pygame.draw.polygon(ov, col + (60,), pts)
        pygame.draw.polygon(ov, col + (230,), pts, 1)
        labels.append((cam.proj((x0 + x1) / 2, (y0 + y1) / 2), label))

    cx, cy = pj["at"]
    for p in m["props"]:
        if abs(p["x"] - cx) > 18 or abs(p["y"] - cy) > 18 or p["n"].startswith(("wall", "vwall")):
            continue
        quad(p["x"], p["y"], p["x"] + p["fw"], p["y"] + p["fh"], (255, 60, 60) if p["b"] else (90, 160, 255), p["n"][:14])
    for a in hr.get("add", []):
        quad(a[1], a[2], a[1] + a[3], a[2] + a[4], (255, 160, 0), a[0][:14])
    for d in hr.get("dress", []):
        if d[0].startswith(("box:", "cyl:")):
            v = d[0][4:].split("#")[0].split(",")
            if d[0].startswith("cyl:"):
                w = dd = float(v[0])
            else:
                w, dd = float(v[0]) / 2, float(v[2]) / 2
                r = float(d[3])
                c, s = abs(math.cos(r)), abs(math.sin(r))
                w, dd = w * c + dd * s, w * s + dd * c
        else:
            w = dd = (float(d[5]) if len(d) > 5 else 0.5) / 2
        quad(d[1] - w, d[2] - dd, d[1] + w, d[2] + dd, (255, 230, 0), d[0].split("#")[0][:12])
    for ln in hr.get("lines", []):
        pygame.draw.line(ov, (0, 255, 120, 255), cam.proj(*ln[0]), cam.proj(*ln[1]), 3)
    img.blit(ov, (0, 0))
    for (x, y), t in labels:
        s = font.render(t, True, (255, 255, 255), (0, 0, 0))
        img.blit(s, (x - s.get_width() / 2, y + 3))
    pygame.image.save(img, out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
