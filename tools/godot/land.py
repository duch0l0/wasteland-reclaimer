"""Чёрное за краем нарисованного → продолжение пустыни. Зовёт ground.py; отдельно — проба на готовом полотне:

  ~/opt/blender-5.3.0-linux-x64/5.3/python/bin/python3.13 -I tools/godot/land.py <локация> выход.png

Землю сшиваем из кусков уже нарисованной пустыни (шов — по линии наименьшей разницы), тон подгоняем к соседнему краю.
Где брать землю и какие дороги продлить — "land" в json локации:
  {"from": [[x, y, w, h] px полотна, …], "roads": [{"axis": "x"|"z", "at": [от, до] м поперёк, "src": [от, до] м вдоль, "to": [от, до] м вдоль}]}
"""
import json
import os
import sys

import numpy as np

B, O = 512, 144                        # кусок и нахлёст
KX, KY = 53.033, 26.5165


def down(a, k):
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    return a[:h, :w].reshape(h // k, k, w // k, k, -1).mean((1, 3))


def down8(a, k):
    """down для большого полотна uint8 → 0..1, полосами: целиком во float не влезает в память"""
    return np.concatenate([down(a[y:y + k * 32].astype(np.float32) / 255, k) for y in range(0, a.shape[0] // k * k, k * 32)])


def up(a, k, h, w):
    y, x = (np.arange(h) + .5) / k - .5, (np.arange(w) + .5) / k - .5
    y0, x0 = np.clip(np.floor(y).astype(int), 0, a.shape[0] - 2), np.clip(np.floor(x).astype(int), 0, a.shape[1] - 2)
    fy, fx = np.clip(y - y0, 0, 1)[:, None, None].astype(np.float32), np.clip(x - x0, 0, 1)[None, :, None].astype(np.float32)
    r0, r1 = a[y0], a[y0 + 1]
    r = r0 * (1 - fy) + r1 * fy
    return r[:, x0] * (1 - fx) + r[:, x0 + 1] * fx


def seam(e):
    """маска «брать новое» для нахлёста e (h×w, шов сверху вниз): справа от линии наименьшей разницы"""
    c = e.copy()
    for y in range(1, len(c)):
        p = np.pad(c[y - 1], 1, constant_values=1e9)
        c[y] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    m = np.zeros(e.shape, np.float32)
    x = int(c[-1].argmin())
    for y in range(len(c) - 1, -1, -1):
        m[y, x:] = 1
        if y:
            a, b = max(0, x - 1), min(e.shape[1], x + 2)
            x = a + int(c[y - 1, a:b].argmin())
    return m


def quilt(src, need, H, W, rng):
    """src — куски земли (float), need(y, x) — нужен ли здесь кусок"""
    out = np.zeros((H, W, 3), np.float16)
    ok = np.zeros((H, W), bool)
    st = B - O
    g = np.array([.3, .59, .11], np.float32)
    for y in range(0, H, st):
        for x in range(0, W, st):
            if not need(y, x):
                continue
            h, w = min(B, H - y), min(B, W - x)
            old, om = out[y:y + h, x:x + w].astype(np.float32), ok[y:y + h, x:x + w]
            ogrey = (old[::4, ::4] @ g)
            best, be = None, 1e9
            for _ in range(36):
                s = src[rng.integers(len(src))]
                sy, sx = rng.integers(0, s.shape[0] - B + 1), rng.integers(0, s.shape[1] - B + 1)
                p = s[sy:sy + h, sx:sx + w]
                if rng.random() < .0:
                    p = p[:, ::-1]
                d = np.abs(p[::4, ::4] @ g - ogrey)[om[::4, ::4]]
                e = d.mean() if d.size else 0
                if e < be:
                    best, be = p, e
            m = np.ones((h, w), np.float32)
            diff = ((best - old) ** 2).sum(-1)
            if x and om[:, :O].mean() > .5:
                m[:, :O] = np.minimum(m[:, :O], seam(diff[:, :O] + 1e-4))
            if y and om[:O].mean() > .5:
                m[:O] = np.minimum(m[:O], seam(diff[:O].T + 1e-4).T)
            m[~om] = 1
            for _ in range(2):                             # чуть смягчить шов
                m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5
            m[~om] = 1
            out[y:y + h, x:x + w] = old * (1 - m[..., None]) + best * m[..., None]
            ok[y:y + h, x:x + w] = True
    return out


def void_of(ext):
    """чёрное полотно, куда картин не клали (в четверть размера), с запасом на край"""
    v = down8(ext.max(-1, keepdims=True), 4)[..., 0] < 2 / 255
    n = sum(np.roll(np.roll(v, dy, 0), dx, 1).astype(np.uint8) for dy in range(-2, 3) for dx in range(-2, 3))
    n = n > 12
    n[[0, -1]] = n[[1, -2]]
    n[:, [0, -1]] = n[:, [1, -2]]
    core = dist(~n, 26) >= 25                              # тень и чёрные окна — не пустота: она широкая
    return n & (dist(core, 60) < 59)


def dist(m, lim):
    """расстояние (клетки) до True, грубо"""
    d = np.where(m, 0, lim).astype(np.float32)
    for _ in range(lim):
        q = np.pad(d, 1, mode="edge")
        n = np.minimum.reduce([d, q[:-2, 1:-1] + 1, q[2:, 1:-1] + 1, q[1:-1, :-2] + 1, q[1:-1, 2:] + 1,
                               q[:-2, :-2] + 1.41, q[2:, 2:] + 1.41, q[:-2, 2:] + 1.41, q[2:, :-2] + 1.41])
        if np.array_equal(n, d):
            break
        d = n
    return d


def smooth(n, s, blur):
    return n / max(n.std(), 1e-6) if s == 0 else (lambda b: b / b.std())(blur(n, s))


def land(ext, cfg, ox, oy, blur):
    """ext — полотно uint8 с чёрным; возвращает (полотно, маска где подложено 0..1 float в полном размере)"""
    rng = np.random.default_rng(57)
    H, W = ext.shape[:2]
    void = void_of(ext)                                    # 1/4
    h4, w4 = void.shape
    src = [ext[y:y + h, x:x + w].astype(np.float32) / 255 for x, y, w, h in cfg["from"]]
    flat = []
    for s in src:                                          # свой широкий тон долой: останется фактура
        k = down(s, 16)
        lo = up(blur(k, 6), 16, *s.shape[:2])
        flat.append(s - lo)
    near = dist(void, 40) < 40                             # чёрное и 160 px вокруг
    need = lambda y, x: near[y // 4:(y + B) // 4, x // 4:(x + B) // 4].any()  # noqa: E731
    tex = quilt([f + .5 for f in flat], need, H, W, rng)
    # тон: край нарисованного растекается в пустоту
    k = 32
    a = down8(ext, k)
    vk = down(void[..., None].astype(np.float32), k // 4)[..., 0] > .02
    hh, ww = min(a.shape[0], vk.shape[0]), min(a.shape[1], vk.shape[1])
    a, vk = a[:hh, :ww], vk[:hh, :ww]
    L = a @ np.array([.3, .59, .11])
    sand = (~vk) & (L > .30) & (L < .62) & (a[..., 0] - a[..., 2] > .12)
    acc, wt = np.zeros_like(a), np.zeros(a.shape[:2] + (1,), np.float32)
    for s, g in ((4, 1.0), (10, .1), (30, .01), (90, .001)):
        acc += blur(a * sand[..., None], s) * g
        wt += blur(sand[..., None].astype(np.float32), s) * g
    low = acc / np.maximum(wt, 1e-9)
    low *= 1 + .035 * smooth(rng.standard_normal(low.shape[:2]).astype(np.float32), 7, blur)[..., None]
    syn = np.empty_like(ext)
    for y in range(0, H, 1024):
        e = min(H, y + 1024)
        big = up_rows(low, k, y, e, W)
        syn[y:e] = ((big + tex[y:e] - .5).clip(0, 1) * 255 + .5).astype(np.uint8)
    del tex
    for r in cfg.get("roads", []):
        road(syn, ext, r, ox, oy)
    # край: нарисованное уходит в подложку по рваной линии на 30–130 px
    d = dist(void, 48) * 4
    n = smooth(rng.standard_normal(d.shape).astype(np.float32), 9, blur) * 26
    al4 = np.clip((95 + n - d) / 50, 0, 1) * (d < 190)
    q = down8(ext, 4)              # вещи у края (забор, камни) подложка не ест
    lq = (q @ np.array([.3, .59, .11], np.float32))
    v3 = (~void).astype(np.float32)
    mean = blur(lq * v3, 12) / np.maximum(blur(v3, 12), .02)
    thing = np.clip(blur(((np.abs(lq - mean) > .085) & ~void & (dist(void, 4) > 1.5)).astype(np.float32), 2.5) * 3.2, 0, 1)
    al4 *= 1 - thing
    al4[dist(void, 4) < 2.5] = 1                             # и тёмная кромка в 2 клетки
    al = np.zeros((H, W), np.float32)
    al[:h4 * 4, :w4 * 4] = up(al4[..., None], 4, h4 * 4, w4 * 4)[..., 0]
    al[h4 * 4:] = al[h4 * 4 - 1]
    al[:, w4 * 4:] = al[:, w4 * 4 - 1:w4 * 4]
    return syn, al


def up_rows(a, k, y0, y1, w):
    y, x = (np.arange(y0, y1) + .5) / k - .5, (np.arange(w) + .5) / k - .5
    i, j = np.clip(np.floor(y).astype(int), 0, a.shape[0] - 2), np.clip(np.floor(x).astype(int), 0, a.shape[1] - 2)
    fy, fx = np.clip(y - i, 0, 1)[:, None, None].astype(np.float32), np.clip(x - j, 0, 1)[None, :, None].astype(np.float32)
    r = a[i] * (1 - fy) + a[i + 1] * fy
    return r[:, j] * (1 - fx) + r[:, j + 1] * fx


def road(syn, ext, r, ox, oy):
    """продлить дорогу: куски её же полотна, сдвинутые вдоль, через один зеркально не берём — повтор прячет длина куска"""
    H, W = ext.shape[:2]
    (c0, c1), (s0, s1), (t0, t1) = r["at"], r["src"], r["to"]
    ln, fe = s1 - s0, 1.5
    n = 0
    t = t0 - fe
    while t < t1:
        # кусок [s0, s1] кладём на [t, t + ln]; концы мягкие
        sh = t - s0
        dx, dz = (sh, 0) if r["axis"] == "x" else (0, sh)
        px, py = round((dx - dz) * KX), round((dx + dz) * KY)
        pts = [(u, v) for u in (t, t + ln) for v in (c0, c1)]
        wp = [(u, v) if r["axis"] == "x" else (v, u) for u, v in pts]
        gx, gy = [(x - z) * KX - ox for x, z in wp], [(x + z) * KY - oy for x, z in wp]
        x0, x1, y0, y1 = int(max(0, min(gx))), int(min(W, max(gx))), int(max(0, min(gy))), int(min(H, max(gy)))
        x0, y0, x1, y1 = max(x0, px), max(y0, py), min(x1, W + px), min(y1, H + py)
        if x1 > x0 and y1 > y0:
            Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            a, b = (X + ox) / KX, (Y + oy) / KY
            wx, wz = (a + b) / 2, (b - a) / 2
            u, v = (wx, wz) if r["axis"] == "x" else (wz, wx)
            m = np.clip((u - t) / fe, 0, 1) * np.clip((t + ln - u) / fe + (n < 0), 0, 1) * np.clip((v - c0) / 1.2, 0, 1) * np.clip((c1 - v) / 1.2, 0, 1)
            m = (m * m * (3 - 2 * m))[..., None]
            q = ext[y0 - py:y1 - py, x0 - px:x1 - px]
            m = m * (q.max(-1, keepdims=True) > 8)
            syn[y0:y1, x0:x1] = (syn[y0:y1, x0:x1] * (1 - m) + q * m + .5).astype(np.uint8)
        t += ln - fe
        n += 1


def lay(im, syn, al):
    """подложить землю в полотно (на месте)"""
    for y in range(0, len(im), 512):
        a = al[y:y + 512, :, None]
        if a.max() > 0:
            im[y:y + 512] = (im[y:y + 512] * (1 - a) + syn[y:y + 512] * a + .5).astype(np.uint8)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.argv, (loc, out) = ["ground.py"], sys.argv[1:3]
    import ground as G
    j = json.load(open(os.path.join(G.FIN, loc + ".json")))
    im = G.load(os.path.join(G.FIN, loc + "_ext.jpg")).copy()
    cfg = json.load(open(os.path.join(G.mosaic.ROOT, loc + ".json")))["land"]
    syn, al = land(im, cfg, j["canvas"][0], j["canvas"][1], G.blur)
    lay(im, syn, al)
    G.save(out, im)
