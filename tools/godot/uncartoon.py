"""Снять мультяшность с нарисованного куска: тонкие тёмные контуры, гладкий «пластилин» камня.

  uncartoon.py <вход.png> <маска камня.png> <выход.png> [--беречь=x,y,w,h;...]
Камень (маска): контуры заполняются соседним цветом, края ломаются мелким сдвигом, сверху зерно и щербины.
Остальное — только слегка ослаблены контуры. Беречь — прямоугольники без обработки (тонкие вещи на скале).
Запуск: ~/opt/blender-5.3.0-linux-x64/5.3/python/bin/python3.13 -I tools/godot/uncartoon.py …  (там есть numpy)
"""
import subprocess
import sys

import numpy as np

W, H = 2720, 1530


def load(p, fmt, c):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-vf", f"scale={W}:{H}", "-f", "rawvideo",
                        "-pix_fmt", fmt, "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(H, W, c).astype(np.float32) / 255


def morph(a, r, f):
    out = a.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if 0 < dx * dx + dy * dy <= r * r + 1:
                out = f(out, np.roll(a, (dy, dx), (0, 1)))
    return out


def close(a, r):
    return morph(morph(a, r, np.maximum), r, np.minimum)


def blur(a, r):
    for ax in (0, 1):
        for _ in range(2):
            p = np.concatenate([np.take(a, [0] * (r + 1), ax), a, np.take(a, [-1] * r, ax)], ax)
            c = np.cumsum(p, ax, dtype=np.float64)
            n = a.shape[ax]
            a = ((np.take(c, range(2 * r + 1, n + 2 * r + 1), ax) - np.take(c, range(0, n), ax)) / (2 * r + 1)).astype(np.float32)
    return a


rng = np.random.default_rng(57)


def noise(r):
    n = rng.standard_normal((H, W, 1)).astype(np.float32)
    if r:
        n = blur(n, r)
    return n / n.std()


def main():
    a = [v for v in sys.argv[1:] if not v.startswith("--")]
    o = dict(v[2:].split("=", 1) for v in sys.argv[1:] if v.startswith("--"))
    im, m = load(a[0], "rgb24", 3), load(a[1], "gray", 1)
    m = blur(morph(m, 4, np.maximum), 2)
    keep = np.ones((H, W, 1), np.float32)
    for q in filter(None, o.get("беречь", "").split(";")):
        x, y, w, h = map(int, q.split(","))
        keep[y:y + h, x:x + w] = 0
    keep = blur(keep, 6)
    # камень: контуры
    rock = (im + (close(im, 3) - im) * 0.72) * 0.95
    # ломаные края
    yy, xx = np.mgrid[0:H, 0:W]
    dx = noise(1)[..., 0] * 0.8 + noise(5)[..., 0] * 1.0
    dy = noise(1)[..., 0] * 0.8 + noise(5)[..., 0] * 1.0
    sy, sx = np.clip(yy + dy, 0, H - 1.01), np.clip(xx + dx, 0, W - 1.01)
    iy, ix = sy.astype(int), sx.astype(int)
    fy, fx = (sy - iy)[..., None].astype(np.float32), (sx - ix)[..., None].astype(np.float32)
    rock = (rock[iy, ix] * (1 - fx) + rock[iy, ix + 1] * fx) * (1 - fy) + (rock[iy + 1, ix] * (1 - fx) + rock[iy + 1, ix + 1] * fx) * fy
    rock = rock + (rock.mean(2, keepdims=True) - rock) * 0.14  # рыжину тише
    # зерно, пятна, щербины
    pit = np.clip(noise(1) - 1.5, 0, 1.2)
    lit = np.roll(pit, (2, 1), (0, 1))
    rock = rock * (1 + noise(0) * 0.03 + noise(1) * 0.04 + noise(3) * 0.03 + noise(14) * 0.04 - pit * 0.16 + lit * 0.08)
    rest = im + (close(im, 2) - im) * 0.35
    # трава на скале — не камень
    green = blur((im[..., 1:2] > im[..., 0:1] * 0.86).astype(np.float32), 2)
    k = m * keep * (1 - np.clip(green * 1.6, 0, 1))
    out = (rest * keep + im * (1 - keep)) * (1 - k) + rock * k
    raw = (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                    "-i", "-", a[2]], input=raw, check=True)


main()
