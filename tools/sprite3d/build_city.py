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
import itertools
import os
import json
import shutil
import subprocess
import threading
import time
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
    "hit": (8, False, ["mx_hit", "hit_body", "hit"]),
    "hit_heavy": (12, False, ["mx_hit_heavy", "hit_head", "hit_heavy"]),
    "dodge": (10, False, ["dodge"]),
}
DEATHS = ["die", "die_head", "die_arm", "die_half", "die_half_burst", "die_riddled", "die_fire", "die_explosion",
          "die_laser", "die_plasma", "die_side_l", "die_side_r", "die_v1", "die_v2", "die_v3"]
DEATH_FRAMES = 26          # смерть ≈1.4 с (ключи + физика рук и головы)
FIDGET_FRAMES = {"scratch": 38, "hat": 31, "wipe": 47, "stretch": 44, "smoke": 51, "neck": 38,
                 "look": 54, "relax": 54, "wait": 54, "fold_arms": 54,
                 "akimbo": 55, "belly": 33, "apron": 53, "stir": 53, "taste": 53, "back": 53}
DEFAULT_FIDGETS = ["scratch", "stretch"]
BODY_FIDGETS = {"old": ["back"]}   # сутулым не дотянуться до затылка: рука шла над головой (06.12)
# Фоновые жители ("lite": true в cast): меньше кадров — набор втрое легче. Движок сам берёт "die", если нужной
# крит-смерти нет (creature_battle: death_action), так что бой у них тот же, только смертей меньше.
LITE_DEATHS = ("die", "die_head", "die_riddled", "die_explosion", "die_fire", "die_v1")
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
CONTACT = {"attack_ranged": .22, "slash": 2.05, "box": 1.45, "punch": .31, "slap": .35, "shove": .32, "cane": .34,
           "shoot_shotgun": .22, "shoot_burst": .22, "shoot_rifle": .45, "stab": .28, "overhead": .47, "throw": .36,
           "mx_rifle": .22, "mx_pistol": .30, "mx_shotgun": 1.84, "mx_shotgun_short": 1.84, "mx_throw": 2.3, "mx_punch": .40, "mx_stab": .93, "mx_overhead": .88,
           "mx_jab": .62, "mx_backhand": 1.08, "mx_sweep": 2.40, "mx_heavy": 3.30}

# Движения Mixamo (07.12, art_source/3d/_lib/mixamo/*.fbx — в git не идут, лицензия Adobe): имя → (файл, кусок).
# Кусок — как SPANS: с-по секунд ~вход,выход смешивания >стойка. Миг удара — в CONTACT (от начала файла).
# Тайминги сняты по кисти (скорость, вынос вперёд): удар кулаком 0.40, сверху 0.88, бросок — отпуск в 2.3 (подобрано по кадрам: по кисти выходило 1.85 — граната вылетала на замахе).
MIXAMO = {
    "mx_rifle": ("firing_rifle", "0-0.8~0.15,0.25>{stance}"),     # приклад в плечо, ровно держит — очереди
    # 08.12: Mixamo Gunplay с дробовиком: вскинул, выстрел 1.84 — ствол дошёл до цели (по углу дула в кадрах), передёрнул помпу (автор: «и перезарядку, и вскидку»)
    "mx_shotgun": ("shotgun_hip", "0.9-2.6^1.3~0.15,0.3>{stance}"),
    "mx_shotgun_short": ("shotgun_hip", "0.9-2.05~0.15,0.3>{stance}"),   # обрез двуствольный — без помпы
    "mx_pistol": ("gunplay3", "0-0.8~0.15,0.25>{stance}"),        # 08.12: рука с пистолетом вытянута на цель
    "mx_sweep": ("melee_combo", "1.6-2.5^1.2~0.15,0.35>{stance}"),  # 08.12: мах вбок — кувалда (сверху уходит за клетку)
    "mx_heavy": ("heavy_swing", "1.9-3.7^1.3~0.15,0.35>{stance}"),  # 08.12: двуручный удар сверху (Heavy Weapon Swing)
    "mx_throw": ("toss_grenade", "1.0-2.4~0.2,0.4>{stance}"),     # замах из-за спины и бросок
    "mx_punch": ("punching2", "0-1.0^1.4~0.1,0.25>{stance}"),    # 08.12: быстрее в 1.4 (было вяло)          # хук с выпадом
    "mx_stab": ("stabbing2", "0-1.2^1.4~0.1,0.3>{stance}"),  # тычок ножом; stabbing — левой рукой, (1) — зеркало, правой
    "mx_overhead": ("melee_downward", "0-1.4^1.4~0.15,0.3>{stance}"),  # замах из-за головы, удар вниз
    "mx_jab": ("punching", "0.2-1.1^1.4~0.1,0.25>{stance}"),       # прямой левой (вариант кулака)
    "mx_backhand": ("melee_backhand", "0.4-1.6^1.3~0.15,0.3>{stance}"),  # наотмашь (вариант мачете/багра)
    "mx_hit_side": ("hit_large_right", "0-1.0~0.05,0.35>{stance}"),   # попадание сбоку (вариант)
    "mx_zombie_walk": ("zombie_walk", ""),                            # дикие гули (ZOMBIE_WALK)
    "mx_hit": ("hit_headshot", "0-0.8~0.05,0.3>{stance}"),
    "mx_hit_heavy": ("hit_uppercut", "0-1.2~0.05,0.35>{stance}"),
    # простые смерти (без увечий): движок берёт одну из них случайно вместо обычной "die" (creature_battle.death)
    "die_v1": ("death_headshot", "0-2.2~0.2,0>{stance}"),
    "die_v2": ("death_backward", "0-2.4~0.2,0>{stance}"),
    "die_v3": ("death_back", "0-2.2~0.2,0>{stance}"),
}      # миг удара в клипе Tripo, с (движок отсчитывает попадание от начала куска)


