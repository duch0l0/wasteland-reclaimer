"""Картины школы → сцена игры godot/painted/school/fifteen_school_in.{json,_int.jpg,_mask.png} (питон из Blender, -I).

  ~/opt/blender-5.3.0-linux-x64/5.3/python/bin/python3.13 -I tools/godot/school_paint.py   → потом open_cut.py
Исходники .src/open/school_raw_{in,out}.png: «закрыто» и «всё открыто», 2720×1530, сняты каркасом с zoom 22
(shot.sh … 16,11 22 --map=fifteen_school_in --shotsize=2720x1530) — это 0.927 px на px игры; в игру — ×1.0783, 2933×1650.
Пишет и .src/open/school_{in,out}.png того же размера: по ним open_cut.py режет заплатки.

Стены — «как в подземельях» (решение автора 15.12): высокие, а у комнаты, где герой, ближние (южная, восточная) срезаны.
  ext  = принятая картина, где высокий каркас отличается от низкого (стены, их тени), — с картины высоких стен
         (.src/open/school_raw_tall.png; каркасы school_tall.png --tallwalls и school_cut.png --cutall);
  int  = картина со срезанными стенами;
  mask = R — где ext и int различаются, G — номер комнаты в "rooms", чья это ближняя стена (комнаты = крыши карты).
  python3.13 -I tools/godot/school_paint.py ext   — после open_cut.py: заплатки контейнеров для ext без пикселей стен.
"""
import sys
import json
import os
import subprocess

import numpy as np

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../godot/painted/")
W, H = 2933, 1650
NAME, SIGN = "fifteen_school_in", "ШКОЛА"
# середина кадра — клетка 16,11: G = ((16.5 − 11.5)·53.033, 28·26.5165) = (265, 742)
RECT = [265 - W // 2, 742 - H // 2, W, H]
os.makedirs(P + "school", exist_ok=True)       # отдельно от города: ключ полотна города считается по картинам его папки


def rd(f):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-vf", f"scale={W}:{H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(H, W, 3).astype(np.float32)


def wr(f, a, *opt):
    pf = "gray" if a.ndim == 2 else "rgb24"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", pf, "-s", f"{W}x{H}", "-i", "-", *opt, f],
                   input=(a.clip(0, 255) + .5).astype(np.uint8).tobytes(), check=True)


MAP = os.path.join(P, "../data/maps/" + NAME + ".json")
KX, KY, KH, WH = 53.033, 26.5165, 64.95, 2.5


def blur(m, r):
    for ax in (0, 1):
        m = sum(np.roll(m, s, ax) for s in range(-r, r + 1)) / (2 * r + 1)
    return m


def poly(pts, out, val):
    """выпуклый многоугольник (px картины игры) → out = val"""
    pts = sorted(set(pts))
    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    hull = half(pts) + half(pts[::-1])          # выпуклая оболочка (монотонная цепь), против часовой в осях картинки
    x0, x1 = int(max(0, min(p[0] for p in hull))), int(min(W - 1, max(p[0] for p in hull))) + 1
    y0, y1 = int(max(0, min(p[1] for p in hull))), int(min(H - 1, max(p[1] for p in hull))) + 1
    Y, X = np.mgrid[y0:y1, x0:x1] + .5
    ins = np.ones(X.shape, bool)
    for (ax, ay), (bx, by) in zip(hull, hull[1:] + hull[:1]):
        ins &= (bx - ax) * (Y - ay) - (by - ay) * (X - ax) >= -1.5
    out[y0:y1, x0:x1][ins] = val


def px(x, z, y=0.0):
    return ((x - z) * KX - RECT[0], (x + z) * KY - y * KH - RECT[1])


def hull(xa, xb, za, zb, h):
    return [px(x, z, y) for x in (xa, xb) for z in (za, zb) for y in (0, h)]


if sys.argv[1:2] == ["ext"]:                     # заплатки контейнеров для высоких стен: где стена заслоняет вещь — не рисовать
    j = json.load(open(P + "school/" + NAME + ".json"))
    m = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", P + "school/" + NAME + "_mask.png", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, check=True).stdout
    R = np.frombuffer(m, np.uint8).reshape(H, W, 3)[..., 0].astype(np.float32) / 255
    for c in j.get("containers", []):
        if "open" not in c:
            continue
        f = P + "school/" + c["open"]
        q = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", f], capture_output=True, text=True).stdout
        w, h = map(int, q.strip().split(","))
        im = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                                          stdout=subprocess.PIPE, check=True).stdout, np.uint8).reshape(h, w, 4).astype(np.float32)
        x, y = c["patch"]
        im[..., 3] *= 1 - R[y:y + h, x:x + w]
        n = c["open"].replace(".png", "_ext.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-i", "-", P + "school/" + n],
                       input=(im + .5).clip(0, 255).astype(np.uint8).tobytes(), check=True)
        c["open_ext"] = n
    json.dump(j, open(P + "school/" + NAME + ".json", "w"), ensure_ascii=False, indent=1)
    print("заплатки ext готовы")
    sys.exit()

