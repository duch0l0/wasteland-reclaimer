"""Корпус «ПУЛЬСа» и кнопка-вкладка из картинок Tripo (tools/puls_art.py) → assets/ui/puls_*.png + puls.json.

Корпус режем по правилу 9 частей в одном масштабе K (заклёпки и динамик не плывут): слева — плита с табличкой
и динамиком, справа — рамка кинескопа; стекло (чёрное) вырезаем в прозрачность — под ним игра рисует экран.
Белый фон срезаем заливкой от краёв. В puls.json — где стекло, плита и табличка в готовом окне.

    python3 tools/build_puls_skin.py
"""
import glob
import json
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art_source/ui/puls")
OUT = os.path.join(ROOT, "assets/ui")
BOX = (1264, 598)            # окно над нижней панелью (1280×(720−116)), отступы 8 и 3
K = 0.32
# корпус (body_1): рамка 54..1995 × 409..1639; стекло 707..1777 × 627..1413; плита 54..535; табличка 158..495 × 547..651
BODY = {"x": (54, 790, 1700, 1995), "y": (409, 700, 1200, 1639)}
GLASS = (707, 627, 1777, 1413)
PLATE = (54, 409, 535, 1639)
NAME = (158, 547, 495, 651)
SPEAKER_TOP = 1229
# кнопка (button_0): 37..2012 × 526..1523, лицо с 300 по 1750 и 760..1260
BTN = {"x": (37, 300, 1750, 2012), "y": (526, 760, 1260, 1523)}
BTN_SIZE = (118, 38)


def src(name):
    return Image.open(glob.glob(os.path.join(SRC, name, "tripo-out/*/*/generated_image.png"))[0]).convert("RGBA")


def cut_white(im):
    """Белый фон от краёв → прозрачность, край альфы чуть подъедаем (без белой каймы)."""
    rgb = im.convert("RGB")
    w, h = rgb.size
    mark = (255, 0, 255)
    for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        ImageDraw.floodfill(rgb, seed, mark, thresh=40)
    a = rgb.point(lambda v: 0).convert("L")
    r, g, b = rgb.split()
    m = ImageChops.multiply(ImageChops.multiply(r.point(lambda v: 255 if v == 255 else 0),
                                                g.point(lambda v: 255 if v == 0 else 0)),
                            b.point(lambda v: 255 if v == 255 else 0))
    a = ImageChops.invert(m).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1))
    im.putalpha(ImageChops.darker(im.getchannel("A"), a))
    return im


def cut_glass(im):
    """Чёрное стекло кинескопа → прозрачность (заливка от центра стекла)."""
    rgb = im.convert("RGB")
    cx, cy = (GLASS[0] + GLASS[2]) // 2, (GLASS[1] + GLASS[3]) // 2
    ImageDraw.floodfill(rgb, (cx, cy), (255, 0, 255), thresh=60)
    r, g, b = rgb.split()
    m = ImageChops.multiply(ImageChops.multiply(r.point(lambda v: 255 if v == 255 else 0),
                                                g.point(lambda v: 255 if v == 0 else 0)),
                            b.point(lambda v: 255 if v == 255 else 0))
    x0, y0, x1, y1 = m.getbbox()          # блики на стекле светлее порога — добираем скруглённой маской
    rr = Image.new("L", m.size)
    ImageDraw.Draw(rr).rounded_rectangle((x0 + 30, y0 + 30, x1 - 30, y1 - 30), radius=110, fill=255)
    m = ImageChops.lighter(m, rr)
    m = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.5))
    im.putalpha(ImageChops.darker(im.getchannel("A"), ImageChops.invert(m)))
    return im


def nine(im, xs, ys, size, k):
    """xs, ys — 4 границы в исходнике; поля в масштабе k, середина тянется до size."""
    tw, th = size
    dx = [0, round((xs[1] - xs[0]) * k), tw - round((xs[3] - xs[2]) * k), tw]
    dy = [0, round((ys[1] - ys[0]) * k), th - round((ys[3] - ys[2]) * k), th]
    out = Image.new("RGBA", size)
    for i in range(3):
        for j in range(3):
            box = (xs[i], ys[j], xs[i + 1], ys[j + 1])
            w, h = dx[i + 1] - dx[i], dy[j + 1] - dy[j]
            if w > 0 and h > 0:
                out.paste(im.crop(box).resize((w, h), Image.LANCZOS), (dx[i], dy[j]))
    return out, dx, dy


def to_box(v, axis, d):
    """Координата исходника → координата в готовой картинке (для точек в полях; середина — линейно)."""
    s = BODY[axis]
    if v <= s[1]:
        return round((v - s[0]) * K)
    if v >= s[2]:
        return d[2] + round((v - s[2]) * K)
    return d[1] + round((v - s[1]) / (s[2] - s[1]) * (d[2] - d[1]))


def main():
    body = cut_glass(cut_white(src("body_1")))
    img, dx, dy = nine(body, BODY["x"], BODY["y"], BOX, K)
    img = img.filter(ImageFilter.UnsharpMask(1.2, 60, 2))
    img.save(os.path.join(OUT, "puls_body.png"))
    rect = lambda r: [to_box(r[0], "x", dx), to_box(r[1], "y", dy), to_box(r[2], "x", dx), to_box(r[3], "y", dy)]
    meta = {"size": BOX, "glass": rect(GLASS), "plate": rect(PLATE), "name": rect(NAME),
            "speaker_top": to_box(SPEAKER_TOP, "y", dy), "button": BTN_SIZE}
    btn = cut_white(src("button_0"))
    kb = BTN_SIZE[1] / (BTN["y"][3] - BTN["y"][0])
    b, _, _ = nine(btn, BTN["x"], BTN["y"], BTN_SIZE, kb)
    b.filter(ImageFilter.UnsharpMask(1, 50, 2)).save(os.path.join(OUT, "puls_button.png"))
    with open(os.path.join(OUT, "puls.json"), "w") as f:
        json.dump(meta, f)
    print(meta)


if __name__ == "__main__":
    main()
