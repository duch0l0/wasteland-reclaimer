"""Все персонажи и враги акта I одним файлом: docs/previews/act1_cast.html (картинки внутри, открывается без сети).

  python3 tools/act1_gallery.py [--out путь.html] [--pdf]     # --pdf — рядом тот же файл в PDF

У каждого: кадр спрайта (боевой набор 3D-конвейера, idle вполоборота), портрет, исходный лист художника,
имя, роль, оружие и готовность — модель (rig.glb) / спрайты (assets/cities/*/actors/combat) / портрет.
"""
import base64
import hashlib
import html
import io
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CITIES = [("hero", "Герой"), ("fifteen", "Пятнадцатая"), ("baker", "Бейкер"), ("barstow", "Барстоу"),
          ("zzyzx", "Зайзикс"), ("needles", "Нидлс")]
ART = Path("~/Загрузки/Жители первого акта").expanduser()
WEAPON_RU = {"pistol": "пистолет", "pistol10": "пистолет 10 мм", "laser_pistol": "лазерный пистолет", "smg": "ПП",
             "assault_rifle": "автомат", "hunting_rifle": "охотничья винтовка", "sniper": "снайперка",
             "shotgun": "дробовик", "sawedoff": "обрез", "flamer": "огнемёт", "knife": "нож", "machete": "мачете",
             "sharp_scrap": "заточка", "sledge": "кувалда", "spear": "копьё", "bottle": "бутылка", "cane": "клюка"}