def glb_clips(path):
    """Имена движений, которые лежат в файле: по имени файла (walk.glb, walk+idle.glb)."""
    return path.stem.split("+")


# Телосложение жителя ("body" в cast, решение автора 05.12): от него донор движений Tripo
# (_lib/donor/<body>/, кого нет — берут у худого мужчины Рида: donor/man) и удар без оружия.
BODIES = ("man", "heavy", "woman", "old", "child")
UNARMED = {"man": ["mx_punch", "punch", "box"], "heavy": ["shove", "punch"], "woman": ["slap", "shove"],     # первый — основной
           "old": ["cane"], "child": ["shove"]}
OLD_PROP = "cane"     # старик бьёт клюкой: она же у него в руке


# Чтобы враги не двигались одинаково (решение автора 08.12 «враги не похожи друг на друга»): у каждого
# персонажа свой постоянный вариант удара и попадания — по имени, без случайности между сборками.
# Первый в списке — основной (его берёт герой и все, кому так выпало).
VARIANTS = {"mx_punch": ["mx_punch", "mx_jab"], "mx_hit": ["mx_hit", "mx_hit_side"],
            "mx_overhead_blade": ["mx_overhead", "mx_backhand"]}
HERO_KEYS = {"reed"}
ZOMBIE_WALK = {"feral", "feral_conductor", "feral_marine"}    # дикие гули шаркают; бегун и мирные — обычно


def variant(name, key):
    """Вариант движения name для персонажа key (стабильно: crc32 имени)."""
    import zlib
    opts = VARIANTS.get(name)
    if not opts or key in HERO_KEYS:
        return opts[0] if opts else name
    return opts[zlib.crc32(f"{key}:{name}".encode()) % len(opts)]


