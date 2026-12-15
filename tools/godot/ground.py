"""Снять с полотна локации «камуфляж»: пятна грунта с твёрдыми рваными краями. Вещи, тени, траву, камни не трогает.

  ~/opt/blender-5.3.0-linux-x64/5.3/python/bin/python3.13 -I tools/godot/ground.py <локация> [--проба="x,y,w,h;…" выход.png]
      → godot/painted/final/<локация>_{ext,int,bare}.jpg и .json с ключом картин; игра берёт их вместо сырой мозаики.
Запускать после КАЖДОЙ новой картины (иначе игра покажет сырую и скажет об этом). Сырое полотно — `--raw`.
--проба: куски (px полотна) «было / стало», в игру ничего не кладёт. GROUND_TMP=папка — не выгружать полотно заново.

Где голый грунт, знает 3D-каркас (--maskshot=*земля). Тон грунта (медиана) заменяется широким размытым тоном,
мелкая фактура и колея остаются. Не грунт: тень (тёмное), асфальт и камни (серое), трава (штрихи и желтизна),
крашеные вещи (красное), всё светлее или темнее любого грунта рядом.
"""
import contextlib
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import land  # noqa: E402
import mosaic  # noqa: E402

PROJ = os.path.join(HERE, "../../godot")
FIN = os.path.join(mosaic.ROOT, "final")
PAD, T, N = 224, 2048, 2048


def godot(*a):
    r = subprocess.run([os.path.join(HERE, "g.sh"), "--path", PROJ, "--", "--novsync", "--noactors", *a], capture_output=True, text=True, timeout=600)
    if "SCRIPT ERROR" in r.stdout + r.stderr:
        sys.exit(r.stdout + r.stderr)
    return r.stdout


def load(p):
    q = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    w, h = map(int, q.strip().split(",")[:2])
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(h, w, 3)


def save(p, a, *opt):
    h, w = a.shape[:2]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", *opt, p], input=a.tobytes(), check=True)


def box(a, r):
    for ax in (0, 1):
        p = np.concatenate([np.repeat(a.take([0], ax), r + 1, ax), a, np.repeat(a.take([-1], ax), r, ax)], ax)
        c = np.cumsum(p, ax, dtype=np.float64)
        n = a.shape[ax]
        a = ((c.take(range(2 * r + 1, 2 * r + 1 + n), ax) - c.take(range(n), ax)) / (2 * r + 1)).astype(np.float32)
    return a


def blur(a, s):
    r = max(1, round(s * .87))
    return box(box(box(a, r), r), r)


def mm(a, r, f):
    for ax in (0, 1):
        o = a
        for d in range(1, r + 1):
            o = f(o, f(np.roll(a, d, ax), np.roll(a, -d, ax)))
        a = o
    return a


def lum(a):
    return a @ np.array([.3, .59, .11], np.float32)


def med(a, r):
    h, w = a.shape[:2]
    o = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-",
                        "-vf", f"format=gbrp,median=radius={r}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       input=(a * 255 + .5).astype(np.uint8).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(o, np.uint8).reshape(h, w, 3).astype(np.float32) / 255


def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def soft(x, r, s):
    return np.clip(blur(mm(x, r, np.maximum), s) * 1.2, 0, 1)


rng = np.random.default_rng(15)
NOISE = {}


def noise(s, y, x, h, w):
    """бесшовный шум, один на всё полотно — иначе видны границы обработки"""
    if s not in NOISE:
        p = int(s * 4)
        n = blur(np.pad(rng.standard_normal((N, N)).astype(np.float32), p, mode="wrap"), s)[p:-p, p:-p]
        NOISE[s] = n / n.std()
    return NOISE[s][np.ix_((np.arange(h) + y) % N, (np.arange(w) + x) % N)]