def b64(img, size):
    img = img.convert("RGBA")
    img.thumbnail((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=88)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def cutout(img):
    """Вид художника на белом/сером фоне → фигура без фона, обрезанная по себе (фон заливкой от краёв)."""
    from PIL import ImageDraw
    im = img.convert("RGBA")
    im.thumbnail((900, 900), Image.LANCZOS)
    w, h = im.size
    for x, y in [(x, y) for x in range(0, w, max(1, w // 24)) for y in (0, h - 1)] + \
                [(x, y) for y in range(0, h, max(1, h // 24)) for x in (0, w - 1)]:
        r, g, b, a = im.getpixel((x, y))
        if a and min(r, g, b) > 150 and max(r, g, b) - min(r, g, b) < 25:      # светлый ровный фон
            ImageDraw.floodfill(im, (x, y), (0, 0, 0, 0), thresh=16)
    box = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    return im.crop(box) if box else im


def _runs(values, gap):
    """Отрезки, где values > 0, разделённые пустотой не уже gap."""
    runs, start, empty = [], None, 0
    for i, v in enumerate(values):
        if v:
            if start is None:
                start = i
            empty = 0
        elif start is not None:
            empty += 1
            if empty >= gap:
                runs.append((start, i - empty + 1))
                start, empty = None, 0
    if start is not None:
        runs.append((start, len(values) - empty))
    return runs


# листы, где виды стоят вплотную (ружьё, шланг, сеть заходят к соседу): рамка вида спереди в долях листа
FRONT_BOX = {"crypt_keeper": (0, 0, .555, 1), "grey_netter": (0, 0, .46, 1), "feral_conductor": (0, 0, .36, 1),
             "gas_firebug": (0, 0, .5, 1), "grey_archer": (0, 0, .35, 1), "morrow_boss": (0, 0, .5, 1),
             "sniper": (0, 0, .38, 1), "feral_marine": (0, 0, .366, 1), "robot_skel": (.214, 0, .497, 1)}


def front_of_sheet(img, cell=None, key=None):
    """Вид спереди из листа ракурсов: по ячейке manifest бестиария; иначе — верхняя левая фигура
    (листы раскладываются по-разному: ряд из 3–4, сетка 2×2)."""
    if cell:
        return cutout(img.crop((0, 0, cell[0], cell[1])))
    if key in FRONT_BOX:
        x0, y0, x1, y1 = FRONT_BOX[key]
        return cutout(img.crop((int(x0 * img.width), int(y0 * img.height), int(x1 * img.width), int(y1 * img.height))))
    fig = cutout(img)
    a = fig.getchannel("A").point(lambda v: 255 if v > 8 else 0)
    w, h = a.size
    rows = _runs([sum(a.crop((0, y, w, y + 1)).getdata()) for y in range(h)], max(3, h // 300))
    if rows:
        y0, y1 = rows[0]
        band = a.crop((0, y0, w, y1))
        cols = _runs([sum(band.crop((x, 0, x + 1, y1 - y0)).getdata()) for x in range(w)], max(3, w // 400))
        x0, x1 = cols[0] if cols else (0, w)
        fig = fig.crop((x0, y0, x1, y1))
    return cutout(fig)


def sprite(key):
    """Кадр idle (с оружием, если есть) вполоборота из упакованного листа; None — ещё не отрендерен."""
    for js in sorted(ROOT.glob(f"assets/cities/*/actors/combat/{key}.json")):
        layout = json.loads(js.read_text())
        for clip in ("idle_armed", "idle"):
            sheet = js.parent / f"{key}_{clip}.webp"
            if clip in layout and (sheet.exists() or sheet.with_suffix(".png").exists()):
                n, x, y, w, h = layout[clip]
                atlas = Image.open(sheet if sheet.exists() else sheet.with_suffix(".png"))
                row = 1 if atlas.height >= 2 * h else 0          # строка 1 — «вполоборота» (se)
                return atlas.crop((0, row * h, w, row * h + h))
    return None


def sheet_of(city, key, spec):
    for p in (ROOT / "art_source/cities" / city / f"{key}.png", ROOT / "art_source/bestiary15" / f"{key}.png",
              ART.glob(f"*/{spec.get('name', '-')}.png")):
        if isinstance(p, Path):
            if p.exists():
                return p
        else:
            got = next(iter(p), None)
            if got:
                return got
    views = ROOT / "art_source/3d" / city / key / "views" / "front.png"
    return views if views.exists() else None


def card(city, key, spec, pic=None):
    rig = (ROOT / "art_source/3d" / city / key / "rig.glb").exists() or \
        (spec.get("kind") == "enemy" and any(ROOT.glob(f"art_source/3d/*/{key}/rig.glb")))
    spr = sprite(key)
    por = ROOT / "assets/portraits" / city / f"{key}.png"
    src = sheet_of(city, key, spec)
    pics = []
    front = next((p for p in (ROOT / "art_source/3d" / city / key / "views/front.png",
                              ROOT / "art_source/3d/enemies" / key / "views/front.png") if p.exists()), None)
    if pic is not None:
        pics.append(("в полный рост", b64(pic, 420)))
    elif front:                                 # в полный рост — вид, по которому строилась модель
        pics.append(("в полный рост", b64(cutout(Image.open(front)), 420)))
    elif src:
        pics.append(("в полный рост", b64(front_of_sheet(Image.open(src)), 420)))
    still = ROOT / "art_source/3d/enemies" / key / "still_se.png"
    if spr is not None:
        pics.append(("в игре", b64(spr, 180)))
    elif spec.get("kind") == "enemy" and still.exists():     # движения ещё не отрендерены — кадр модели в игре
        pics.append(("в игре", b64(Image.open(still), 180)))
    w = spec.get("weapon")
    tags = [("модель", rig), ("спрайты", spr is not None)] + \
        ([] if spec.get("kind") == "enemy" else [("портрет", por.exists())])
    imgs = "".join(f'<figure><img src="{d}"><figcaption>{t}</figcaption></figure>' for t, d in pics) or \
        '<div class="none">нет картинки</div>'
    status = "".join(f'<span class="{"ok" if v else "no"}">{t}</span>' for t, v in tags)
    role = spec.get("role") or ("враг" if spec.get("kind") == "enemy" else "")
    if spec.get("boss"):
        role = "босс"
    if spec.get("also"):
        role += " · встречается также: " + spec["also"]
    return (f'<div class="card{" done" if spr is not None else ""}"><div class="pics">{imgs}</div>'
            f'<b>{html.escape(spec.get("name", key))}</b><small>{key}{" · " + html.escape(role) if role else ""}'
            f'{" · " + WEAPON_RU.get(w, w) if w else ""}</small>'
            f'<p>{html.escape(spec.get("look", ""))}</p><div class="tags">{status}</div></div>'), \
        rig, spr is not None


def main():
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "docs/previews/act1_cast.html"
    enemies = json.loads((ROOT / "data/enemies.json").read_text())
    sections, total, n_rig, n_spr = [], 0, 0, 0
    seen_enemies = set()
    # один человек в нескольких местах (Эймос дома, в плену, в келье) — одна модель → одна карточка
    first, also = {}, {}
    for city, title in CITIES:
        p = ROOT / "data/city_art" / f"{city}.json"
        if not p.exists():
            continue
        for k, v in json.loads(p.read_text())["cast"].items():
            if not isinstance(v, dict) or v.get("kind") == "enemy":
                continue
            rig = ROOT / "art_source/3d" / city / k / "rig.glb"
            ident = hashlib.md5(rig.read_bytes()).hexdigest() if rig.exists() else (city, k)
            if ident in first:
                if title not in also.setdefault(first[ident], []) and title != first[ident][2]:
                    also[first[ident]].append(title)
            else:
                first[ident] = (city, k, title)
    shown = set(first.values())
    for city, title in CITIES:
        p = ROOT / "data/city_art" / f"{city}.json"
        if not p.exists():
            continue
        cast = json.loads(p.read_text())["cast"]
        people = {k: dict(v, also=", ".join(also.get((city, k, title), [])) or None)
                  for k, v in cast.items() if isinstance(v, dict) and v.get("kind") != "enemy"
                  and (city, k, title) in shown}
        for group, items in ((title, people),):
            if not items:
                continue
            cards = []
            for k, s_ in items.items():
                c, r, sp = card(city, k, s_)
                cards.append(c)
                total, n_rig, n_spr = total + 1, n_rig + r, n_spr + sp
            sections.append(f'<h2>{group} <small>{len(items)}</small></h2><div class="grid">{"".join(cards)}</div>')
    # враги — по «Бестиарию по городам» (канон): каждый один раз, в первом городе, где встречается
    best = Path("~/Загрузки/Бестиарий по городам/Акт 1").expanduser()
    order = ["Пятнадцатая", "Бейкер", "Барстоу", "Зайзикс", "Нидлс"]
    where, foes = {}, {}
    for town in order:
        man = best / town / "manifest.json"
        if not man.exists():
            continue
        for e in json.loads(man.read_text()):
            where.setdefault(e["id"], []).append(town)
            foes.setdefault(town, [])
            if len(where[e["id"]]) == 1:
                foes[town].append(e)
    for town in order:
        cards = []
        for e in foes.get(town, []):
            k = e["id"]
            own = ROOT / "art_source/bestiary15" / f"{k}.png"       # принятая перерисовка — поверх листа художника
            src = next(iter((best / town).glob(f"* — {k}.png")), None) or \
                next(iter((best / town).glob(f"*/* — {k}.png")), None)          # «Резерв»
            try:
                pic = front_of_sheet(Image.open(own), key=e["id"]) if own.exists() else \
                    front_of_sheet(Image.open(src), e.get("cell")) if src else None
            except Exception:
                pic = None
            spec = {"name": e.get("name", k), "kind": "enemy", "boss": e.get("boss"),
                    "look": e.get("description", ""), "also": ", ".join(where[k][1:])}
            c, r, sp = card("enemies", k, spec, pic)
            cards.append(c)
            total, n_rig, n_spr = total + 1, n_rig + r, n_spr + sp
        if cards:
            sections.append(f'<h2>Враги: {town} <small>{len(cards)}</small></h2><div class="grid">{"".join(cards)}</div>')
    page = f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Акт I — все персонажи и враги</title>
<style>
body{{background:#1b1712;color:#e8dcc4;font:14px/1.35 system-ui,sans-serif;margin:24px}}
h1{{font-weight:600;margin:0 0 4px}} h2{{margin:32px 0 10px;border-bottom:1px solid #4a3f30;padding-bottom:4px}}
h2 small,.sum{{color:#a8987c;font-weight:400}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}}
.card{{background:#2a241c;border:1px solid #3c3326;border-radius:6px;padding:10px;opacity:.75}}
.card.done{{opacity:1;border-color:#6b5a3e}}
.pics{{display:flex;gap:6px;align-items:flex-end;min-height:300px;justify-content:center}}
figure{{margin:0;text-align:center}} figure img{{max-height:300px;max-width:100%;display:block}}
figcaption{{font-size:11px;color:#8c7d64}} .none{{color:#6c604c;align-self:center}}
b{{display:block;margin-top:6px}} small{{color:#a8987c}} p{{margin:4px 0;font-size:12px;color:#c9bca2}}
.tags span{{font-size:11px;padding:1px 6px;border-radius:8px;margin-right:4px}}
.ok{{background:#3d5a2e;color:#d9f0c8}} .no{{background:#4a2e26;color:#e8b9a8}}
@media print{{@page{{size:A4;margin:0}} html{{background:#1b1712}} body{{margin:0;padding:10mm;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.grid{{grid-template-columns:repeat(4,1fr)}} .card{{break-inside:avoid}} h2{{break-after:avoid}}}}
</style></head><body><h1>Акт I — все персонажи и враги</h1>
<div class="sum">всего {total} · с 3D-моделью {n_rig} · со спрайтами в игре {n_spr}. Яркие карточки — уже отрендерены.</div>
{"".join(sections)}</body></html>"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    if "--pdf" in sys.argv:                 # тот же файл в PDF (Chrome без окна) — скачать, открыть на телефоне
        import subprocess
        pdf = out.with_suffix(".pdf")
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={ROOT / '.scratch/chrome'}", f"--print-to-pdf={pdf}", out.resolve().as_uri()],
                       capture_output=True, timeout=300)
        print(pdf, pdf.stat().st_size // 1024, "КБ" if pdf.exists() else "не вышел")
    print(f"{out}: {total} персонажей, моделей {n_rig}, со спрайтами {n_spr}, {out.stat().st_size // 1024} КБ")


if __name__ == "__main__":
    main()