def find_source(name, own, lib_files, body="man"):
    """Где взять движение name: (файл, клип) или None. Стойку (OWN_ONLY) — только у своего или у донора
    того же телосложения, кроме полных: стойка толстяка Мо худому не годится (руки разведены)."""
    if name in MIXAMO and (LIB / "mixamo" / f"{MIXAMO[name][0]}.fbx").exists():
        return LIB / "mixamo" / f"{MIXAMO[name][0]}.fbx", f"{name}@{MIXAMO[name][1]}"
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
# своя атака у каждого вида оружия (deaths.py, библиотека _lib/attacks.glb): дробовик — с плеча с отдачей и
# цевьём, автомат — очередью, винтовка — с прицеливанием; нож — колющий, кувалда — сверху двумя руками.
# Чего тут нет (пистолет, мачете, бутылка) — общий выстрел attack_ranged / взмах slash.
WEAPON_CLIPS = {
    # 07.12: очереди и огнемёт — Mixamo (держит у плеча); одиночные с отдачей — свои, пока нет клипа Mixamo
    # 08.12: дробовик/обрез — Mixamo (свой shoot_shotgun задирал ствол в небо, вспышка не поспевала)
    "attack_ranged": {"shotgun": "mx_shotgun", "sawedoff": "mx_shotgun_short", "smg": "mx_rifle",
                      "assault_rifle": "mx_rifle", "flamer": "mx_rifle", "lmg": "mx_rifle",
                      "hunting_rifle": "mx_rifle",       # 08.12: к плечу (свой shoot_rifle — будто от бедра)
                      "sniper": "mx_rifle",
                      # 08.12: пистолеты — gunplay3 (рука вытянута на цель), раньше общий attack_ranged
                      "pistol": "mx_pistol", "pistol10": "mx_pistol", "laser_pistol": "mx_pistol"},
    "attack_melee": {"knife": "mx_stab", "sharp_scrap": "mx_stab", "spear": "mx_stab", "sledge": "mx_heavy",
                     # 08.12: кувалда — двуручный Heavy Weapon Swing (mx_sweep — запасной мах вбок); багор — тоже двуручный сверху
                     "machete": "mx_overhead_blade", "boathook": "mx_heavy"},
}
ATTACKS = ["shoot_shotgun", "shoot_burst", "shoot_rifle", "stab", "overhead", "throw"]
RANGED = {"pistol", "pistol10", "laser_pistol", "smg", "assault_rifle", "hunting_rifle", "sniper", "shotgun",
          "sawedoff", "flamer", "lmg"}       # lmg — с 07.12: раньше пулемётчик бил пулемётом как дубиной
# 08.12: не-двуногие (beast_anim.py): эти клипы строятся процедурно на скелете Tripo
BEAST_CLIPS = {"idle": (0, True), "walk": (0, True), "run": (0, True), "attack_melee": (0, False), "hit": (0, False),
               "hit_heavy": (0, False), "dodge": (0, False), "die": (0, False), "die_v1": (0, False)}
