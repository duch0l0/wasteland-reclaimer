"""Шкура нижней панели из нарисованной рамки (art_source/ui/footer/<skin>_bar.png, Tripo banana_pro).

Рамку режем на три плиты (журнал · оружие · состояние) и тянем каждую по правилу 9 частей:
углы и края — в одном масштабе K (заклёпки не сплющиваются), середина ниши — по размеру блока.
Выход: assets/ui/footer_<skin>.png (S.SCREEN_W × PANEL_H) и footer_<skin>.json — где внутри ниш
писать (hud.py кладёт содержимое туда).

    python3 tools/build_footer_skin.py [steel|olive …]
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1280, 116
PLATES = [(0, 384), (384, 924), (924, 1280)]      # журнал · оружие · состояние
# плиты в исходнике: (x0, x1, поле слева, поле справа); поля сверху/снизу; масштаб рамки; фаска ниши
SKINS = {
    "steel": {"segs": [(0, 640, 95, 55), (640, 1400, 65, 65), (1400, 2048, 65, 95)], "mt": 55, "mb": 55,
              "k": 0.22, "bevel": 4},
    "olive": {"segs": [(0, 615, 105, 40), (615, 1318, 40, 40), (1318, 1955, 40, 110)], "mt": 100, "mb": 110,
              "k": 0.12, "bevel": 4},
}


def nine(src, size, ml, mr, mt, mb, k):
    """src — плита; size — (w, h) цели; поля в пикселях исходника, k — их масштаб."""
    sw, sh = src.size
    tw, th = size
    L, R, T, B = (max(1, round(v * k)) for v in (ml, mr, mt, mb))
    out = Image.new("RGBA", size)
    xs_src = [0, ml, sw - mr, sw]
    ys_src = [0, mt, sh - mb, sh]
    xs_dst = [0, L, tw - R, tw]
    ys_dst = [0, T, th - B, th]
    for i in range(3):
        for j in range(3):
            box = (xs_src[i], ys_src[j], xs_src[i + 1], ys_src[j + 1])
            dw, dh = xs_dst[i + 1] - xs_dst[i], ys_dst[j + 1] - ys_dst[j]
            if dw > 0 and dh > 0:
                out.paste(src.crop(box).resize((dw, dh), Image.LANCZOS), (xs_dst[i], ys_dst[j]))
    return out, (L, T, tw - R, th - B)


def build(skin):
    cfg = SKINS[skin]
    bar = Image.open(os.path.join(ROOT, f"art_source/ui/footer/{skin}_bar.png")).convert("RGBA")
    out = Image.new("RGBA", (W, H))
    wells = []
    for (x0, x1, ml, mr), (t0, t1) in zip(cfg["segs"], PLATES):
        plate, inner = nine(bar.crop((x0, 0, x1, bar.height)), (t1 - t0, H), ml, mr, cfg["mt"], cfg["mb"], cfg["k"])
        out.paste(plate, (t0, 0))
        b = cfg["bevel"]
        wells.append([t0 + inner[0] + b, inner[1] + b, t0 + inner[2] - b, inner[3] - b])
    os.makedirs(os.path.join(ROOT, "assets/ui"), exist_ok=True)
    out.save(os.path.join(ROOT, f"assets/ui/footer_{skin}.png"))
    with open(os.path.join(ROOT, f"assets/ui/footer_{skin}.json"), "w") as f:
        json.dump({"h": H, "wells": wells}, f)
    print(skin, "ниши:", wells)


if __name__ == "__main__":
    for s in sys.argv[1:] or list(SKINS):
        build(s)