def ground(a, m, n):
    G = med(a, 9)
    L, la = lum(G), lum(a)
    hi, lo = G.max(-1), G.min(-1)
    s = ss(L, .2, .27) * ss((hi - lo) / np.maximum(hi, .02), .34, .44) * (G[..., 0] > G[..., 1]) * (G[..., 1] > G[..., 2]) * m
    if s.max() < .1:
        return a
    wide = blur(G * s[..., None], 70) / np.maximum(blur(s, 70), .03)[..., None]
    base = wide * (1 + (n(40) * .014 + n(14) * .010 + n(5) * .008)[..., None] * 1.6) + (G - wide) * .22
    # кромка пятна: крошка там мельче, чтобы не оставалась чешуя
    e = sum(np.abs(np.roll(L, 4, x) - np.roll(L, -4, x)) for x in (0, 1))
    e = np.clip(blur(mm(ss(e, .03, .07), 8, np.maximum), 3), 0, 1)[..., None]
    # вещь: светлее/темнее любого грунта рядом, серая или красная
    g0, g1 = mm(np.where(s > .5, L, 9), 9, np.minimum), mm(np.where(s > .5, L, 0), 9, np.maximum)
    ex = np.where(g0 < 5, la - np.minimum(np.maximum(la, g0 - .02), g1 + .02), 0)
    A = blur(a, 1)
    it = (1 - ss(1 - A.min(-1) / np.maximum(A.max(-1), .05), .26, .36)) + ss(1 - A[..., 1] / np.maximum(A[..., 0], .05), .34, .42)
    it = soft(np.clip(ss(np.abs(ex), .05, .11) + it, 0, 1), 2, 1.5)
    # трава: тонкие штрихи и желтизна
    B = blur(a, 6)
    veg = ss(blur(np.abs(lum(a - med(a, 4))), 5), .019, .03) * ss(1 - B[..., 2] / np.maximum(B[..., 1], .05), .40, .46)
    veg = soft(veg, 4, 4)
    d = a - G
    d = d * (1 - e) + np.clip(d * .5, -.025, .02) * e + np.sign(d) * np.minimum(np.abs(d), np.abs(ex)[..., None]) * e
    k = blur(mm(s, 2, np.minimum) * (1 - veg) * (1 - it), 1) * ss(s, .1, .9)
    return a + (base + d * 1.12 - a) * k[..., None]