BEAST_RIGS = ("quadruped", "hexapod", "aquatic", "avian", "others")
SIMPLE_CLIPS = {"idle", "walk", "run", "attack_melee", "hit", "hit_heavy", "dodge"}   # 08.12: все дерутся как все
SIMPLE_DEATHS = ("die",)   # не используется с 08.12: у всех взрослых полный набор смертей
CHILD_DEATHS = ("die", "die_v1", "die_v2", "die_v3")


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
    if spec.get("rig", "biped") != "biped":    # звери, насекомые, рыбы, роботы — beast_anim (процедурно)
        args = []
        for clip, (count, loop) in BEAST_CLIPS.items():
            fps = CLIP_FPS.get(clip, FPS)
            args += ["--clip", f"{clip}:auto@{fps:g}" + (":loop" if loop else ""), "--anim", f"{clip}=proc:{clip}"]
        return home, args, None, []
    own = home / "anim"
    lib = [(LIB / "deaths.glb", [d for d in DEATHS if not d.endswith("_burst")] +
            ["attack_melee", "attack_ranged", "hit", "hit_heavy", "dodge", "punch", "slap", "shove", "cane"]),
           (LIB / "fidgets.glb",
           ["fidget_" + f for f in FIDGET_FRAMES] + ["fidget_" + f + "_l" for f in FIDGET_FRAMES]),
           (LIB / "attacks.glb", ATTACKS),
           (LIB / "mannequin.glb", ["idle", "walk"])]
    args, missing = [], []
    tier = tier_of(key, spec)
    simple = tier == "simple"
    body = spec.get("body", "man")
    weapon = None if spec.get("unarmed") else spec.get("weapon")      # мирным тоже: в основном холодное
    ranged = weapon in RANGED
    cane = body == "old" and not weapon and not spec.get("unarmed")   # клюка всегда в руке, без боевой стойки
    hp = home / "hand_prop.json"
    drawn_cane = cane and hp.exists() and json.loads(hp.read_text()).get("kind") == "stick"   # нарисована художником
    lite = tier != "full"

    def add(clip, count, loop, sources):
        sources = [variant(x, key) for x in sources]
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
        if clip == "walk" and key in ZOMBIE_WALK:
            sources = ["mx_zombie_walk"] + sources
        if weapon in WEAPON_CLIPS.get(clip, {}):
            sources = [WEAPON_CLIPS[clip][weapon]] + sources
        if clip == "attack_melee" and not weapon:
            sources = (["cane"] if cane else UNARMED.get(body, ["punch"])) + sources   # без оружия — по телосложению (не рубит сверху)
        if (spec.get("unarmed") or simple and not ranged) and clip == "attack_ranged":
            continue
        if spec.get("unarmed") and clip.startswith("attack"):
            continue
        if simple and clip not in SIMPLE_CLIPS and not (ranged and clip == "attack_ranged"):
            continue
        add(clip, count, loop, sources)
    if weapon:
        add("idle_armed", 20, True, ["idle"])
        add("walk_armed", 32, True, ["walk"])
    for clip in DEATHS:
        # 08.12 (автор: «всех научить стрелять, драться и умирать»): все взрослые — все смерти, с критами;
        # дети — без критов и расчленения (решение 05.12), но падают по-настоящему (простые смерти Mixamo)
        if body == "child" and clip not in CHILD_DEATHS:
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
        if src.startswith("proc:"):               # звери (beast_anim): миг удара — от начала клипа
            import beast_anim_contact as BC
            if src[5:] in BC.CONTACT_S:
                contact[clip] = round(BC.CONTACT_S[src[5:]] * 1000)
            continue
        name, _, span = src.rpartition(":")[2].partition("@")
        if name in CONTACT:
            part = span.split("~")[0].split(">")[0]
            part, _, spd = part.partition("^")            # ускоренный кусок: миг удара раньше во столько же раз
            start = float(part.split("-")[0]) if part.split("-")[0] else 0
            contact[clip] = round((CONTACT[name] - start) / (float(spd) if spd else 1.0) * 1000)
    m = json.loads(meta.read_text())
    m["contact"] = contact
    meta.write_text(json.dumps(m))


def style_args(spec):
    """Походка по телосложению (style.py): старик, женщина, ребёнок; полный и мужчина — как у донора."""
    body = spec.get("body")
    return ["--style", body] if body in ("old", "woman", "child", "man") else []


def height3d(spec):
    return spec.get("height3d") or min(round(spec.get("height", 130) * .84), 120)


# Несколько видеокарт (сервер): SPRITE_GPUS="10de:1b81,10de:1f0b" — id карт (vendor:device из nvidia-smi).
# Процессы Blender раздаются по картам по кругу; карту выбирает Vulkan-загрузчик (VK_LOADER_DEVICE_SELECT),
# через OpenGL карту выбрать нельзя — все садятся на первую.
GPUS = [g for g in os.environ.get("SPRITE_GPUS", "").split(",") if g]
_gpu_next = itertools.count()
_gpu_of = threading.local()      # поток пула держится своей карты: процессы ровно по картам


def _gpu():
    if not hasattr(_gpu_of, "g"):
        _gpu_of.g = GPUS[next(_gpu_next) % len(GPUS)]
    return _gpu_of.g


