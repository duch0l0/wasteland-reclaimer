"""Маска предметов нарисованной сцены — правда о том, что где стоит, берётся с самой картины.

  .venv/bin/python tools/godot/paint_objmask.py <имя> <правка_маски.jpg|png> [превью.png]

<правка_маски> — правка мастера (int) нейросетью: «залей висящее бельё и верёвки #00FFFF, всё, что стоит
или лежит на земле, #FF00FF; землю, пол, лужи, тени и сам дом не трогай» (промпт — в docs/furnish/painted_pipeline.md).
Пишет godot/painted/<имя>_obj.png — метки кусков-предметов: R,G — номер куска, B — класс ×60
(60 — препятствие выше ~15 см: мебель, бочки, мешки, столбы; 120 — висящее бельё; 180 — плоский мусор на полу:
обрезки, щепки, тряпки — по нему ходят). Куски режутся по тёмным контурам, которые нейросеть рисует вокруг
каждого предмета: в игре каждый кусок получает хозяина — 3D-двойника, и прячет героя только он.
И <имя>_obj.json: пятна-препятствия (точки и коробка-оценка для нарисованного без двойника) и куски (точки).
"""
import json
import math
import os
import subprocess
import sys
import tempfile

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from px2map import Cam, ROOT, W, H  # noqa: E402

MIN_PX = 25          # мельче — шум правки
FLAT_H = 0.15        # ниже — плоское: по нему ходят (таз 18 см — уже препятствие)
SAMPLES = 80         # точек на пятно для сверки с каркасом


def dilate(m, r):
    k = pygame.mask.Mask((2 * r + 1, 2 * r + 1), fill=True)
    return m.convolve(k, pygame.mask.Mask(m.get_size()), (-r, -r))


def classify(src):
    # пурпур (стоит/лежит) → R, бирюза (висит) → G; ffmpeg вместо numpy
    tmp = os.path.join(tempfile.mkdtemp(), "cls.png")
    expr = ("format=gbrp,scale=%d:%d:flags=area,geq="
            "r='255*gt(r(X,Y),110)*gt(b(X,Y),110)*lt(g(X,Y),90)':"
            "g='255*lt(r(X,Y),110)*gt(g(X,Y),140)*gt(b(X,Y),140)':b='0',format=rgb24") % (W, H)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf", expr, tmp], check=True)
    s = pygame.image.load(tmp)
    stand = pygame.mask.from_threshold(s, (255, 0, 0, 255), (100, 100, 100, 255))
    hang = pygame.mask.from_threshold(s, (0, 255, 0, 255), (100, 100, 100, 255))
    return stand, hang


def enclosed(comp, stand):
    # вода в тазу тоже бирюзовая — бирюзу, окружённую пурпуром, считаем предметом
    hit = tot = 0
    for x, y in comp.outline(2):
        for dx, dy in ((4, 0), (-4, 0), (0, 4), (0, -4), (3, 3), (-3, 3), (3, -3), (-3, -3)):
            q = (x + dx, y + dy)
            if 0 <= q[0] < W and 0 <= q[1] < H and not comp.get_at(q):
                tot += 1
                hit += stand.get_at(q)
    return tot > 0 and hit / tot >= 0.45


def pixels(comp):
    out = []
    for r in comp.get_bounding_rects():
        for y in range(r.top, r.bottom):
            for x in range(r.left, r.right):
                if comp.get_at((x, y)):
                    out.append((x, y))
    return out


def fills(src):
    # чистая заливка без контуров: тёмные контуры нейросети режут пятно на отдельные предметы
    tmp = os.path.join(tempfile.mkdtemp(), "fill.png")
    expr = ("format=gbrp,scale=%d:%d:flags=area,geq="
            "r='255*gt(r(X,Y),185)*gt(b(X,Y),185)*lt(g(X,Y),80)':"
            "g='255*lt(r(X,Y),80)*gt(g(X,Y),185)*gt(b(X,Y),185)':b='0',format=rgb24") % (W, H)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf", expr, tmp], check=True)
    s = pygame.image.load(tmp)
    return (pygame.mask.from_threshold(s, (255, 0, 0, 255), (100, 100, 100, 255)),
            pygame.mask.from_threshold(s, (0, 255, 0, 255), (100, 100, 100, 255)))


def split(comp, fill):
    # пятно → куски-предметы: связные куски заливки, контуры между ними раздаются соседям
    pieces = [p for p in comp.overlap_mask(fill, (0, 0)).connected_components(6)]
    if not pieces:
        return [comp]
    left = comp.copy()
    for p in pieces:
        left.erase(p, (0, 0))
    for _ in range(4):
        if not left.count():
            break
        for p in pieces:
            g = dilate(p, 1).overlap_mask(left, (0, 0))
            p.draw(g, (0, 0))
            left.erase(g, (0, 0))
    if left.count():
        max(pieces, key=lambda m: m.count()).draw(left, (0, 0))
    return pieces


