"""Дорисовать локацию-мозаику: пустые углы, неверные места, стыки. Работает для любой локации с "frames"/"tiles".

  mosaic_tile.py вырез <локация> <кусок> X,Y,W,H [--заново="x,y x,y x,y;..."] [--слой=int --вскрыть=ВЫВЕСКА]
      → godot/painted/.src/<кусок>_in.png: готовая картина, а в пустых местах и в многоугольниках «заново» —
        снимок 3D-каркаса. Его и дорисовывает нейросеть (edit_asset_id): контекст вокруг уже на месте.
        Если есть генплан города (<локация>_plan.jpg, cityplan.py) — вместо каркаса берётся он; --подложка=каркас — по-старому,
        --каркас="x,y x,y …" — каркас только в многоугольнике (дом переделали после генплана).
        --песок=да: к --подложка=каркас — залить пустоту за краем карты песком и согреть землю (ВСЕГДА для новых кусков).
        --мягко=3: размыть подложку в зоне — иначе нейросеть оставит мультяшные контуры генплана.
        --маски=имя,имя: зона «заново» — силуэты домов из house_mask.py (комнаты: вокруг остаётся готовый город).
        --слой=int: кусок по слою «без крыши» (каркас со вскрытым домом), ляжет только в int и bare.
        X,Y,W,H и многоугольники — в общих px (mosaic.py где / кадры). Рядом <кусок>_zone.png — что менялось.
  mosaic_tile.py вклеить <локация> <кусок> <правка.png> [--перо=40]
      → godot/painted/<кусок>.jpg + <кусок>_a.png + <кусок>.json и запись в "tiles" локации.
        Берётся только зона (с мягким краем наружу) — остальное на полотне не меняется ни на пиксель.
  mosaic_tile.py заплатка <выход.png> <картина.png> <ш>x<в> x,y,w,h [--перо=6]
      → вырез с мягкими краями для дверей ("doors" → "patches") и контейнеров: картина приводится к ш×в
        (размер выреза, из которого её рисовали), из неё берётся x,y,w,h. Путь выхода — от godot/painted/.

Запуск: .venv/bin/python -I tools/godot/mosaic_tile.py …   (pygame-ce, ffmpeg, Godot; numpy не нужен)
"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mosaic  # noqa: E402
import pygame  # noqa: E402

GODOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "g.sh")   # с потолком памяти
PROJ = os.path.join(HERE, "..", "..", "godot")
P = mosaic.ROOT
SRC = os.path.join(P, ".src")


def godot(*args):
    r = subprocess.run([GODOT, "--path", PROJ, "--", "--novsync", *args], capture_output=True, text=True, timeout=420)
    bad = [l for l in r.stdout.splitlines() + r.stderr.splitlines() if "SCRIPT ERROR" in l]
    if bad:
        sys.exit("\n".join(bad))
    return r.stdout


def canvas(loc, tmp):
    out = godot(f"--painted=res://painted/{loc}", f"--dumpcanvas={tmp}", "--noactors", "--raw")
    line = [l for l in out.splitlines() if l.startswith("CANVAS")][0]
    return list(map(int, line.split()[1:]))


def skeleton(x, y, w, h, tmp, cutsign=None):
    """снимок каркаса ровно по рамке (камера встаёт по клеткам — снимаем с запасом и режем)"""
    ax, az = (round(v) for v in mosaic.at_of(x + w / 2, y + h / 2))
    cx, cy = mosaic.g(ax + .5, az + .5)
    mx = int(max(abs(cx - x - w / 2), 0)) + 4
    my = int(max(abs(cy - y - h / 2), 0)) + 4
    W, H = (w + 2 * mx + 1) // 2 * 2, (h + 2 * my + 1) // 2 * 2
    f = os.path.join(tmp, "sk.png")
    godot(f"--shot={f}", f"--at={ax},{az}", f"--zoom={H / mosaic.K}", f"--shotsize={W}x{H}", "--noactors", *([f"--cut={cutsign}"] if cutsign else []))
    s = pygame.image.load(f)
    return s.subsurface((round(x - (cx - W / 2)), round(y - (cy - H / 2)), w, h)).copy()


def plan(loc, x, y, w, h):
    """окно генплана города (cityplan.py), растянутое до 75 px/м; None — генплана нет"""
    f = os.path.join(P, loc + "_plan.json")
    if not os.path.exists(f):
        return None
    r = json.load(open(f))["rect"]
    img = pygame.image.load(f[:-5] + ".jpg")
    k = img.get_width() / r[2]
    box = pygame.Rect(int((x - r[0]) * k), int((y - r[1]) * k), math.ceil(w * k) + 2, math.ceil(h * k) + 2)
    part = pygame.Surface(box.size)
    part.blit(img, (0, 0), box)
    part = pygame.transform.smoothscale(part, (round(box.w / k), round(box.h / k)))
    out = pygame.Surface((w, h))
    out.blit(part, (round(r[0] + box.x / k - x), round(r[1] + box.y / k - y)))
    return out


def cut(loc, name, rect, opt):
    x, y, w, h = rect
    with tempfile.TemporaryDirectory() as tmp:
        ox, oy, cw, ch = canvas(loc, tmp)
        pic = pygame.image.load(os.path.join(tmp, opt.get("слой", "ext") + ".png"))
        cov = pygame.image.load(os.path.join(tmp, "cover.png"))
        sk = None if opt.get("слой") == "int" or opt.get("подложка") == "каркас" else plan(loc, x, y, w, h)
        if sk is None:
            sk = skeleton(x, y, w, h, tmp, opt.get("вскрыть"))
        elif opt.get("каркас"):      # часть каркаса переделали после генплана: в многоугольниках — он
            new = skeleton(x, y, w, h, tmp)
            m = pygame.Surface((w, h), pygame.SRCALPHA)
            for poly in opt["каркас"].split(";"):
                pygame.draw.polygon(m, (255, 255, 255, 255), [tuple(round(float(v) - o) for v, o in zip(p.split(","), (x, y))) for p in poly.split()])
            lay = pygame.Surface((w, h), pygame.SRCALPHA)
            lay.blit(new, (0, 0))
            lay.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            sk.blit(lay, (0, 0))
    zone = pygame.Surface((w, h))
    for cy in range(-1, h // 16 + 2):
        for cx in range(-1, w // 16 + 2):
            px, py = cx * 16 + (ox - x) % 16, cy * 16 + (oy - y) % 16
            i, j = (px + x - ox) // 16, (py + y - oy) // 16
            if not (0 <= i < cov.get_width() and 0 <= j < cov.get_height()) or cov.get_at((i, j))[0] < 128:
                zone.fill((255, 255, 255), (px, py, 16, 16))
    for poly in filter(None, opt.get("заново", "").split(";")):
        pygame.draw.polygon(zone, (255, 255, 255), [tuple(round(float(v) - o) for v, o in zip(p.split(","), (x, y))) for p in poly.split()])
    for m in filter(None, opt.get("маски", "").split(",")):      # комнаты: зона — силуэты домов (house_mask.py)
        k = pygame.image.load(os.path.join(SRC, m + "_hard.png"))
        zone.blit(pygame.mask.from_threshold(k, (255, 255, 255), (90, 90, 90)).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), (0, 0))
    out = pygame.Surface((w, h))
    out.blit(sk, (0, 0))
    keep = pygame.mask.from_threshold(zone, (0, 0, 0), (40, 40, 40)).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
    top = pygame.Surface((w, h), pygame.SRCALPHA)
    top.blit(pic, (ox - x, oy - y))
    top.blit(keep, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    out.blit(top, (0, 0))
    os.makedirs(SRC, exist_ok=True)
    pygame.image.save(out, os.path.join(SRC, name + "_in.png"))
    pygame.image.save(zone, os.path.join(SRC, name + "_zone.png"))
    json.dump({"rect": rect, **({"layers": ["int", "bare"]} if opt.get("слой") == "int" else {})}, open(os.path.join(SRC, name + "_rect.json"), "w"))
    if "песок" in opt:       # подложка-каркас: пустота за краем карты — песок, земля теплее (как у готовых кадров)
        f, z = (os.path.join(SRC, name + e) for e in ("_in.png", "_zone.png"))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f, "-i", z, "-f", "lavfi", "-i", f"color=0x8a6c47:s={w}x{h}",
                        "-filter_complex", "[0]split[a][b];[b]colorkey=0x28231e:0.005:0.0[k];[2][k]overlay=shortest=1,"
                        "colorchannelmixer=rr=0.97:gg=0.97:bb=0.84,format=gbrp[c];[a]format=gbrp[a1];[1]format=gbrp[m];"
                        "[a1][c][m]maskedmerge", "-frames:v", "1", "-update", "1", f + ".t.png"], check=True)
        os.replace(f + ".t.png", f)
    if opt.get("мягко"):     # чёткую подложку нейросеть сохраняет вместе с контурами генплана, размытую — перерисовывает
        f, z = (os.path.join(SRC, name + e) for e in ("_in.png", "_zone.png"))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f, "-i", z, "-filter_complex",
                        f"[0]format=gbrp,split[a][b];[b]dilation,dilation,erosion,erosion,gblur=sigma={opt['мягко']},eq=saturation=0.85,format=gbrp[c];"
                        "[1]format=gbrp[m];[a][c][m]maskedmerge", "-update", "1", f + ".t.png"], check=True)
        os.replace(f + ".t.png", f)
    print("вырез:", os.path.relpath(os.path.join(SRC, name + "_in.png")))


def paste(loc, name, img, opt):
    meta = json.load(open(os.path.join(SRC, name + "_rect.json")))
    rect = meta["rect"]
    w, h = rect[2:]
    r = int(opt.get("перо", 40))
    # зона растёт наружу на полпера и размывается: внутри зоны — только новое, снаружи плавно старое
    z = pygame.image.load(os.path.join(SRC, name + "_zone.png"))
    m = pygame.mask.from_threshold(z, (255, 255, 255), (60, 60, 60))
    big = pygame.Surface((w, h))
    s = m.to_surface(setcolor=(255, 255, 255), unsetcolor=(0, 0, 0))
    s.set_colorkey((0, 0, 0))
    for dx in range(-r, r + 1, max(2, r // 6)):
        for dy in range(-r, r + 1, max(2, r // 6)):
            if dx * dx + dy * dy <= r * r:
                big.blit(s, (dx, dy))
    pygame.image.save(big, os.path.join(SRC, name + "_grow.png"))
    ff = ["ffmpeg", "-loglevel", "error", "-y"]
    subprocess.run(ff + ["-i", os.path.join(SRC, name + "_grow.png"), "-vf", f"format=gray,gblur=sigma={r / 3}", os.path.join(P, name + "_a.png")], check=True)
    subprocess.run(ff + ["-i", img, "-vf", f"scale={w}:{h}:flags=lanczos", "-q:v", "1", "-pix_fmt", "yuvj444p", os.path.join(P, name + ".jpg")], check=True)
    json.dump({**meta, "ext": name + ".jpg", "alpha": name + "_a.png"}, open(os.path.join(P, name + ".json"), "w"))
    f = os.path.join(P, loc + ".json")
    j = json.load(open(f, encoding="utf-8"))
    t = j.setdefault("tiles", [])
    if name not in t:
        t.append(name)
    mosaic.save_loc(f, j)
    print("вклеено:", name)


def patch(out, img, size, rect, opt):
    w, h = size
    x, y, pw, ph = rect
    f = int(opt.get("перо", 6))
    src = pygame.image.load(img)
    full = pygame.Surface(src.get_size(), pygame.SRCALPHA)
    full.blit(src, (0, 0))
    s = pygame.transform.smoothscale(full, (w, h))
    o = s.subsurface((x, y, pw, ph)).copy()
    for j in range(ph):
        for i in range(pw):
            d = min(i, j, pw - 1 - i, ph - 1 - j)
            if d < f:
                c = o.get_at((i, j))
                o.set_at((i, j), (c.r, c.g, c.b, round(255 * (d + .5) / f)))
    out = os.path.join(P, out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pygame.image.save(o, out)
    print("заплатка:", os.path.relpath(out))


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if not v.startswith("--")]
    o = dict(v[2:].split("=", 1) for v in sys.argv[1:] if v.startswith("--"))
    if a[0] == "вырез":
        cut(a[1], a[2], list(map(int, a[3].split(","))), o)
    elif a[0] == "вклеить":
        paste(a[1], a[2], a[3], o)
    elif a[0] == "заплатка":
        patch(a[1], a[2], tuple(map(int, a[3].split("x"))), list(map(int, a[4].split(","))), o)
