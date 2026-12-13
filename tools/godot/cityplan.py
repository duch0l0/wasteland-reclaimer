"""Генплан города: снимок каркаса целиком + уже готовая живопись поверх → исходник для нейросети.

  cityplan.py принять <карта> <локация> <ответ.png> [--тон=0.80,0.84,0.81]
        Ответ нейросети → godot/painted/<локация>_plan.jpg + .json (рамка в G). --тон — множители RGB, чтобы песок
        совпал с готовыми кадрами. Дальше mosaic_tile.py вырез сам берёт генплан подложкой вместо каркаса.
  cityplan.py снять <карта|town> <локация> <выход.png> [--w=3840 --h=2160]
        Печатает рамку в общих px (G) — её и записать в генплан. Для вырезов: cityplan.py рамка.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mosaic  # noqa: E402
import mosaic_tile as T  # noqa: E402
import pygame  # noqa: E402


def frame(mid, W, H):
    """кадр, в который влезает вся карта с полями 2%: (клетка центра, метров по высоте, x, y, w, h в G)"""
    m = json.load(open(os.path.join(T.PROJ, "data/maps", mid + ".json"), encoding="utf-8"))
    ax, az = m["w"] // 2, m["h"] // 2
    c = mosaic.g(ax + .5, az + .5)
    pts = [mosaic.g(x, z) for x in (0, m["w"]) for z in (0, m["h"])]
    bw = 2 * max(abs(p[0] - c[0]) for p in pts) * 1.02
    bh = 2 * max(abs(p[1] - c[1]) for p in pts) * 1.06
    h = max(bh, bw * H / W)
    zoom = round(h / mosaic.K, 2)
    h = zoom * mosaic.K
    w = h * W / H
    return ax, az, zoom, [c[0] - w / 2, c[1] - h / 2, w, h]


def overlay(img, loc, rect, tmp):
    """готовая живопись локации поверх общего снимка"""
    k = img.get_width() / rect[2]
    ox, oy, cw, ch = T.canvas(loc, tmp)
    pic = pygame.image.load(os.path.join(tmp, "ext.png"))
    cov = pygame.image.load(os.path.join(tmp, "cover.png"))
    rgb = pygame.Surface(cov.get_size(), 0, 32)      # cover — 8 бит: порог по нему не берётся
    rgb.blit(cov, (0, 0))
    m = pygame.mask.from_threshold(rgb, (255, 255, 255), (127, 127, 127))
    a = pygame.transform.scale(m.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), (cov.get_width() * 16, cov.get_height() * 16))
    top = pygame.Surface((cw, ch), pygame.SRCALPHA)
    top.blit(pic, (0, 0))
    top.blit(a, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    top = pygame.transform.smoothscale(top, (round(cw * k), round(ch * k)))
    full = pygame.Surface(img.get_size(), 0, 32)
    full.blit(img, (0, 0))
    full.blit(top, (round((ox - rect[0]) * k), round((oy - rect[1]) * k)))
    return full


def shoot(mid, loc, out, W, H):
    ax, az, zoom, rect = frame(mid, W, H)
    k = W / rect[2]
    with tempfile.TemporaryDirectory() as tmp:
        f = os.path.join(tmp, "sk.png")
        T.godot(f"--shot={f}", f"--at={ax},{az}", f"--zoom={zoom}", f"--shotsize={W}x{H}", "--noactors")
        img = pygame.image.load(f)
        if os.path.exists(os.path.join(T.P, loc + ".json")):
            img = overlay(img, loc, rect, tmp)
    pygame.image.save(img, out)
    print("генплан:", out, "рамка G:", [round(v, 1) for v in rect], "масштаб", round(1 / k, 3))


def accept(mid, loc, img, tone):
    import subprocess
    rect = frame(mid, 3840, 2160)[3]
    r, g, b = tone.split(",")
    out = os.path.join(T.P, loc + "_plan.jpg")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", img, "-vf", f"colorchannelmixer=rr={r}:gg={g}:bb={b}",
                    "-q:v", "1", "-pix_fmt", "yuvj444p", out], check=True)
    json.dump({"rect": [round(v, 2) for v in rect]}, open(out[:-4] + ".json", "w"))
    with tempfile.TemporaryDirectory() as tmp:      # готовые кадры поверх генплана — смотреть швы и тон
        pygame.image.save(overlay(pygame.image.load(out), loc, rect, tmp), os.path.join(T.SRC, loc + "_plan_check.png"))
    print("генплан принят:", os.path.relpath(out))


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if not v.startswith("--")]
    o = dict(v[2:].split("=", 1) for v in sys.argv[1:] if v.startswith("--"))
    if a[0] == "снять":
        shoot(a[1], a[2], a[3], int(o.get("w", 3840)), int(o.get("h", 2160)))
    elif a[0] == "принять":
        accept(a[1], a[2], a[3], o.get("тон", "1,1,1"))
    elif a[0] == "рамка":
        print(frame(a[1], int(o.get("w", 3840)), int(o.get("h", 2160))))