def main():
    name, src = sys.argv[1], sys.argv[2]
    prev = sys.argv[3] if len(sys.argv) > 3 else None
    cam = Cam(name)
    j = json.load(open(os.path.join(ROOT, name + ".json"), encoding="utf-8"))
    stand, hang = classify(src)
    fill_m, fill_c = fills(src)
    stand = dilate(stand, 1)                 # контуры заливки — внутрь предмета
    hang = dilate(hang, 1)
    hang.erase(stand, (0, 0))
    for comp in hang.connected_components(1):
        if enclosed(comp, stand):
            stand.draw(comp, (0, 0))
            hang.erase(comp, (0, 0))
            fill_m.draw(comp.overlap_mask(fill_c, (0, 0)), (0, 0))
    for m in (stand, hang):
        for comp in m.connected_components(1):
            if comp.count() < MIN_PX:
                m.erase(comp, (0, 0))

    c30 = math.cos(math.radians(30))
    comps, pieces = [], []                   # pieces: (маска, класс 1 препятствие / 2 бельё / 3 плоское)
    for comp in stand.connected_components(MIN_PX):
        px = pixels(comp)
        xs = [p[0] for p in px]
        ys = [p[1] for p in px]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        wpx, hpx = x1 - x0 + 1, y1 - y0 + 1
        # оценка: квадратный след на полу (на экране — ромб шириной wpx и высотой wpx/2), низ пятна — его ближний угол
        s = max(0.12, wpx / (math.sqrt(2) * cam.k))
        h = (hpx - wpx / 2) / (cam.k * c30)   # высота над следом: у плоского высота пятна ≈ его след
        if h < FLAT_H:
            pieces.append((comp, 3))
            continue
        low = sorted(p[0] for p in px if p[1] >= y1 - 2)
        xb = low[len(low) // 2]
        cx, cz = cam.unproj(xb, y1 - wpx / 4, 0.0)
        step = max(1, len(px) // SAMPLES)
        ids = []
        for pc in split(comp, fill_m):
            pieces.append((pc, 1))
            ids.append(len(pieces))
        comps.append({"bbox": [x0, y0, x1, y1], "n": len(px), "ids": ids,
                      "box": [round(cx, 3), round(cz, 3), round(s, 3), round(h, 3)],
                      "pts": [list(p) for p in px[::step]]})
    for comp in hang.connected_components(MIN_PX):
        for pc in split(comp, fill_c):
            pieces.append((pc, 2))

    # метки: R,G — номер куска (16 бит), B — класс ×60 (60 препятствие, 120 бельё, 180 плоское)
    out = pygame.Surface((W, H))
    out.fill((0, 0, 0))
    plist = []
    for i, (m, cls) in enumerate(pieces, 1):
        out.blit(m.to_surface(setcolor=(i & 255, i >> 8, cls * 60, 255), unsetcolor=(0, 0, 0, 0)), (0, 0))
        if cls != 3:
            px = pixels(m)
            step = max(1, len(px) // 24)
            plist.append({"id": i, "cls": cls, "pts": [list(p) for p in px[::step]]})
    base = j.get("obj", name + "_obj.png")
    pygame.image.save(out, os.path.join(ROOT, base))
    with open(os.path.join(ROOT, base.rsplit(".", 1)[0] + ".json"), "w", encoding="utf-8") as f:
        json.dump({"size": [W, H], "count": len(pieces), "comps": comps, "pieces": plist}, f, ensure_ascii=False)
    print("препятствий: %d пятен, кусков-предметов %d (из них бельё %d, плоский мусор %d)"
          % (len(comps), len(pieces), sum(c == 2 for _, c in pieces), sum(c == 3 for _, c in pieces)))

    if prev:
        bg = pygame.transform.smoothscale(pygame.image.load(os.path.join(ROOT, j["int"])), (W, H))
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 110))
        bg.blit(dim, (0, 0))
        for i, (m, cls) in enumerate(pieces, 1):
            col = (255, 230, 0, 150) if cls == 3 else \
                ((i * 97) % 200 + 55, (i * 57) % 200 + 55, (i * 151) % 200 + 55, 170)
            bg.blit(m.to_surface(setcolor=col, unsetcolor=(0, 0, 0, 0)), (0, 0))
        pygame.image.save(bg, prev)


if __name__ == "__main__":
    main()