def blender(script, *args, dry=False):
    cmd = [str(BLENDER), "-b", "-P", str(HERE / script), "--", *map(str, args)]
    env = None
    if os.environ.get("SPRITE_THREADS"):      # потоков на процесс: много процессов делят мало ядер
        cmd[1:1] = ["-t", os.environ["SPRITE_THREADS"]]
    if GPUS:
        cmd[1:1] = ["--gpu-backend", "vulkan"]
        env = dict(os.environ, VK_LOADER_DEVICE_SELECT=_gpu())
    if dry:
        print("   ", " ".join(cmd[:6]), "…", len(cmd), "арг.")
        return
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if os.environ.get("SPRITE_LOG"):        # замеры: строки TIMING из рендера + время процесса
        with open(os.environ["SPRITE_LOG"], "a") as f:
            tag = f"{script} gpu={env.get('VK_LOADER_DEVICE_SELECT', '-') if env else '-'}"
            for line in r.stdout.splitlines():
                if line.startswith("TIMING"):
                    f.write(f"{tag} {line}\n")
            f.write(f"{tag} WALL {time.time() - t0:.1f}\n")
    if r.returncode or "Traceback" in r.stdout + r.stderr:
        tail = "\n".join((r.stdout + r.stderr).splitlines()[-25:])
        raise SystemExit(f"{script} упал:\n{tail}")


# Сколько Blender'ов сразу. Один грузит ~1 ядро (картинку рисует видеокарта), так что несколько процессов
# на разных клипах заметно быстрее; больше 3–4 упирается во встроенную видеокарту ноутбука.
JOBS = int(os.environ.get("SPRITE_JOBS", 3))
CLIP_WEIGHT = {"die": 1.7, "fidget": 1.5, "walk": 1.2, "idle": 1.0, "run": .8}   # грубо: кадры × тяжесть


def only_anim(args, anim):
    """Аргументы для подготовки одного движения: без клипов, из движений — только anim."""
    out, i = [], 0
    while i < len(args):
        flag, val = args[i], args[i + 1]
        if flag == "--clip" or (flag == "--anim" and val.split("=")[0] != anim):
            i += 2
            continue
        out += [flag, val]
        i += 2
    return out


