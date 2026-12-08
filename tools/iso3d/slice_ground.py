"""Нарезка рендера земли (tools/iso3d/ground.py) на тайлы пола изометрической карты.

  python3 tools/iso3d/slice_ground.py fifteen_yard [--preview]
Тайл 128×256, ромб клетки внизу, центр ромба в (64, 207) — как у набора (src/iso.py, tile_image).
Выход: assets/iso/tiles/painted/<map>3d/g_<x>_<y>.png. С --preview — ещё карта art_source/iso3d/<map>/preview_map.json
(копия карты с новым полом) для снимка tools/area_shot.py; в игру она не подключена.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
CX, CY = 64, 207


def main():
    name = sys.argv[1]
    src = ROOT / "art_source/iso3d" / name
    meta = json.loads((src / "cells.json").read_text())
    img = Image.open(src / "ground.png").convert("RGBA")
    ss = meta["ss"]
    if ss != 1:
        img = img.resize((img.width // ss, img.height // ss), Image.LANCZOS)
    out = ROOT / "assets/iso/tiles/painted" / f"{name}3d"
    out.mkdir(parents=True, exist_ok=True)
    mask = Image.new("L", (128, 256))
    e = 1   # на пиксель шире: без щелей между ромбами
    ImageDraw.Draw(mask).polygon([(CX, CY - 32 - e), (CX + 64 + e, CY), (CX, CY + 32 + e), (CX - 64 - e, CY)], fill=255)
    for key, (px, py) in meta["cells"].items():
        x, y = map(int, key.split(","))
        px, py = round(px), round(py)
        tile = img.crop((px - CX, py - CY, px - CX + 128, py - CY + 256))
        a = Image.new("L", tile.size)
        a.paste(tile.getchannel("A"), mask=mask)
        tile.putalpha(a)
        tile.save(out / f"g_{x}_{y}.png")
    print("тайлов", len(meta["cells"]), "→", out)
    if "--preview" in sys.argv:
        mp = json.loads((ROOT / "data/maps" / f"{name}.json").read_text())
        base = len(mp["palette"])
        ids = {}
        for y in range(meta["h"]):
            for x in range(meta["w"]):
                ids[(x, y)] = base + len(ids)
                mp["palette"].append(f"painted/{name}3d/g_{x}_{y}")
        mp["floor"] = [[ids[(x, y)] for x in range(meta["w"])] for y in range(meta["h"])]
        mp["rim_tiles"], mp["rim_margin"] = f"painted/{name}3d/g_", meta.get("margin", 0)
        (src / "preview_map.json").write_text(json.dumps(mp, ensure_ascii=False))
        print("карта", src / "preview_map.json")


if __name__ == "__main__":
    main()