a, b = rd(P + ".src/open/school_raw_in.png"), rd(P + ".src/open/school_raw_out.png")
t = rd(P + ".src/open/school_raw_tall.png")
ft, fc = rd(P + ".src/open/school_tall.png"), rd(P + ".src/open/school_cut.png")
diff = (np.abs(ft - fc).max(-1) > 22).astype(np.float32)
diff = (blur(diff, 3) > .02).astype(np.float32)                # с запасом: художник сдвигает край на пару px
R = np.clip(blur(diff, 2) * 1.2, 0, 1)
ext = a * (1 - R[..., None]) + t * R[..., None]
# чья стена: полы комнат, потом ближние стены от дальних к ближним — ближняя закрывает
roofs = json.load(open(MAP))["roofs"]
G = np.zeros((H, W), np.uint8)
for i, r in enumerate(roofs):
    poly(hull(r["x0"], r["x1"] + 1, r["y0"], r["y1"] + 1, 0), G, i)
walls = []
for i, r in enumerate(roofs):
    x0, x1, z0, z1 = r["x0"], r["x1"] + 1, r["y0"], r["y1"] + 1
    walls.append((x0 + x1 + 2 * (z1 - .5), i, hull(x0 - .3, x1 + .3, z1 - .8, z1 - .2, WH)))         # южная
    walls.append((2 * (x1 - .5) + z0 + z1, i, hull(x1 - .8, x1 - .2, z0 - .3, z1 + .3, WH)))         # восточная
for _, i, h in sorted(walls, key=lambda w: w[0]):
    poly(h, G, i)
for q in (a, b):                                   # чернота вокруг — ровная
    q[q.max(-1) < 9] = 0
wr(P + ".src/open/school_in.png", a)
wr(P + ".src/open/school_out.png", b)
wr(P + "school/" + NAME + "_int.jpg", a, "-q:v", "1", "-pix_fmt", "yuvj444p")
wr(P + "school/" + NAME + "_ext.jpg", ext, "-q:v", "1", "-pix_fmt", "yuvj444p")
wr(P + "school/" + NAME + "_mask.png", np.dstack([R * 255, G.astype(np.float32), np.zeros_like(R)]))
f = P + "school/" + NAME + ".json"
j = json.load(open(f)) if os.path.exists(f) else {}
j.update({"map": NAME, "view": 12, "start": [29.5, 10.5], "rect": RECT, "house": SIGN, "rooms": [r["sign"] for r in roofs], "ext": NAME + "_ext.jpg",
          "int": NAME + "_int.jpg", "mask": NAME + "_mask.png",
          # выход во двор — проём в восточной стене коридора (клетки x 31, z 9..11)
          "zones": [{"id": "yard", "name": "Школьный двор", "kind": "zone", "rect": [31.2, 9.0, 32.6, 12.0], "dir": [1, 0],
                     "to": {"scene": "fifteen_school", "start": [48, 21]}}]})
json.dump(j, open(f, "w"), ensure_ascii=False, indent=1)
print(NAME, RECT)
