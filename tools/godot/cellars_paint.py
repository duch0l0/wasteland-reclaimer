"""Картины подвалов → сцены игры: godot/painted/cellars/fifteen_{cellar,saloon_cellar}.json, _int.jpg, _mask.png (питон из Blender, -I).

Исходники .src/open/cellar{1,2}_{in,out}.png (2720×1530, «закрыто» и «всё открыто»); в игру — 75 px/м, 1360×765.
Помарки первой картины берутся исправленными со второй (SWAP: и наоборот, BOTH: в обе). Потом — open_cut.py.
"""
import json
import os
import subprocess

import numpy as np

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../godot/painted/")
W, H = 1360, 765
os.makedirs(P + "cellars", exist_ok=True)        # отдельно от города: ключ его полотна считается по всем картинам папки
SCENES = {1: ("fifteen_cellar", "ПОДВАЛ ДЕДА"), 2: ("fifteen_saloon_cellar", "ПОДВАЛ МО")}
SWAP = {1: [(930, 278, 1035, 398)], 2: []}              # ящик с инструментом: закрыт и открыт поменялись местами (px вида 2000)
BOTH = {1: [], 2: [(1040, 355, 1112, 458)]}             # лампа-подставка у бочек — лишняя


def rd(f):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-vf", f"scale={W}:{H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(H, W, 3).astype(np.float32)


def wr(f, a, *opt):
    pf = "gray" if a.ndim == 2 else "rgb24"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", pf, "-s", f"{W}x{H}", "-i", "-", *opt, f],
                   input=(a.clip(0, 255) + .5).astype(np.uint8).tobytes(), check=True)


def soft(r):
    x0, y0, x1, y1 = (v * W / 2000 for v in r)
    Y, X = np.mgrid[0:H, 0:W]
    return np.clip(np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y]) / 4 + .5, 0, 1)[..., None]


