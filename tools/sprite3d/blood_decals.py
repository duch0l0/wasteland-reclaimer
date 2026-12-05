"""Лист рисованной крови (SpriteCook) → отдельные пятна для пола: assets/fx/blood/.

  python3 tools/sprite3d/blood_decals.py art_source/3d/_lib/blood_src/a.png [b.png …]

Лист: три ряда на прозрачном — крупные лужи, средние (одна размазана), мелкие брызги и потёки.
Ряды и пятна разделяются пустыми полосами (капли вокруг лужи остаются с ней).
Выход: pool_NN.png (лужи), smear_NN.png (размазанные, вытянутые > 1.9:1), splat_NN.png (мелкие брызги);
вертикальные потёки (для стен) отбрасываются. Пятна сплющены в 2:1 — как пол под камерой игры.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "fx" / "blood"


def bands(busy, min_gap):
    runs, start, gap = [], None, 0
    for i, b in enumerate(list(busy) + [False] * min_gap):
        if b:
            start = i if start is None else start
            gap = 0
        elif start is not None:
            gap += 1
            if gap >= min_gap:
                runs.append((start, i - gap + 1))
                start, gap = None, 0
    return runs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    n = {"pool": 0, "smear": 0, "splat": 0}
    for sheet in sys.argv[1:]:
        im = Image.open(sheet).convert("RGBA")
        a = im.getchannel("A").point(lambda v: 255 if v > 20 else 0)
        w, h = im.size
        px = a.load()
        rows = bands([any(px[x, y] for x in range(0, w, 2)) for y in range(h)], 14)
        rows = [r for r in rows if r[1] - r[0] > 40]
        for ri, (y0, y1) in enumerate(rows):
            cols = bands([any(px[x, y] for y in range(y0, y1, 2)) for x in range(w)], 5 if ri == len(rows) - 1 else 16)
            for x0, x1 in cols:
                bb = a.crop((x0, y0, x1, y1)).getbbox()
                if not bb or bb[2] - bb[0] < 30:
                    continue
                piece = im.crop((x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3]))
                pw, ph = piece.size
                if ri == len(rows) - 1:
                    if ph > pw * 1.5:          # потёк вниз — для стены, не для пола
                        continue
                    kind = "splat"
                else:
                    kind = "smear" if pw > ph * 1.9 else "pool"
                # лежит на полу: лужа — высота ≈ половина ширины; брызги нарисованы сверху — сплющить вдвое
                piece = piece.resize((pw, min(ph, round(pw * .55)) if kind != "splat" else round(ph * .55)),
                                     Image.LANCZOS)
                piece.save(OUT / f"{kind}_{n[kind]:02d}.png")
                n[kind] += 1
    print(n)


if __name__ == "__main__":
    main()