def render_parallel(base, args, names, out, jobs, dry, also=None):
    """Клипы names — в jobs процессов Blender, потом слить в out.
    1) подготовка: перенос каждого движения на скелет — отдельным процессом, параллельно, в кэш
       (render.py --setup-only; _cache/ рядом с моделью). Без этого каждый процесс сам переносил все
       движения: ~90 с из ~170 (замер 06.12, сервер).
    2) рисование: куски «клип × половина сторон», свободный процесс берёт следующий — все карты кончают
       вместе (раньше группы делились заранее, и одна карта стояла, пока другая дорисовывала)."""
    import concurrent.futures as cf
    anims = [args[i + 1].split("=")[0] for i in range(0, len(args), 2) if args[i] == "--anim"]
    dirs_i = base.index("--dirs") + 1 if "--dirs" in base else None
    dirs = base[dirs_i].split(",") if dirs_i else []
    halves = [dirs[:len(dirs) // 2], dirs[len(dirs) // 2:]] if len(dirs) >= 4 else [dirs]
    weight = {n: CLIP_WEIGHT.get(n.split("_")[0], .7) for n in names}
    units = [(n, h) for n in sorted(names, key=weight.get, reverse=True) for h in halves]   # тяжёлые — первыми
    parts = [Path(out).parent / f"{Path(out).name}_j{i}" for i in range(len(units))]

    def with_dirs(h):
        b = list(base)
        if dirs_i:
            b[dirs_i] = ",".join(h)
        return b
    calls = [("render.py", *with_dirs(h), "--out", parts[i], *only_clips(args, [n])) for i, (n, h) in enumerate(units)]
    # подготовка — одним процессом и в исходном порядке: перенос библиотечных движений зависит от того,
    # что загружено до них (06.12: по одному в пустом процессе удар/смерть/попадание выходили иначе)
    prep = [("render.py", *base, "--out", Path(out).parent / f"{Path(out).name}_prep0", *only_clips(args, []),
             "--setup-only")] if anims else []
    if dry:
        for c in prep + calls + ([also] if also else []):
            blender(*c, dry=True)
        return
    for d in parts:
        shutil.rmtree(d, ignore_errors=True)
    Path(out).mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(max(1, jobs)) as ex:
        late = [ex.submit(blender, *also)] if also else []
        for f in [ex.submit(blender, *c) for c in prep]:
            f.result()
        for f in [ex.submit(blender, *c) for c in calls] + late:
            f.result()
    for i in range(len(prep)):
        shutil.rmtree(Path(out).parent / f"{Path(out).name}_prep{i}", ignore_errors=True)
    meta = {}
    for d in parts:
        part = json.loads((d / "meta.json").read_text())
        for k, v in part.items():
            if k == "muzzle":                   # клип → сторона → кадры: стороны приходят из разных кусков
                for clip, by_dir in v.items():  # (08.12: .update по клипу затирал половину сторон)
                    meta.setdefault(k, {}).setdefault(clip, {}).update(by_dir)
            elif isinstance(v, dict):
                meta.setdefault(k, {}).update(v)
            else:
                meta.setdefault(k, v)
        for c in d.iterdir():
            if c.is_dir():
                for side in c.iterdir():       # клип/сторона — стороны клипа приходят из разных кусков
                    dst = Path(out) / c.name / side.name
                    shutil.rmtree(dst, ignore_errors=True)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(side), str(dst))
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


def prefetch(city, key, spec, stand_in=None):
    """Перенос движений актёра в кэш заранее (render.py --setup-only), пока карты рисуют предыдущего."""
    if spec.get("rig", "biped") != "biped":     # зверям переносить нечего — движения строятся на месте
        return
    home, args, weapon, _ = plan(city, key, spec)
    rig = Path(stand_in) if stand_in else home / "rig.glb"
    common = ["--model", rig, "--height", height3d(spec)] + style_args(spec)
    extra = ["--prop", LIB / "weapons" / f"{weapon}.glb"] if weapon else []
    blender("render.py", *common, "--gore", "--fps", FPS, *extra, "--out", home / "_prefetch",
            *only_clips(args, []), "--setup-only")
    shutil.rmtree(home / "_prefetch", ignore_errors=True)


def frames_dir(home, city, key):
    """Где лежат сырые кадры актёра. FRAMES_RAM=/dev/shm/... — в оперативке (диск сервера не забивается),
    в папке актёра остаётся ссылка _frames. Кадры, уже лежащие на диске (оставлены под --clips), — там же."""
    link = home / "_frames"
    cfg = ROOT / ".frames_ram"        # то же файлом — подхватит уже запущенная очередь (night.sh не трогать на ходу)
    ram = os.environ.get("FRAMES_RAM") or (cfg.read_text().strip() if cfg.exists() else "")
    if not ram:
        return link
    real = Path(ram) / city / key / "_frames"
    if link.is_symlink():
        real = Path(os.path.realpath(link))
    elif link.exists():
        return link
    else:
        link.symlink_to(real)
    real.parent.mkdir(parents=True, exist_ok=True)
    return real


def build(city, key, spec, dirs, dry, only_pack, stand_in=None, clips=None, jobs=JOBS, packer=None):
    """packer — пул, в котором упаковать (конвейер: пока пакуется этот, карты рисуют следующего)."""
    home, args, weapon, missing = plan(city, key, spec)
    rig = Path(stand_in) if stand_in else home / "rig.glb"
    frames = frames_dir(home, city, key) if not dry else home / "_frames"
    out = ROOT / "assets" / "cities" / city / "actors" / "combat"
    print(f"{key}: {len([a for a in args if a == '--clip'])} клипов, оружие {weapon or '—'}"
          + (f", нет движения: {', '.join(missing)}" if missing else ""))
    if clips and not only_pack:
        # перерисовать только эти клипы: во временную папку, потом подменить их в _frames (meta — слить)
        tmp = frames.parent / "_frames_part"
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
        t_r = time.time()
        if spec.get("rig", "biped") != "biped":   # зверь: без расчленения людей (gore3d/pieces знают только Mixamo)
            render_parallel(common + ["--dirs", dirs, "--fps", FPS], args, names, frames, jobs, dry)
        else:
            render_parallel(common + ["--dirs", dirs, "--gore", "--fps", FPS] + extra, args, names, frames, jobs, dry,
                            also=("pieces.py", *common, "--out", frames, "--actor", key, *extra))
        if os.environ.get("SPRITE_LOG") and not dry:
            with open(os.environ["SPRITE_LOG"], "a") as f:
                f.write(f"PHASE render_all {time.time() - t_r:.1f}\n")
    if dry:
        return
    return packer.submit(finish, frames, out, key, args) if packer else finish(frames, out, key, args)


def finish(frames, out, key, args):
    """Кадры → листы WebP в assets (pack.py) и ошмётки."""
    sys.path.insert(0, str(HERE))
    from pack import pack
    set_contact(frames / "meta.json", args)
    t0 = time.time()
    pack(frames, out, key)
    t1 = time.time()
    from PIL import Image
    for f in (f"{key}_parts", f"{key}_halves"):           # ошмётки — тоже WebP без потерь
        if not (frames / f"{f}.png").exists():             # зверь (beast_anim): ошмётков людей нет
            continue
        Image.open(frames / f"{f}.png").save(out / f"{f}.webp", "WEBP", lossless=True, method=6, quality=100,
                                             exact=True)
        (out / f"{f}.png").unlink(missing_ok=True)
    if os.environ.get("SPRITE_LOG"):
        with open(os.environ["SPRITE_LOG"], "a") as f:
            f.write(f"PHASE pack {t1 - t0:.1f} parts_webp {time.time() - t1:.1f}\n")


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
    ap.add_argument("--keep-going", action="store_true", help="упавшего актёра пропустить и собирать дальше")
    a = ap.parse_args()
    cfg_path = ROOT / "data" / "city_art" / f"{a.city}.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    ready = [k for k in cfg["cast"] if (ROOT / "art_source" / "3d" / a.city / k / "rig.glb").exists()
             and cfg["cast"][k].get("rig", "biped") in ("biped", *BEAST_RIGS)   # 08.12: звери — beast_anim
             or (a.stand_in and k in a.keys)]
    keys = a.keys or ready
    skip = [k for k in keys if k not in ready]
    if skip:
        print("нет rig.glb (сначала tripo_hero.py):", ", ".join(skip))
    done = []
    todo = [k for k in keys if k in ready]
    import concurrent.futures as cf
    pipe = len(todo) > 1 and not a.dry_run and not a.only_pack
    # конвейер: упаковка актёра (процессор) идёт, пока карты рисуют следующего; перенос движений
    # следующего актёра в кэш — тоже заранее. Картинка та же, на город ≈ −30 % времени (замер 06.12).
    packer = cf.ThreadPoolExecutor(1) if pipe else None
    fetcher = cf.ThreadPoolExecutor(1) if pipe else None
    pending, ahead, failed = [], None, []
    for i, k in enumerate(todo):
        if ahead:
            try:
                ahead.result()
            except (Exception, SystemExit) as e:
                print(f"предзагрузка не удалась: {str(e)[-300:]}", flush=True)
        if fetcher and i + 1 < len(todo) and not a.clips:
            n = todo[i + 1]
            ahead = fetcher.submit(prefetch, a.city, n, cfg["cast"][n], a.stand_in)
        try:
            f = build(a.city, k, cfg["cast"][k], DIRS8 if a.dirs == "8" else DIRS5, a.dry_run, a.only_pack,
                      a.stand_in, a.clips.split(",") if a.clips else None, a.jobs, packer)
        except (Exception, SystemExit) as e:      # ночная очередь: один упавший актёр не останавливает город
            if not a.keep_going:
                raise
            print(f"ОШИБКА {k}: {str(e)[-1500:]}", flush=True)
            failed.append(k)
            continue
        if f is not None:
            pending.append((k, f))
        done.append(k)
    for k, f in pending:
        try:
            f.result()
        except (Exception, SystemExit) as e:
            if not a.keep_going:
                raise
            print(f"ОШИБКА упаковки {k}: {str(e)[-1500:]}", flush=True)
            failed.append(k)
            done.remove(k)
    if failed:
        print("не собраны:", ", ".join(failed), flush=True)
    if done and not a.dry_run:
        for k in done:
            cfg["cast"][k]["format"] = "painted_clips"
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("готово:", ", ".join(done), "— удалите game_project/saves (кроме settings.json) перед проверкой")


if __name__ == "__main__":
    main()
