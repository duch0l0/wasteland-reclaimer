"""Кусок yard: «каркасные» тёмные пятна земли (плоские, резкий край) → мягкая тёмная земля с фактурой.
Нужен numpy, поэтому Питоном Блендера: ~/opt/blender-*/5.3/python/bin/python3* -I tools/godot/fixes/yard_fix.py
Вход: yard_in.png, yard_out.png (приводятся к rgb24 через ffmpeg) → yard_fix.png."""
import subprocess
import numpy as np
P = "godot/painted/.src/yard_"
W, H = 2720, 1530


def load(n):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", P + n, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(H, W, 3).astype(np.float32)


def box(a, r):
    for ax in (0, 1):
        p = [(0, 0)] * a.ndim
        p[ax] = (r + 1, r)
        c = np.cumsum(np.pad(a, p, mode="edge").astype(np.float64), axis=ax)
        n = a.shape[ax]
        a = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, np.arange(n), axis=ax)) / (2 * r + 1)).astype(np.float32)
    return a


def blur(a, r):
    return box(box(box(a, r), r), r)


def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


L = np.array([.3, .59, .11], np.float32)
src, im = load("in.png"), load("out.png")
zone = load("zone.png")[..., 0] / 255
li, lo = src @ L, im @ L


def earth(a):  # насколько цвет — земля (по оттенку), 0..1
    s = blur(a, 1)
    g, b = s[..., 1] / (s[..., 0] + 1), s[..., 2] / (s[..., 0] + 1)
    return (1 - ss(np.abs(g - .805), .045, .10)) * (1 - ss(np.abs(b - .525), .07, .15))


def poly(pts):  # многоугольник в px снимка 2000×1125
    y, x = np.mgrid[0:H, 0:W] / 1.36
    m = np.zeros((H, W), bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if y0 != y1:
            m ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return m


# голая земля двора: внутри забора, без мастерской, палатки и столбов
yard = poly([(-9, -9), (2009, -9), (2009, 410), (867, 971), (862, 991), (-9, 561)])
for q in ([(1040, 288), (1180, 172), (1320, 146), (1752, 370), (1702, 388), (1702, 492), (1485, 592), (1440, 585), (1085, 412)],
          [(1745, 352), (1830, 285), (1960, 210), (2009, 210), (2009, 430), (1880, 424)],
          *[[(x - 7, y - 10), (x + 7, y - 10), (x + 7, y + 14), (x - 7, y + 14)] for x, y in (
              (50, 586), (209, 664), (291, 702), (470, 797), (556, 837), (757, 938), (858, 974), (1010, 897), (1168, 822),
              (1288, 764), (1408, 711), (1520, 645), (1602, 612), (1680, 561), (1914, 452))]):  # столбы забора
    yard &= ~poly(q)
yard = ss(blur(yard.astype(np.float32), 2), .5, 1)
# где у каркаса тёмное пятно: известная земля, остальное (вещи, тени) — от соседей
e = earth(src)
known = e * ss(li, 68, 76)
dark = 1 - ss(blur(li, 1), 92, 112)
m0, w0 = dark * known, known
near = blur(m0, 12) / (blur(w0, 12) + 1e-3)
near = np.where(blur(w0, 12) > .03, near, blur(m0, 60) / (blur(w0, 60) + 1e-3))
near = np.clip(near, 0, 1)
# точный край — по самой картине
eo = earth(im)
edge = (1 - ss(blur(lo, 1), 93, 116)) * ss(near, .02, .25)
inner = blur(zone, 14)
inner = ss(inner, .55, 1.0)
rng = np.random.default_rng(15)


def noise(r):
    n = blur(rng.standard_normal((H // 4 + 1, W // 4 + 1)).astype(np.float32), r)
    n = np.kron(n, np.ones((4, 4), np.float32))[:H, :W]
    n = blur(n, 3)
    return n / n.std()


n1, n2, n3 = noise(30), noise(9), noise(2)
w = eo * ss(lo, 40, 74) * inner * yard  # тени и вещи не трогаем
flat = 1 / .69
soft = np.clip(blur(near, 26) + .13 * n2 * ss(blur(near, 40), .03, .3), 0, 1)
soft = ss(soft, .12, .95)
D = 1 - soft * np.clip(.20 + .05 * n1 + .025 * n2, .06, .34)
D = D * (1 + .022 * n3 * soft)
gain = (1 + (flat - 1) * edge) * D
gain = 1 + (gain - 1) * w
out = im * gain[..., None]
# бывший контур пятна: в полосе у края мелкое заменить размытым (зерно вернёт фактура ниже)
band = blur(edge, 4)
band = ss(np.minimum(band, 1 - band), .03, .22)
wf = blur(w, 2)
rim = blur(band, 2) * ss(np.where(blur(1 - w, 4) < .35, wf, 0), .5, .9)
rim = blur(rim, 1)
wb = w + 1e-3
smooth = blur(out * wb[..., None], 7) / blur(wb, 7)[..., None]
out += (smooth - out) * rim[..., None]
# мелкая фактура (камешки, трещинки) с нарисованной пустыни снизу — на бывшие плоские пятна:
# лоскуты из случайных мест внахлёст, без зеркал и повторов
tx0, ty0, tx1, ty1 = 380, 1320, 800, 1520
t = im[ty0:ty1, tx0:tx1] @ L
t = np.clip(t - blur(t, 12), -17, 17)
B, ST = 150, 75
yy, xx = np.mgrid[0:B, 0:B]
win = np.sin((yy + .5) / B * np.pi) ** 2 * np.sin((xx + .5) / B * np.pi) ** 2
hp, ws = np.zeros((H + B, W + B), np.float32), np.full((H + B, W + B), 1e-4, np.float32)
for y in range(0, H, ST):
    for x in range(0, W, ST):
        sy, sx = rng.integers(0, t.shape[0] - B), rng.integers(0, t.shape[1] - B)
        ww = win * rng.uniform(.3, 1)
        hp[y:y + B, x:x + B] += t[sy:sy + B, sx:sx + B] * ww
        ws[y:y + B, x:x + B] += ww ** 2
hp = (hp / np.sqrt(ws))[:H, :W]
k = np.maximum(edge, rim) * w * (.45 + .55 * ss(n1 + .6 * n2, -.3, 1.2))
out += (hp * .9 * k)[..., None]
out = np.clip(out, 0, 255)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-", "-frames:v", "1", P + "fix.png"],
               input=(out + .5).astype(np.uint8).tobytes(), check=True)
