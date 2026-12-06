"""Кадры рендера → набор «painted_clips», который движок уже читает (src/creature_battle.py).

python3 tools/sprite3d/pack.py FRAMES_DIR OUT_DIR ACTOR
  FRAMES_DIR/<клип>/<направление>/NNN.png  (квадрат, кратный 179; ступни в (89, 141))
  → OUT_DIR/ACTOR.json  {клип: [кадров, x, y, ширина, высота]}
  → OUT_DIR/ACTOR_<клип>.png  — 8 строк направлений (порядок DIRECTIONS), кадры слева направо,
    общий для клипа прямоугольник (x, y) внутри клетки 179×179.
"""
import json
import os
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grade import grade  # noqa: E402  цветокоррекция под рисованный стиль

GRADE_MTIME = (Path(__file__).resolve().parent / "grade.py").stat().st_mtime   # поменяли коррекцию — перепаковать

CELL = 179
DIRECTIONS = ("down", "se", "right", "ne", "up", "nw", "left", "sw")
MIRROR = {"left": "right", "sw": "se", "nw": "ne"}  # если левые не рендерили — зеркалим


def load_cell(path):
    im = Image.open(path).convert("RGBA")
    if im.size != (CELL, CELL):
        im = im.resize((CELL, CELL), Image.LANCZOS)
    return grade(im)


def pack(frames_dir, out_dir, actor, alpha_floor=6):
    """Листы клипов. Клип, чьи кадры не новее готового листа, не пережимается (лист и раскладка — как были);
    остальные — параллельно по ядрам: WebP method 6 медленный, а результат от этого не меняется."""
    from concurrent.futures import ProcessPoolExecutor
    frames_dir, out_dir = Path(frames_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    old_path = out_dir / f"{actor}.json"
    old = json.loads(old_path.read_text()) if old_path.exists() else {}
    layout, todo = {}, []
    for clip_dir in sorted(p for p in frames_dir.iterdir()
                           if p.is_dir() and not p.name.startswith("_")):  # meta.json, _pieces — не клипы
        sheet = out_dir / f"{actor}_{clip_dir.name}.webp"
        newest = max([GRADE_MTIME] + [f.stat().st_mtime for f in clip_dir.rglob("*.png")])
        if clip_dir.name in old and sheet.exists() and sheet.stat().st_mtime > newest:
            layout[clip_dir.name] = old[clip_dir.name]
        else:
            todo.append(clip_dir)
    with ProcessPoolExecutor(max(1, min(len(todo), (os.cpu_count() or 2) - 1))) as ex:
        for clip, lay in zip([c.name for c in todo],
                             ex.map(pack_clip, todo, [out_dir] * len(todo), [actor] * len(todo),
                                    [alpha_floor] * len(todo))):
            layout[clip] = lay
    layout = dict(sorted(layout.items()))
    (out_dir / f"{actor}.json").write_text(json.dumps(layout))
    meta = frames_dir / "meta.json"   # длина шага из render.py — движок крутит ходьбу по пройденному пути
    if meta.exists():
        (out_dir / f"{actor}_meta.json").write_text(meta.read_text())
    return layout


def pack_clip(clip_dir, out_dir, actor, alpha_floor):
    clip = clip_dir.name
    cells = {}
    for d in DIRECTIONS:
        src = clip_dir / d
        if src.is_dir():
            cells[d] = [load_cell(p) for p in sorted(src.glob("*.png"))]
        elif d in MIRROR and (clip_dir / MIRROR[d]).is_dir():
            cells[d] = [im.transpose(Image.FLIP_LEFT_RIGHT)
                        for im in (load_cell(p) for p in sorted((clip_dir / MIRROR[d]).glob("*.png")))]
            # зеркало сдвигает ступню 89→89 (179-1-89 = 89), так что якорь сохраняется
    if len(cells) != 8:
        raise SystemExit(f"{clip}: нет направлений {set(DIRECTIONS) - set(cells)}")
    counts = {len(v) for v in cells.values()}
    if len(counts) != 1:
        raise SystemExit(f"{clip}: разное число кадров по направлениям {counts}")
    n = counts.pop()
    box = None
    for v in cells.values():
        for im in v:
            # почти прозрачная кайма от сглаживания не должна раздувать рамку
            b = im.getchannel("A").point(lambda a: 255 if a > alpha_floor else 0).getbbox()
            if b:
                box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]),
                                             max(box[2], b[2]), max(box[3], b[3]))
    x, y, x1, y1 = box
    w, h = x1 - x, y1 - y
    sheet = Image.new("RGBA", (n * w, 8 * h))
    for r, d in enumerate(DIRECTIONS):
        for i, im in enumerate(cells[d]):
            sheet.paste(im.crop((x, y, x1, y1)), (i * w, r * h))
    # WebP без потерь (exact — цвет и под прозрачным как был): пиксель в пиксель как PNG, на ~20% легче
    # во временный файл и переименовать: оборванная запись (выключили комп) не оставит битый лист,
    # который упаковщик потом примет за готовый (05.12: так побились 9 листов Мо)
    tmp = out_dir / f"{actor}_{clip}.webp.part"
    sheet.save(tmp, "WEBP", lossless=True, method=6, quality=100, exact=True)
    os.replace(tmp, out_dir / f"{actor}_{clip}.webp")
    (out_dir / f"{actor}_{clip}.png").unlink(missing_ok=True)
    return [n, x, y, w, h]


if __name__ == "__main__":
    print(pack(*sys.argv[1:4]))
