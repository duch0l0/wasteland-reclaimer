"""Перенос дверей на видимые стены: коллаж 4×3 клетки по 688×512 (полотно 1:1) с черновыми дверями → правка нейросетью → вклейка.

  python3.13 -I tools/godot/door_move.py in          → painted/.src/open/doors_in.png (черновик: дверь закрыта, старая заделана)
Клетка: (сцена, "ext"|"int", середина проёма x, z, что: дверь h / заделка). Порядок клеток — CELLS.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ground as G  # noqa: E402

KX, KY, KH = 53.033, 26.5165, 64.95
CW, CH = 688, 512
SRC = os.path.join(G.mosaic.ROOT, ".src/open")
# сцена, слой, ось стены, начало, конец, поперёк, высота, дверь?, цвет
CELLS = [("sheriffin", "ext", "x", 24, 26, 68.0, 1.95, 1, (92, 66, 44)), ("clinicin", "ext", "x", 49, 51, 67.0, 2.1, 1, (70, 112, 108)),
         ("councilin", "ext", "x", 68, 70, 67.0, 2.0, 1, (104, 62, 40)), ("sheriffin", "int", "x", 24, 26, 55.95, 2.1, 0, (110, 84, 58)),
         ("sheriffin", "int", "x", 24, 26, 68.0, .95, 1, (92, 66, 44)), ("clinicin", "int", "x", 49, 51, 67.0, .95, 1, (70, 112, 108)),
         ("councilin", "int", "x", 68, 70, 67.0, .95, 1, (104, 62, 40)), ("clinicin", "int", "x", 43, 45, 55.95, 2.1, 0, (176, 170, 150)),
         ("councilin", "int", "x", 62, 64, 54.95, 2.1, 0, (112, 88, 60)), ("waterin", "int", "z", 29, 30, 135.95, 2.1, 0, (96, 108, 84)),
         ("officein", "int", "z", 60, 61, 122.95, 2.1, 0, (116, 84, 58)), ("storein", "ext", "", 0, 0, 0, 0, 0, ())]


def origin(c):
    """левый верх клетки в общих px G"""
    _, _, ax, a, b, q, h, *_ = c
    if not ax:
        x, z = 57, 14.5
    else:
        x, z = ((a + b) / 2, q) if ax == "x" else (q, (a + b) / 2)
    return round((x - z) * KX - CW / 2), round((x + z) * KY - h * KH / 2 - CH / 2)


def pic(scene, layer, cache={}):
    if (scene, layer) not in cache:
        if layer == "ext":
            j = json.load(open(os.path.join(G.FIN, "fifteen.json")))
            cache[scene, layer] = G.load(os.path.join(G.FIN, "fifteen_ext.jpg")), j["canvas"][:2]
        else:
            j = json.load(open(os.path.join(G.mosaic.ROOT, scene + ".json")))
            cache[scene, layer] = G.load(os.path.join(G.mosaic.ROOT, j["int"])), j["rect"][:2]
    return cache[scene, layer]


def cell(c):
    im, o = pic(c[0], c[1])
    x, y = origin(c)
    x, y = x - o[0], y - o[1]
    r = np.zeros((CH, CW, 3), np.uint8)
    ya, xa, yb, xb = max(0, y), max(0, x), min(im.shape[0], y + CH), min(im.shape[1], x + CW)
    r[ya - y:yb - y, xa - x:xb - x] = im[ya:yb, xa:xb]
    return r


def draft(r, c):
    """черновая створка или заделка: четырёхугольник в плоскости стены"""
    _, _, ax, a, b, q, h, door, col = c
    if not ax:
        return r
    X0, Y0 = origin(c)
    s = 1 if ax == "x" else -1
    Y, X = np.mgrid[:CH, :CW].astype(np.float32)
    gx, gy = X + X0, Y + Y0
    u = (gx / KX + q) if ax == "x" else (q - gx / KX)          # вдоль стены
    v = ((u + q) * KY - gy) / KH                               # высота
    m = (u > a) & (u < b) & (v > 0) & (v < h)
    d = np.array(col, np.float32)
    k = np.ones((CH, CW), np.float32)
    if door:
        k[(np.abs(u - (a + b) / 2) < .035) | (u < a + .09) | (u > b - .09) | (v > h - .09)] = .35
        for p in (.25, .78):
            k[np.abs(v - h * p) < .05] *= .6
        k[((u * 6) % 1) < .12] *= .75
    else:
        k[((u * 3) % 1) < .06] = .7
    o = r.copy()
    o[m] = (d * k[..., None])[m].clip(0, 255).astype(np.uint8)
    return o


if __name__ == "__main__" and sys.argv[1:2] == ["in"]:
    cs = [cell(c) for c in CELLS]
    os.makedirs(SRC, exist_ok=True)
    grid = lambda q: np.concatenate([np.concatenate(q[i:i + 4], 1) for i in (0, 4, 8)], 0)  # noqa: E731
    G.save(os.path.join(SRC, "doors_orig.png"), grid(cs))
    G.save(os.path.join(SRC, "doors_in.png"), grid([draft(r, c) for r, c in zip(cs, CELLS)]))


# заделка там, где нейросеть оставила дверь: (клетка, клетка-источник, сдвиг вдоль стены м, ось источника, поперёк, растяжка по высоте)
CLONE = {3: (0, 2.2, "x", 68.0, 1.85 / 2.1, 0), 9: (9, 1.6, None, None, 1.0, 0), 10: (10, -1.6, None, None, 1.0, -.5)}

TOP = {10: 2.75, 9: 2.95}
GAIN = {3}           # дверь на картине выше каркаса


def wall_uv(c, X0, Y0, ax, q):
    Y, X = np.mgrid[:CH, :CW].astype(np.float32)
    gx, gy = X + X0, Y + Y0
    u = (gx / KX + q) if ax == "x" else (q - gx / KX)
    v = ((u + q) * KY - gy) / KH
    return u, v


def to_px(u, v, ax, q, X0, Y0):
    x, z = (u, q) if ax == "x" else (q, u)
    return (x - z) * KX - X0, (x + z) * KY - v * KH - Y0


def clone(out, cells):
    """out — коллаж-результат; заделывает двери клеток CLONE текстурой стены из источника"""
    o = out.copy()
    for k, (src, du, sax, sq, sv, wide) in CLONE.items():
        c = CELLS[k]
        _, _, ax, a, b, q, h, *_ = c
        X0, Y0 = origin(c)
        u, v = wall_uv(c, X0, Y0, ax, q)
        e = .06
        m = (u > a - e - max(wide, 0)) & (u < b + e - min(wide, 0)) & (v > .04) & (v < TOP.get(k, h + .04))
        s = CELLS[src]
        SX0, SY0 = origin(s)
        px, py = to_px(u + du, v * sv, sax or ax, sq or q, SX0, SY0)
        sx = np.clip(np.round(px).astype(int), 0, CW - 1)
        sy = np.clip(np.round(py).astype(int), 0, CH - 1)
        cs, cd = cells(out, src), cells(o, k)
        w = np.clip(np.minimum.reduce([(u - (a - e - max(wide, 0))) / .12, ((b + e - min(wide, 0)) - u) / .12, np.full(u.shape, 1.0)]), 0, 1)[..., None]
        patch = cs[sy, sx].astype(np.float32)
        if k in GAIN:                       # чужая стена темнее: тон по соседним кускам этой же стены
            ring = (((u > a - .8) & (u < a - .2)) | ((u > b + .2) & (u < b + .8))) & (v > .1) & (v < h)
            g = cd[ring].reshape(-1, 3).mean(0) / np.maximum(patch[m].mean(0), 1)
            patch = patch * np.clip(g, .6, 1.8)
        cd[m] = (cd[m] * (1 - w[m]) + patch[m] * w[m]).astype(np.uint8)
    return o


def cellview(img, k):
    r, c = divmod(k, 4)
    return img[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW]


if __name__ == "__main__" and sys.argv[1:2] == ["fix"]:
    out = G.load(os.path.join(SRC, "doors_out.png"))
    G.save(os.path.join(SRC, "doors_out_fix.png"), clone(out, cellview))


# ── вклейка ────────────────────────────────────────────────────────────────────────────────────────────
#   python3.13 -I tools/godot/door_move.py paste   (после room_doors.py и open_cut.py)
# закрытый вид (заделки, низкие двери) впекается в int-картины комнат — всегда поверх копии в .src/open/int_orig/;
# открытый — заплатками: int/bare для низких дверей, для фасадов "shut" (закрытая дверь поверх старой стены)
# и "ext_open" (открытая поверх закрытой).
IDS = {0: "sheriff_door", 1: "clinic_door", 2: "council_door", 4: "sheriff_door", 5: "clinic_door", 6: "council_door"}
BAKE = [3, 4, 5, 6, 7, 8, 9, 10]
PAD = {3: 40, 7: 40, 8: 40, 9: 40, 10: 40}          # заделка: рядом; дверь: створка распахнута наружу


def box(a, r):
    a = np.pad(a, [(r, r), (r, r)] + [(0, 0)] * (a.ndim - 2), mode="edge")
    for ax in (0, 1):
        a = sum(np.roll(a, d, ax) for d in range(-r, r + 1)) / (2 * r + 1)
    return a[r:-r, r:-r]


def around(k):
    """рамка в px клетки вокруг проёма"""
    c = CELLS[k]
    _, _, ax, a, b, q, h, *_ = c
    X0, Y0 = origin(c)
    p = [to_px(u, v, ax, q, X0, Y0) for u in (a, b) for v in (0, max(h, TOP.get(k, 0)))]
    xs, ys = [t[0] for t in p], [t[1] for t in p]
    d = PAD.get(k, 110)
    return max(0, int(min(xs)) - d), max(0, int(min(ys)) - d), min(CW, int(max(xs)) + d), min(CH, int(max(ys)) + d + 30)


def alpha(A, B, r):
    """где правка изменила картинку (как open_cut.cut), края рамки сведены в ноль; во всю клетку"""
    x0, y0, x1, y1 = r
    a, b = A[y0:y1, x0:x1].astype(np.float32) / 255, B[y0:y1, x0:x1].astype(np.float32) / 255
    d = np.abs(box(a, 1) - box(b, 1)).max(-1)
    m = box((d > .055).astype(np.float32), 2) > .3
    m = box(m.astype(np.float32), 4) > .05
    al = np.clip(box(m.astype(np.float32), 3) * 1.15, 0, 1)
    h, w = al.shape
    e = np.minimum.reduce([np.broadcast_to(np.arange(w), (h, w)), np.broadcast_to(np.arange(w)[::-1], (h, w)),
                           np.broadcast_to(np.arange(h)[:, None], (h, w)), np.broadcast_to(np.arange(h)[::-1, None], (h, w))])
    out = np.zeros((CH, CW), np.float32)
    out[y0:y1, x0:x1] = al * np.clip(e / 4, 0, 1)
    return out


def png(path, rgb, al, r):
    import subprocess
    x0, y0, x1, y1 = r
    o = np.dstack([rgb[y0:y1, x0:x1], (al[y0:y1, x0:x1] * 255 + .5).astype(np.uint8)])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{x1 - x0}x{y1 - y0}", "-i", "-",
                    path], input=o.tobytes(), check=True)


def paste():
    import shutil
    orig, shut, opn = (G.load(os.path.join(SRC, n)) for n in ("doors_orig.png", "doors_out_fix.png", "doors_open.png"))
    R = G.mosaic.ROOT
    js, ims = {}, {}

    def scene(s):
        if s not in js:
            js[s] = json.load(open(os.path.join(R, s + ".json")))
        return js[s]

    for k in BAKE:                                   # закрытый вид — в картину комнаты
        c = CELLS[k]
        j = scene(c[0])
        f = j["int"]
        if f not in ims:
            bk = os.path.join(SRC, "int_orig", f)
            if not os.path.exists(bk):
                os.makedirs(os.path.dirname(bk), exist_ok=True)
                shutil.copy(os.path.join(R, f), bk)
            ims[f] = G.load(bk).astype(np.float32)
        im = ims[f]
        al = alpha(cellview(orig, k), cellview(shut, k), around(k))[..., None]
        X0, Y0 = origin(c)
        x, y = X0 - j["rect"][0], Y0 - j["rect"][1]
        ya, xa, yb, xb = max(0, y), max(0, x), min(im.shape[0], y + CH), min(im.shape[1], x + CW)
        src, a = cellview(shut, k)[ya - y:yb - y, xa - x:xb - x], al[ya - y:yb - y, xa - x:xb - x]
        im[ya:yb, xa:xb] = im[ya:yb, xa:xb] * (1 - a) + src * a
        print("впёк", k, c[0], f)
    for f, im in ims.items():
        G.save(os.path.join(R, f), im.clip(0, 255).astype(np.uint8), "-q:v", "1", "-pix_fmt", "yuvj444p")
    for k, i in IDS.items():                         # открытый вид — заплатками
        c = CELLS[k]
        j = scene(c[0])
        d = next(d for d in j["doors"] if d["id"] == i)
        X0, Y0 = origin(c)
        r = around(k)
        at = lambda: [X0 + r[0] - j["rect"][0], Y0 + r[1] - j["rect"][1]]  # noqa: E731
        n = f"{c[0]}_open/{i}"
        if c[1] == "int":
            png(os.path.join(R, n + ".png"), cellview(opn, k), alpha(cellview(shut, k), cellview(opn, k), r), r)
            d["patches"] = {"int": [n + ".png", *at()], "bare": [n + ".png", *at()]}
        else:
            png(os.path.join(R, n + "_shut.png"), cellview(shut, k), alpha(cellview(orig, k), cellview(shut, k), r), r)
            png(os.path.join(R, n + "_ext.png"), cellview(opn, k), alpha(cellview(shut, k), cellview(opn, k), r), r)
            d["shut"] = [n + "_shut.png", *at()]
            d["ext_open"] = [n + "_ext.png", *at()]
        print("заплатка", k, i, c[1], r)
    for s, j in js.items():
        json.dump(j, open(os.path.join(R, s + ".json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__" and sys.argv[1:2] == ["paste"]:
    paste()
