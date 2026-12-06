"""Весь город — одной командой: 3D-модели со скелетом → клипы игры → в assets, формат painted_clips.

  python3 tools/sprite3d/build_city.py CITY [KEY …] [--dry-run] [--dirs 5|8] [--only-pack] [--stand-in GLB]

--stand-in GLB — репетиция: собрать KEY на чужой модели (манекен), пока rig.glb не куплен.

Кого собираем: актёры из data/city_art/CITY.json (cast), у которых есть art_source/3d/CITY/KEY/rig.glb
(сделано tools/sprite3d/tripo_hero.py). Настройки актёра в cast (все необязательные):
  "height": 130          — рост в пикселях кадра (уже есть у всех, под рисованные спрайты)
  "height3d": 120        — рост для рендера; по умолчанию height × 0.84, не больше 120: камера сверху
                           добавляет к росту толщину тела, а клетка 179 держит ≈140 px над ступнями
  "weapon": "pistol10"   — модель art_source/3d/_lib/weapons/<id>.glb, id = "icon" предмета в
                           data/items.json: в руке в бою, вылетает при смерти, падает в лут
  "fidgets": ["scratch", "hat", "wipe"] — свои движения на месте (fidgets.py) или купленные у Tripo
                           (anim/<имя>.glb актёра или донора); по умолчанию scratch и stretch
  "unarmed": true        — без оружия и без боевой стойки (дети, старики)
Откуда движение клипа (первое найденное):
  1) art_source/3d/CITY/KEY/anim/*.glb — купленное для этого актёра;
  2) art_source/3d/_lib/donor/*.glb     — купленное один раз у «донора» (переносится retarget.py);
  3) свои библиотеки: _lib/deaths.glb (смерти, бой), _lib/fidgets.glb, манекен (ходьба/стойка).
Итог: assets/cities/CITY/actors/combat/KEY{.json,_<клип>.webp,_parts.webp,_halves.webp,_meta.json};
в cast актёру ставится "format": "painted_clips". Время: ≈0.3 с кадр, ≈15 мин на актёра (8 направлений).
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BLENDER = Path("~/opt/blender-5.3.0-linux-x64/blender").expanduser()
LIB = ROOT / "art_source" / "3d" / "_lib"

# клип игры: (кадров, петля, откуда брать — имена движений по порядку предпочтения)
CLIPS = {
    "idle": (20, True, ["idle"]),
    "walk": (32, True, ["walk"]),
    "run": (20, True, ["run"]),
    "attack_melee": (16, False, ["slash", "box", "attack_melee"]),
    "attack_ranged": (12, False, ["shoot", "fire", "attack_ranged"]),
    "hit": (8, False, ["hit_body", "hit"]),
    "hit_heavy": (12, False, ["hit_head", "hit_heavy"]),
    "dodge": (10, False, ["dodge"]),
}
DEATHS = ["die", "die_head", "die_arm", "die_half", "die_half_burst", "die_riddled", "die_fire", "die_explosion",
          "die_laser", "die_plasma", "die_side_l", "die_side_r"]
DEATH_FRAMES = 26          # смерть ≈1.4 с (ключи + физика рук и головы)
FIDGET_FRAMES = {"scratch": 38, "hat": 31, "wipe": 47, "stretch": 44, "smoke": 51, "neck": 38,
                 "look": 54, "relax": 54, "wait": 54, "fold_arms": 54,
                 "akimbo": 55, "belly": 33, "apron": 53, "stir": 53, "taste": 53, "back": 53}
DEFAULT_FIDGETS = ["scratch", "stretch"]
BODY_FIDGETS = {"old": ["back"]}   # сутулым не дотянуться до затылка: рука шла над головой (06.12)
# Фоновые жители ("lite": true в cast): меньше кадров — набор втрое легче. Движок сам берёт "die", если нужной
# крит-смерти нет (creature_battle: death_action), так что бой у них тот же, только смертей меньше.
LITE_DEATHS = ("die", "die_head", "die_riddled", "die_explosion", "die_fire")
LITE_FPS = {"death": 20, "fast": 24}      # смерти и быстрые клипы реже (вместо 30 к/с)
LITE_FIDGETS = 1                          # одно движение на месте вместо 2–4
FPS = 30                   # частота кадров набора: число кадров клипа = длина движения × FPS (render.py)
# медленное — реже (вес набора: 136 героев × 8 направлений), быстрое (смерть, удар, бег) — 30 к/с
CLIP_FPS = {"idle": 12, "idle_armed": 12, "walk": 24, "walk_armed": 24}
FIDGET_FPS = 20
DIRS8 = "down,se,right,ne,up,nw,left,sw"
DIRS5 = "down,se,right,ne,up"          # левые — зеркалом (оружие перейдёт в левую руку)


# Что из купленного у Tripo годится (проверено на Мо 04.12): ходьба, бег, удар (только замах).
# Стойка у Tripo — сгорбленная «отдышка» 15 с, выстрел — с колена из винтовки, попадания длинные и кончаются
# в согнутой позе: эти клипы берём из своих библиотек (deaths.glb, манекен).
TRIPO_OK = {"walk", "run", "slash", "box"}
# своя стойка Tripo (купленная этому герою) лучше манекенной: у донора-толстяка Мо руки разведены, и
# перенос отдавал их худому Риду (05.12). Только из своей папки anim, не от донора.
OWN_ONLY = {"idle"}
# кусок клипа Tripo в секундах: замах и удар; ~вход,выход — сколько секунд плавно смешивать со стойкой
# (у Tripo удар начинается и кончается в глубоком приседе, а в игре до и после — наша стойка)
SPANS = {"slash": "1.0-2.3~0.25,0.6>{stance}",
         "idle": "0-3.5~0,0.6>idle",   # стойка Tripo 15 с: первые 3.5 с, конец сводится к началу — петля
         "box": "0.8-1.9~0.25,0.5>{stance}"}  # боксёрская связка: стойка → выпад прямым → назад
CONTACT = {"slash": 2.05, "box": 1.45, "punch": .31, "slap": .35, "shove": .32, "cane": .34}      # миг удара в клипе Tripo, с (движок отсчитывает попадание от начала куска)


def glb_clips(path):
    """Имена движений, которые лежат в файле: по имени файла (walk.glb, walk+idle.glb)."""
    return path.stem.split("+")


# Телосложение жителя ("body" в cast, решение автора 05.12): от него донор движений Tripo
# (_lib/donor/<body>/, кого нет — берут у худого мужчины Рида: donor/man) и удар без оружия.
BODIES = ("man", "heavy", "woman", "old", "child")
UNARMED = {"man": ["punch", "box"], "heavy": ["shove", "punch"], "woman": ["slap", "shove"],     # первый — основной
           "old": ["cane"], "child": ["shove"]}
OLD_PROP = "cane"     # старик бьёт клюкой: она же у него в руке


def find_source(name, own, lib_files, body="man"):
    """Где взять движение name: (файл, клип) или None. Стойку (OWN_ONLY) — только у своего или у донора
    того же телосложения, кроме полных: стойка толстяка Мо худому не годится (руки разведены)."""
    donors = [LIB / "donor" / b for b in dict.fromkeys((body, "man"))]
    for folder in (own, *donors):
        if folder.is_dir() and (name in TRIPO_OK or name in OWN_ONLY and folder in (own, donors[0])):
            for g in sorted(folder.glob("*.glb")):
                if name in glb_clips(g):
                    return g, name + (f"@{SPANS[name]}" if name in SPANS else "")
    for g, names in lib_files:
        if name in names:      # смерти библиотеки начинаются с позы манекена — вход из своей стойки героя
            return g, name + ("@~0.25,0>{stance}" if name.startswith("die") else "")
    return None


# Уровни детальности (решение автора 05.12): полный — Рид, спутники, враги, боссы; боевой — жители, которые
# дерутся (стража, громилы, культисты: роли из src/game/crime.py ROLES); простой — остальные жители: обычное
# попадание и одно падение (движок сам подставляет "die" вместо крит-смерти и "hit" вместо "hit_heavy").
FIGHTER_ROLES = {"guard", "elite", "brawler", "cultist"}
COMPANIONS = {"blondie", "loner", "hugo_lee", "cobbs", "cooper", "dog", "dex"}   # src/companion.py, merc.py
SIMPLE_CLIPS = {"idle", "walk", "run", "attack_melee", "hit"}
SIMPLE_DEATHS = ("die",)


def crime_roles():
    import ast
    tree = ast.parse((ROOT / "src" / "game" / "crime.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "ROLES" for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def tier_of(key, spec):
    """full / fighter / simple. Явное "tier" в cast главнее; старое "lite": true — это fighter.
    Дети всегда simple: дерутся как все жители, но без критов и расчленения (решение автора 05.12)."""
    if spec.get("body") == "child":
        return "simple"
    if spec.get("tier"):
        return spec["tier"]
    if spec.get("kind") in ("enemy", "boss", "hero") or key in COMPANIONS:
        return "full"
    if spec.get("lite") or crime_roles().get(key) in FIGHTER_ROLES:
        return "fighter"
    return "simple"


def plan(city, key, spec):
    home = ROOT / "art_source" / "3d" / city / key
    own = home / "anim"
    lib = [(LIB / "deaths.glb", [d for d in DEATHS if not d.endswith("_burst")] +
            ["attack_melee", "attack_ranged", "hit", "hit_heavy", "dodge", "punch", "slap", "shove", "cane"]),
           (LIB / "fidgets.glb",
           ["fidget_" + f for f in FIDGET_FRAMES] + ["fidget_" + f + "_l" for f in FIDGET_FRAMES]),
           (LIB / "mannequin.glb", ["idle", "walk"])]
    args, missing = [], []
    tier = tier_of(key, spec)
    simple = tier == "simple"
    body = spec.get("body", "man")
    weapon = None if (spec.get("unarmed") or simple) else spec.get("weapon")
    cane = body == "old" and not weapon and not spec.get("unarmed")   # клюка всегда в руке, без боевой стойки
    hp = home / "hand_prop.json"
    drawn_cane = cane and hp.exists() and json.loads(hp.read_text()).get("kind") == "stick"   # нарисована художником
    lite = tier != "full"

    def add(clip, count, loop, sources):
        for s in sources:
            src = find_source(s, own, lib, body)
            if src:
                fps = CLIP_FPS.get(clip, FIDGET_FPS if clip.startswith("fidget_") else FPS)
                if lite and fps == FPS:
                    fps = LITE_FPS["death" if clip.startswith("die") else "fast"]
                stance = "idle_armed" if weapon else "idle"
                args.extend(["--clip", f"{clip}:auto@{fps:g}" + (":loop" if loop else ""),
                             "--anim", f"{clip}={src[0]}:{src[1].format(stance=stance)}"])
                return True
        missing.append(clip)
        return False

    for clip, (count, loop, sources) in CLIPS.items():
        if clip == "attack_melee" and not weapon:
            sources = (["cane"] if cane else UNARMED.get(body, ["punch"])) + sources   # без оружия — по телосложению (не рубит сверху)
        if (spec.get("unarmed") or simple) and clip == "attack_ranged":
            continue
        if spec.get("unarmed") and clip.startswith("attack"):
            continue
        if simple and clip not in SIMPLE_CLIPS:
            continue
        add(clip, count, loop, sources)
    if weapon:
        add("idle_armed", 20, True, ["idle"])
        add("walk_armed", 32, True, ["walk"])
    for clip in DEATHS:
        if lite and clip not in LITE_DEATHS or simple and clip not in SIMPLE_DEATHS:
            continue
        add(clip, DEATH_FRAMES, False, [clip, clip.replace("_burst", "")])
    for f in spec.get("fidgets", BODY_FIDGETS.get(body, DEFAULT_FIDGETS))[:LITE_FIDGETS if lite else None]:
        busy = cane or (hp.exists() and json.loads(hp.read_text()).get("hand", "").endswith("RightHand"))
        add("fidget_" + f, FIDGET_FRAMES.get(f, 54), False,      # правая занята предметом — чешется левой
            (["fidget_" + f + "_l"] if busy else []) + ["fidget_" + f, f])
    if cane and not drawn_cane:   # в руке во всех клипах (--prop-clips *), но в лут не падает: в items.json клюки нет
        weapon, args = OLD_PROP, args + ["--prop-clips", "*"]
    return home, args, weapon, missing


def set_contact(meta, args):
    """В meta набора — миг удара каждого клипа, взятого из Tripo (CONTACT), мс от начала куска SPANS."""
    if not meta.exists():
        return
    contact = {}
    for a in args:
        clip, _, src = str(a).partition("=")
        name, _, span = src.rpartition(":")[2].partition("@")
        if name in CONTACT:
            start = float(span.split("-")[0]) if span else 0
            contact[clip] = round((CONTACT[name] - start) * 1000)
    m = json.loads(meta.read_text())
    m["contact"] = contact
    meta.write_text(json.dumps(m))


def style_args(spec):
    """Походка по телосложению (style.py): старик, женщина, ребёнок; полный и мужчина — как у донора."""
    body = spec.get("body")
    return ["--style", body] if body in ("old", "woman", "child", "man") else []


def height3d(spec):
    return spec.get("height3d") or min(round(spec.get("height", 130) * .84), 120)


def blender(script, *args, dry=False):
    cmd = [str(BLENDER), "-b", "-P", str(HERE / script), "--", *map(str, args)]
    if dry:
        print("   ", " ".join(cmd[:6]), "…", len(cmd), "арг.")
        return
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode or "Traceback" in r.stdout + r.stderr:
        tail = "\n".join((r.stdout + r.stderr).splitlines()[-25:])
        raise SystemExit(f"{script} упал:\n{tail}")


# Сколько Blender'ов сразу. Один грузит ~1 ядро (картинку рисует видеокарта), так что несколько процессов
# на разных клипах заметно быстрее; больше 3–4 упирается во встроенную видеокарту ноутбука.
JOBS = 3
CLIP_WEIGHT = {"die": 1.7, "fidget": 1.5, "walk": 1.2, "idle": 1.0, "run": .8}   # грубо: кадры × тяжесть


def render_parallel(base, args, names, out, jobs, dry, also=None):
    """Клипы names — в jobs процессов Blender (у каждого все движения, свои клипы), потом слить в out."""
    import concurrent.futures as cf
    weight = {n: CLIP_WEIGHT.get(n.split("_")[0], .7) for n in names}
    groups = [[] for _ in range(max(1, min(jobs, len(names))))]
    load = [0.0] * len(groups)
    for n in sorted(names, key=weight.get, reverse=True):      # тяжёлые — первыми, в самую лёгкую группу
        i = load.index(min(load))
        groups[i].append(n)
        load[i] += weight[n]
    parts = [Path(out).parent / f"{Path(out).name}_j{i}" for i in range(len(groups))]
    calls = [("render.py", *base, "--out", parts[i], *only_clips(args, g)) for i, g in enumerate(groups)]
    if also:
        calls.append(also)
    if dry:
        for c in calls:
            blender(*c, dry=True)
        return
    for d in parts:
        shutil.rmtree(d, ignore_errors=True)
    Path(out).mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(len(calls)) as ex:
        for f in [ex.submit(blender, *c) for c in calls]:
            f.result()
    meta = {}
    for d in parts:
        part = json.loads((d / "meta.json").read_text())
        for k, v in part.items():
            if isinstance(v, dict):
                meta.setdefault(k, {}).update(v)
            else:
                meta.setdefault(k, v)
        for c in d.iterdir():
            if c.is_dir():
                shutil.rmtree(Path(out) / c.name, ignore_errors=True)
                shutil.move(str(c), str(Path(out) / c.name))
        shutil.rmtree(d)
    (Path(out) / "meta.json").write_text(json.dumps(meta))


def only_clips(args, clips):
    """Оставить в аргументах рендера только эти клипы (пары --clip/--anim)."""
    out, i = [], 0
    while i < len(args):
        flag, val = args[i], args[i + 1]
        name = val.split(":")[0] if flag == "--clip" else val.split("=")[0]
        # движения грузим все: без своих движений Tripo перенос библиотечных (выстрел, смерти) на скелет
        # выходит повёрнутым (05.12: выстрел Мо, собранный один, смотрел на ~30° вбок) — рисуются только clips
        keep = name in clips or flag == "--anim"
        if keep or flag not in ("--clip", "--anim"):
            out += [flag, val]
        i += 2
    return out


def build(city, key, spec, dirs, dry, only_pack, stand_in=None, clips=None, jobs=JOBS):
    home, args, weapon, missing = plan(city, key, spec)
    rig = Path(stand_in) if stand_in else home / "rig.glb"
    frames = home / "_frames"
    out = ROOT / "assets" / "cities" / city / "actors" / "combat"
    print(f"{key}: {len([a for a in args if a == '--clip'])} клипов, оружие {weapon or '—'}"
          + (f", нет движения: {', '.join(missing)}" if missing else ""))
    if clips and not only_pack:
        # перерисовать только эти клипы: во временную папку, потом подменить их в _frames (meta — слить)
        tmp = home / "_frames_part"
        if tmp.exists():
            shutil.rmtree(tmp)
        common = ["--model", rig, "--height", height3d(spec)] + style_args(spec)
        extra = ["--prop", LIB / "weapons" / f"{weapon}.glb"] if weapon else []
        render_parallel(common + ["--dirs", dirs, "--gore", "--fps", FPS] + extra, args, clips, tmp, jobs, dry)
        if dry:
            return
        meta, part = json.loads((frames / "meta.json").read_text()), json.loads((tmp / "meta.json").read_text())
        for c in clips:
            if (tmp / c).is_dir():
                shutil.rmtree(frames / c, ignore_errors=True)
                shutil.move(str(tmp / c), str(frames / c))
        for k, v in part.items():
            if isinstance(v, dict) and isinstance(meta.get(k), dict):
                meta[k].update(v)
        (frames / "meta.json").write_text(json.dumps(meta))
        shutil.rmtree(tmp)
    elif not only_pack:
        if frames.exists() and not dry:
            shutil.rmtree(frames)
        common = ["--model", rig, "--height", height3d(spec)] + style_args(spec)
        extra = ["--prop", LIB / "weapons" / f"{weapon}.glb"] if weapon else []
        names = [args[i + 1].split(":")[0] for i in range(0, len(args), 2) if args[i] == "--clip"]
        render_parallel(common + ["--dirs", dirs, "--gore", "--fps", FPS] + extra, args, names, frames, jobs, dry,
                        also=("pieces.py", *common, "--out", frames, "--actor", key, *extra))
    if dry:
        return
    sys.path.insert(0, str(HERE))
    from pack import pack
    set_contact(frames / "meta.json", args)
    pack(frames, out, key)
    from PIL import Image
    for f in (f"{key}_parts", f"{key}_halves"):           # ошмётки — тоже WebP без потерь
        Image.open(frames / f"{f}.png").save(out / f"{f}.webp", "WEBP", lossless=True, method=6, quality=100,
                                             exact=True)
        (out / f"{f}.png").unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("city")
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dirs", choices=("5", "8"), default="8")
    ap.add_argument("--only-pack", action="store_true", help="кадры уже отрендерены — только упаковать")
    ap.add_argument("--clips", help="перерисовать только эти клипы (через запятую), остальные кадры оставить")
    ap.add_argument("--stand-in", help="модель-заместитель вместо rig.glb (репетиция)")
    ap.add_argument("--jobs", type=int, default=JOBS, help="сколько Blender'ов сразу")
    a = ap.parse_args()
    cfg_path = ROOT / "data" / "city_art" / f"{a.city}.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    ready = [k for k in cfg["cast"] if (ROOT / "art_source" / "3d" / a.city / k / "rig.glb").exists()
             or (a.stand_in and k in a.keys)]
    keys = a.keys or ready
    skip = [k for k in keys if k not in ready]
    if skip:
        print("нет rig.glb (сначала tripo_hero.py):", ", ".join(skip))
    done = []
    for k in keys:
        if k in ready:
            build(a.city, k, cfg["cast"][k], DIRS8 if a.dirs == "8" else DIRS5, a.dry_run, a.only_pack,
                  a.stand_in, a.clips.split(",") if a.clips else None, a.jobs)
            done.append(k)
    if done and not a.dry_run:
        for k in done:
            cfg["cast"][k]["format"] = "painted_clips"
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("готово:", ", ".join(done), "— удалите game_project/saves (кроме settings.json) перед проверкой")


if __name__ == "__main__":
    main()
