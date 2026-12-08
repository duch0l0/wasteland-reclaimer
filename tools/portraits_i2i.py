"""Рисованные портреты жителей: исходник модели (art_source/3d/CITY/KEY/views/front.png) → Tripo image-to-image
(5 кр.): тот же персонаж крупным планом, чёткая масляная живопись, тёплый свет, тёмно-коричневый фон.

  python3 tools/portraits_i2i.py [CITY …] [--limit N] [--force]

Оригинал 1024² — art_source/portraits/CITY/KEY.png, в игру — assets/portraits/CITY/KEY.png (256²).
Готовое пропускается. --refinish — только перерезать оригиналы (белые поля), без запросов. Рид — CITY=hero. Пробу Гены автор принял 06.12 («гена норм вышел»).
"""
import sys
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/sprite3d"))
import tripo_hero as T  # noqa: E402

SKIP = {"bestiary", "props", "_lib"}
PROMPT = ("Close-up bust portrait of exactly this same character (same face, same headwear, same clothes and colours). "
          "Head and upper chest only, the head is large and fills the upper half of the square frame, top of the head near "
          "the top edge, cropped at mid-chest, three-quarter view. Hand-painted game character portrait, crisp sharp detailed "
          "oil painting with visible confident brushwork, fine detail on skin, wrinkles and fabric, warm firelight from the "
          "left, plain dark warm brown background. Same painterly style as the reference. No text, no frame, no border.")


BG = (42, 31, 23)
# один и тот же человек под другим ключом (копия модели без своих views/) — портрет общий
ALIAS = {("baker", "amos"): ("fifteen", "amos"), ("baker", "amos_b7"): ("fifteen", "amos"),
         ("baker", "iskra_out"): ("baker", "iskra")}


def finish(raw, out):
    """Генератор иногда оставляет белое поле или виньетку: белое от краёв — прочь, кадр — по внутренней части,
    остатки углов — тёмный фон. Затем 256²."""
    from PIL import ImageDraw
    im = Image.open(raw).convert("RGBA")
    w, h = im.size
    for s in [(x, y) for x in range(0, w, w // 16) for y in (0, h - 1)] + [(x, y) for y in range(0, h, h // 16) for x in (0, w - 1)]:
        r, g, b, a = im.getpixel(s)
        if a and min(r, g, b) > 200:
            ImageDraw.floodfill(im, s, (0, 0, 0, 0), thresh=45)
    from PIL import ImageFilter
    alpha = im.getchannel("A")
    im.putalpha(alpha.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(1.2)))   # светлая кайма по срезу — прочь
    box = alpha.point(lambda v: 255 if v > 0 else 0).getbbox() or (0, 0, w, h)
    bw, bh = box[2] - box[0], box[3] - box[1]
    empty = alpha.histogram()[0] / (w * h)      # доля вычищенного (поле, виньетка, круглый медальон)
    if bw < w * 0.97 or bh < h * 0.97 or empty > 0.04:          # было поле: берём квадрат по внутренней части (без скруглённых углов)
        side = int(min(bw, bh) * (0.80 if empty < 0.12 else 0.66))   # без рваного края бюста; круг — вписанный квадрат
        cx = (box[0] + box[2]) // 2
        top = box[1] + int(min(bw, bh) * (0.03 if empty < 0.12 else 0.12))
        im = im.crop((cx - side // 2, top, cx - side // 2 + side, top + side))
    elif Path(raw).parts[-2:] == ("hero", "reed.png"):   # у Рида фигура в кадре мельче остальных — ближе
        im = im.crop((int(w * 0.17), int(h * 0.06), int(w * 0.83), int(h * 0.72)))
    else:                                       # без поля — чуть ближе: голова крупнее, низ бюста за кадром
        im = im.crop((int(w * 0.08), int(h * 0.02), int(w * 0.92), int(h * 0.86)))
    bg = Image.new("RGBA", im.size, BG + (255,))
    bg.alpha_composite(im)
    out.parent.mkdir(parents=True, exist_ok=True)
    bg.convert("RGB").resize((256, 256), Image.LANCZOS).save(out)


def one(front):
    city, key = front.parts[-4], front.parts[-3]
    raw = ROOT / "art_source/portraits" / city / f"{key}.png"
    out = ROOT / "assets/portraits" / city / f"{key}.png"
    tmp = ROOT / ".scratch/por_i2i" / city / key
    try:
        T.run(["generate", "image-to-image", str(front), "--prompt", PROMPT], out=tmp)
        gen = next(tmp.rglob("generated_image.png"))
        raw.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(gen, raw)
        finish(raw, out)
        shutil.rmtree(tmp, ignore_errors=True)
        return f"готово {city} {key}"
    except (SystemExit, StopIteration, Exception) as e:
        return f"ОШИБКА {city} {key}: {str(e)[-300:]}"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    if limit is not None:
        args = [a for a in args if a != str(limit)]
    force = "--force" in sys.argv
    if "--refinish" in sys.argv:            # перерезать готовые оригиналы, без запросов
        for raw in sorted((ROOT / "art_source/portraits").glob("*/*.png")):
            finish(raw, ROOT / "assets/portraits" / raw.parts[-2] / raw.name)
        return
    fronts = [p for p in sorted((ROOT / "art_source/3d").glob("*/*/views/front.png"))
              if p.parts[-4] not in SKIP and (not args or p.parts[-4] in args)
              and (force or not (ROOT / "art_source/portraits" / p.parts[-4] / f"{p.parts[-3]}.png").exists())]
    if "--npc-only" in sys.argv:            # врагам портрет не нужен — с ними не разговаривают
        import json
        def kind(city, key):
            cfg = ROOT / "data/city_art" / f"{city}.json"
            cast = json.loads(cfg.read_text())["cast"] if cfg.exists() else {}
            return cast.get(key, {}).get("kind", "enemy") if isinstance(cast.get(key), dict) else "enemy"
        fronts = [p for p in fronts if kind(p.parts[-4], p.parts[-3]) != "enemy"]
    fronts = fronts[:limit] if limit else fronts
    print(f"к работе {len(fronts)}, ≈{len(fronts) * 5} кр.", flush=True)
    with ThreadPoolExecutor(2) as ex:   # при 4 Tripo отвечал кодом 9 (лимит параллельных задач)
        for msg in ex.map(one, fronts):
            print(msg, flush=True)
    for (c, k), (sc, sk) in ALIAS.items():
        src = ROOT / "art_source/portraits" / sc / f"{sk}.png"
        if src.exists():
            dst = ROOT / "art_source/portraits" / c / f"{k}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, dst)
            finish(dst, ROOT / "assets/portraits" / c / f"{k}.png")
    print("ВСЁ", flush=True)


if __name__ == "__main__":
    main()
