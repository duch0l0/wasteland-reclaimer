"""Земля рынка: тон под свалку, шов с двором салуна закрыт живой кромкой, камни и трава из принятых кусков.
  ~/opt/blender-*/…/python3.13 market_ground.py <полотно ext.png> <правка.png> <зона.png> <выход.png> <зона_выход.png>
Полотно — town.gd --dumpcanvas (до вклейки рынка)."""
import subprocess
import sys
import numpy as np


def rd(f):
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", f]).decode().strip().split("x"))
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(h, w, 3).astype(np.float32)


def wr(f, a):
    h, w = a.shape[:2]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", f], input=a.clip(0, 255).astype(np.uint8).tobytes(), check=True)


def blur(a, n):
    for ax in (0, 1):
        for _ in range(3):
            p = [(0, 0)] * a.ndim
            p[ax] = (n + 1, n)
            c = np.cumsum(np.pad(a, p, mode="edge").astype(np.float64), axis=ax)
            a = (np.take(c, range(2 * n + 1, c.shape[ax]), ax) - np.take(c, range(c.shape[ax] - 2 * n - 1), ax)) / (2 * n + 1)
    return a.astype(np.float32)


rng = np.random.default_rng(57)
cv, im, zone = rd(sys.argv[1]), rd(sys.argv[2]), rd(sys.argv[3])[..., 0] / 255
H, W = im.shape[:2]
src = im.copy()

# тон: песок и щебень рынка → песок и щебень свалки (множителем, чтобы тени и фактура остались)
def like(c, r):
    s = blur(src, 3)
    ch = s / s.sum(2, keepdims=True)
    d = np.abs(ch - np.array(c) / sum(c)).sum(2)
    return np.clip(1.5 - d / r, 0, 1)


sand0 = np.median(im[60:120, 1500:1700].reshape(-1, 3), 0)
grav0 = np.median(im[330:430, 1950:2100].reshape(-1, 3), 0)
sand1 = np.median(cv[2080:2180, 7950:8200].reshape(-1, 3), 0)
grav1 = np.median(cv[2900:2960, 5700:5800].reshape(-1, 3), 0)
print("песок", sand0, sand1, "щебень", grav0, grav1)
zs = blur(zone, 12)
for a, b, r in ((sand0, sand1, .035), (grav0, grav1, .035)):
    m = blur(like(a, r), 4) * zs
    im *= 1 + m[..., None] * (b / a - 1)


# предметы, на которые заплатка ложиться не должна (выпуклые многоугольники, px куска / 1.36)
KEEP = [[(234, 470), (338, 388), (476, 456), (466, 600), (380, 632), (345, 612), (225, 575)],
        [(466, 350), (574, 270), (710, 342), (700, 470), (605, 515), (560, 496), (470, 462)],
        [(738, 215), (850, 136), (985, 205), (975, 330), (885, 388), (732, 325)],
        [(935, 160), (1155, 20), (1250, 165), (1100, 246)],
        [(1012, 350), (1120, 270), (1256, 340), (1250, 480), (1200, 530), (1015, 450)],
        [(1596, 492), (1818, 345), (1918, 488), (1765, 578)],
        [(1460, 920), (1598, 838), (1740, 910), (1715, 1060), (1600, 1104), (1450, 1045)],
        [(228, 806), (280, 830), (278, 866), (246, 990), (230, 990)], [(190, 940), (290, 945), (290, 1000), (190, 1000)],
        [(-5, 570), (60, 600), (125, 640), (100, 660), (-5, 655)], [(1580, 1126), (1975, 925), (2005, 925), (2005, 1126)],
        [(1672, 70), (1790, 60), (1890, 200), (1680, 190)], [(340, 890), (410, 890), (410, 955), (340, 955)]]
free = np.ones((H, W), np.float32)
Y, X = np.mgrid[0:H, 0:W] / 1.36
for p in KEEP:
    ins = np.ones((H, W), bool)
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        ins &= (bx - ax) * (Y - ay) - (by - ay) * (X - ax) >= 0
    free[ins] = 0
free = blur(free, 3)


def stamp(sx, sy, w, h, x, y, soft=34, flip=False):
    """овальная заплатка с рваным краем; sx,sy — на полотне, x,y — в куске"""
    p = cv[sy:sy + h, sx:sx + w]
    if flip:
        p = p[:, ::-1]
    yy, xx = np.mgrid[0:h, 0:w]
    d = 1 - np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    n = blur(rng.random((h, w)).astype(np.float32), 9)
    n = (n - n.mean()) / n.std()
    m = np.clip((d + n * .07 - .1) * min(w, h) / 2 / soft, 0, 1)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    m, p = m[y0 - y:y1 - y, x0 - x:x1 - x], p[y0 - y:y1 - y, x0 - x:x1 - x]
    m = m * free[y0:y1, x0:x1]
    im[y0:y1, x0:x1] += (p - im[y0:y1, x0:x1]) * m[..., None]
    zone[y0:y1, x0:x1] = np.maximum(zone[y0:y1, x0:x1], m > .02)


A, B, C, D = (7900, 1940, 480, 290), (6980, 2085, 190, 100), (7650, 3390, 400, 210), (3600, 960 - 310, 190, 190)
# вдоль шва
for s, x, y, f in ((A, 560, -120, 0), (C, 570, 110, 1), (C, 420, 250, 0), (A, 250, 330, 1), (C, 130, 500, 0), (A, -180, 580, 1), (A, 520, 20, 1), (B, 640, 290, 0), (B, 330, 420, 1)):
    stamp(*s, x, y, flip=f)
# по песку
for s, x, y, f in ((B, 1650, 130, 0), (B, 1560, 290, 1), (B, 2050, 60, 1), (B, 1850, 470, 0), (A, 2060, 380, 1), (B, 2300, 330, 0),
                   (B, 250, 1130, 0), (B, 560, 1330, 1), (B, 420, 1230, 1), (B, 830, 1420, 0), (B, 2080, 1400, 1), (A, 2500, -40, 0), (A, 1080, -150, 1)):
    stamp(*s, x, y, flip=f)
wr(sys.argv[4], im)
wr(sys.argv[5], np.repeat(zone[..., None], 3, 2) * 255)