def tone(img, spots):
    """«tone» в json локации: [[x, y]…] (px полотна), насыщенность, светлота, что: "холодное", "белое" или "всё".
    Светлота гасит только светлое, тени целы."""
    for p, sat, val, what in spots:
        p = np.array(p, np.float32)
        (xa, ya), (xb, yb) = np.maximum(p.min(0) - 40, 0).astype(int), (p.max(0) + 40).astype(int)
        a = img[ya:yb, xa:xb].astype(np.float32) / 255
        Y, X = np.mgrid[ya:ya + a.shape[0], xa:xa + a.shape[1]].astype(np.float32)
        ins = np.zeros(X.shape, bool)
        for (x0, y0), (x1, y1) in zip(p, np.roll(p, -1, 0)):
            if y0 != y1:
                ins ^= ((Y < y0) != (Y < y1)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
        k = blur(ins.astype(np.float32), 8)[..., None]
        c = blur(a, 1.5)
        if what == "холодное":
            k = k * ss(c[..., 1:].max(-1) - c[..., 0], -.02, .03)[..., None]
        elif what == "белое":
            k = k * (1 - ss(1 - c.min(-1) / np.maximum(c.max(-1), .05), .30, .40))[..., None]
        L = lum(a)[..., None]
        b = (L + (a - L) * sat) * (1 - (1 - val) * ss(L, .12, .5))
        img[ya:yb, xa:xb] = ((a + (b - a) * k).clip(0, 1) * 255 + .5).astype(np.uint8)


def tile(img, gm, y0, x0, y1, x1):
    H, W = img.shape[:2]
    ya, xa, yb, xb = max(0, y0 - PAD), max(0, x0 - PAD), min(H, y1 + PAD), min(W, x1 + PAD)
    a = img[ya:yb, xa:xb].astype(np.float32) / 255
    m = mm((gm(ya, xa, yb, xb).max(-1) > 127).astype(np.float32), 3, np.minimum)      # белое — грунт, красное — за краем каркаса
    r = ground(a, m, lambda s: noise(s, ya, xa, yb - ya, xb - xa))
    return (r.clip(0, 1) * 255 + .5).astype(np.uint8)[y0 - ya:y1 - ya, x0 - xa:x1 - xa]


def groundmask(tmp, ox, oy, w, h, cut):
    ax, az = (round(v) for v in mosaic.at_of(ox + w / 2, oy + h / 2))
    cx, cy = mosaic.g(ax + .5, az + .5)
    sw, sh = (w + 400) // 8 * 2, (h + 400) // 8 * 2          # четверть масштаба
    f = os.path.join(tmp, f"g{cut:d}.png")
    if not os.path.exists(f):
        godot(f"--shot={f}", "--hardmask", "--maskshot=*земля", f"--at={ax},{az}", f"--zoom={sh * 4 / mosaic.K}", f"--shotsize={sw}x{sh}", *(["--cutall"] if cut else []))
    g = load(f)
    dx, dy = cx - sw * 2 - ox, cy - sh * 2 - oy
    return lambda y0, x0, y1, x1: g[np.ix_(((np.arange(y0, y1) - dy) / 4).astype(int).clip(0, sh - 1), ((np.arange(x0, x1) - dx) / 4).astype(int).clip(0, sw - 1))]


def main():
    loc = sys.argv[1]
    probe = [a[8:] for a in sys.argv if a.startswith("--проба=")]
    keep = os.environ.get("GROUND_TMP")
    with contextlib.nullcontext(keep) if keep else tempfile.TemporaryDirectory(dir=os.path.expanduser("~/.cache")) as tmp:
        log = os.path.join(tmp, "log.txt")
        if not os.path.exists(log):
            out = godot(f"--painted=res://painted/{loc}", f"--dumpcanvas={tmp}", "--raw")
            open(log, "w").write(out)
        out = open(log).read()
        ox, oy, W, H = map(int, re.search(r"CANVAS (\S+) (\S+) (\S+) (\S+)", out).groups())
        key = re.search(r"KEY (\S+)", out).group(1)
        ext = load(os.path.join(tmp, "ext.png"))
        gm = groundmask(tmp, ox, oy, W, H, False)
        if probe:
            for i, q in enumerate(probe[0].split(";")):
                x, y, w, h = map(int, q.split(","))
                save(sys.argv[-1].replace(".png", f"{i}.png"), np.concatenate([ext[y:y + h, x:x + w], tile(ext, gm, y, x, y + h, x + w)], 0))
            return
        os.makedirs(FIN, exist_ok=True)
        open(os.path.join(FIN, ".gdignore"), "w").close()
        done = np.zeros_like(ext)
        cuts = [(y, x, min(H, y + T), min(W, x + T)) for y in range(0, H, T) for x in range(0, W, T)]
        for y0, x0, y1, x1 in cuts:
            done[y0:y1, x0:x1] = tile(ext, gm, y0, x0, y1, x1)
        cfg = json.load(open(os.path.join(mosaic.ROOT, loc + ".json")))
        tone(done, cfg.get("tone", []))
        jpg = ("-q:v", "1", "-pix_fmt", "yuvj444p")
        syn = None
        if cfg.get("land"):                                # чёрное за краем — продолжение пустыни (land.py)
            syn, al = land.land(done, cfg["land"], ox, oy, blur)
            land.lay(done, syn, al)
        save(os.path.join(FIN, loc + "_ext.jpg"), done, *jpg)
        gc = groundmask(tmp, ox, oy, W, H, True)
        for n in ("int", "bare"):
            im, res = load(os.path.join(tmp, n + ".png")), done.copy()
            for y0, x0, y1, x1 in cuts:
                diff = (im[y0:y1, x0:x1] != ext[y0:y1, x0:x1]).any(-1)
                if diff.any():
                    res[y0:y1, x0:x1][diff] = tile(im, gc, y0, x0, y1, x1)[diff]
            save(os.path.join(FIN, f"{loc}_{n}.jpg"), res, *jpg)
        json.dump({"key": key, "canvas": [ox, oy, W, H], "land": syn is not None}, open(os.path.join(FIN, loc + ".json"), "w"))
        print("готово:", loc, W, H)


if __name__ == "__main__":
    main()
