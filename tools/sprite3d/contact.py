"""Контактный лист кадров рендера: строки — направления, на песчаном фоне, с крестиком ступни."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

DIRS = ("down", "se", "right", "ne", "up", "nw", "left", "sw")


def sheet(folder, out, every=1, scale=2):
    folder = Path(folder)
    rows = [d for d in DIRS if (folder / d).is_dir()]
    frames = {d: sorted((folder / d).glob("*.png"))[::every] for d in rows}
    n = max(len(v) for v in frames.values())
    c = 179
    im = Image.new("RGBA", (n * c, len(rows) * c), (150, 128, 100, 255))
    dr = ImageDraw.Draw(im)
    for r, d in enumerate(rows):
        for i, p in enumerate(frames[d]):
            f = Image.open(p).convert("RGBA")
            if f.size != (c, c):
                f = f.resize((c, c), Image.LANCZOS)
            im.alpha_composite(f, (i * c, r * c))
            x, y = i * c + 89, r * c + 141
            dr.line((x - 4, y, x + 4, y), fill=(255, 0, 0, 255))
            dr.line((x, y - 4, x, y + 4), fill=(255, 0, 0, 255))
    im = im.resize((im.width * scale // 2, im.height * scale // 2), Image.LANCZOS)
    im.save(out)


if __name__ == "__main__":
    sheet(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1,
          int(sys.argv[4]) if len(sys.argv) > 4 else 2)