def poly(p, shape, f=1.5):
    """мягкий многоугольник, px"""
    Y, X = np.mgrid[0:shape[0], 0:shape[1]] + .5
    ins, dist = np.zeros(shape, bool), np.full(shape, 1e9)
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        if y0 != y1:
            ins ^= ((Y < y0) != (Y < y1)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
        t = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        dist = np.minimum(dist, np.hypot(X - x0 - t * (x1 - x0), Y - y0 - t * (y1 - y0)))
    return np.clip(np.where(ins, dist, -dist) / f + .5, 0, 1)


def boxes(a, b):
    """подвал деда: сундук и армейский ящик открывались к ближней стене. Сундук — в изножье койки (крышкой к койке), ящик — у бочек
    (крышкой к бочкам). Черновик и его чистовик — cellar1_boxes_{in,out}.png: две панели 380×427 от (510, 328), «закрыто | открыто»"""
    sh = (427, 380)
    q = lambda *p: poly([(x * .38, y * .38) for x, y in p], sh)  # noqa: E731     рамки сняты с вида 2000
    raw = []
    for k in ("in", "out"):
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", P + f".src/open/cellar1_boxes_{k}.png", "-vf", "crop=2720:1528:0:0,scale=760:427:flags=lanczos",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, check=True).stdout
        raw.append(np.frombuffer(r, np.uint8).reshape(427, 760, 3).astype(np.float32))
    draft, (left, right) = raw[0][:, 380:], (raw[1][:, :380].copy(), raw[1][:, 380:].copy())
    trunk = q((670, 622), (765, 586), (937, 680), (934, 768), (840, 810), (674, 732))
    lidup = q((672, 650), (770, 610), (795, 498), (975, 580), (975, 640), (940, 700), (934, 768), (840, 810), (674, 732))
    crate = q((236, 558), (408, 463), (479, 493), (477, 584), (308, 656), (236, 624))
    wall = q((-50, 480), (0, 503), (220, 603), (330, 664), (430, 711), (540, 772), (725, 860), (1050, 700), (1050, 1200), (-50, 1200))
    # пятна чужого пола: тот же бетон рядом, но тон сведён по краям
    for m, (dx, dy) in ((q((530, 655), (600, 622), (690, 585), (690, 835), (640, 815), (535, 768)), (-18, -200)),
                        (q((360, 640), (395, 600), (490, 560), (515, 640), (450, 705), (380, 685)), (160, -130))):
        hard = m > .01
        src = np.roll(left, (-round(dy * .38), -round(dx * .38)), (0, 1))
        known = ~hard & (blur(np.maximum.reduce([trunk, crate, wall]), 2) < .01)
        ring = known & (sum(np.roll(hard, (i, j), (0, 1)) for i in range(-8, 9, 2) for j in range(-8, 9, 2)) > 0)
        d = np.where(ring[..., None], left - src, 0)
        w = ring.astype(np.float32)[..., None]
        for i in range(60):                                # размыв разницы от краёв внутрь
            d, w = (sum(np.roll(v, s, ax) for s in (-1 - i % 4, 0, 1 + i % 4) for ax in (0, 1)) / 6 for v in (d, w))
        fill = src + d / np.maximum(w, 1e-6)
        for p, busy in ((left, np.maximum(trunk, crate)), (right, np.maximum(lidup, crate))):
            k = (m * (1 - busy) * (1 - wall))[..., None]
            p[:] = p * (1 - k) + fill * k
    k = q((222, 489), (388, 400), (412, 476), (404, 478), (242, 556))[..., None]      # крышку ящика чистовик потерял — из черновика
    right = right * (1 - k) + draft * k
    area = poly([(x * .38, y * .38) for x, y in ((205, 450), (390, 380), (600, 470), (700, 520), (790, 475), (985, 560), (985, 745), (725, 870), (225, 640))], sh, 5)[..., None]
    for pic, p in ((a, left), (b, right)):
        pic[328:755, 510:890] = pic[328:755, 510:890] * (1 - area) + p * area


def blur(a, r):
    for ax in (0, 1):
        a = sum(np.roll(a, s, ax) for s in range(-r, r + 1)) / (2 * r + 1)
    return a


def puddle(a):
    """подвал Мо: лужа у ведра — правая половина вышла серой, с прямым краем; в цвет левой (мокрое дерево)"""
    Y, X = np.mgrid[0:H, 0:W]
    k = np.clip(np.minimum.reduce([X - 608, 688 - X, Y - 432, 480 - Y]) / 2, 0, 1) * ((X >= 649) | (Y >= 461))
    lum = a @ np.float32([.3, .59, .11])
    s = blur(a, 2)
    cool = np.clip((s[..., 2] / np.maximum(s[..., 0], 1) - .57) / .06, 0, 1)      # доски тёплые: b/r ≈ 0.5
    white = np.clip((lum - 88) / 20, 0, 1) * (a[..., 2] / np.maximum(a[..., 0], 1) > .6)
    k = blur(k * np.maximum(cool, blur(white, 1) * 1.5).clip(0, 1), 1)[..., None]
    wet = (26 + np.minimum(lum, 110) * .42)[..., None] * np.float32([1.27, .96, .52]) * .86
    return a * (1 - k) + wet * k


for n, (name, sign) in SCENES.items():
    a, b = rd(P + f".src/open/cellar{n}_in.png"), rd(P + f".src/open/cellar{n}_out.png")
    if n == 1:
        a, b = a.copy(), b.copy()
        boxes(a, b)
    for r in SWAP[n]:
        k = soft(r)
        a, b = a * (1 - k) + b * k, b * (1 - k) + a * k
    for r in BOTH[n]:
        a = a + (b - a) * soft(r)
    if n == 2:
        a, b = puddle(a), puddle(b)
    for q in (a, b):                                      # чернота вокруг — ровная
        q[q.max(-1) < 9] = 0
    wr(P + f".src/open/{name}_in.png", a)
    wr(P + f".src/open/{name}_out.png", b)
    wr(P + "cellars/" + name + "_int.jpg", a, "-q:v", "1", "-pix_fmt", "yuvj444p")
    wr(P + "cellars/" + name + "_mask.png", np.full((H, W), 255, np.float32))
    f = P + "cellars/" + name + ".json"
    j = json.load(open(f)) if os.path.exists(f) else {}
    # середина кадра — клетка 6,4: G = ((6.5-4.5)·53.033, 11·26.5165)
    j.update({"map": name, "view": 12, "start": [2.6, 3.2], "rect": [-574, -91, W, H], "house": sign, "ext": name + "_int.jpg",
              "int": name + "_int.jpg", "mask": name + "_mask.png"})
    json.dump(j, open(f, "w"), ensure_ascii=False, indent=1)
    print(name)
