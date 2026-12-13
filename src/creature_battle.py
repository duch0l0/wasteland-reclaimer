"""Registered combat strips and anatomical pieces shared by both combat modes."""
import json
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path

import pygame

ASSETS = Path("assets/cities/fifteen/actors/combat")
ENEMIES = Path("assets/cities/enemies/actors/combat")


EXTRA_DIRS = {}   # актёр → папка вне assets (отладка: main.py --mannequin); ставить до первого load


@lru_cache(maxsize=256)
def combat_dir(actor):
    """Папка боевых клипов актёра: Пятнадцатая (исторически), иначе любой город, где лежит <actor>.json."""
    if actor in EXTRA_DIRS:
        return Path(EXTRA_DIRS[actor])
    if (ENEMIES / f"{actor}.json").exists():   # 3D-враги акта I (build_city enemies) важнее рисованных
        return ENEMIES
    if (ASSETS / f"{actor}.json").exists():
        return ASSETS
    for p in sorted(Path("assets/cities").glob(f"*/actors/combat/{actor}.json")):
        return p.parent
    return ASSETS
BLOOD = {"rat": (154,20,16), "ratman": (154,20,16), "mutant": (138,26,16), "fizruk": (138,26,16),
         "radroach": (168,184,58), "beetle": (168,184,58)}
WEAPON = {"ratman": (4,"копьё"), "mutant": (3,"лом")}
RED = (150, 18, 14)   # кровь людей из 3D-конвейера (tools/sprite3d) — у них нет своей строки в BLOOD


def blood(actor):
    return BLOOD.get(actor, RED)


PROPS_ONLY = {"bottle", "cane"}   # в руке, но не оружие-добыча (бутылка — не коктейль Молотова, клюка)


@lru_cache(maxsize=None)
def weapon_item(icon):
    """Модель оружия названа по "icon" предмета (data/items.json) — какой предмет выпадает с тела."""
    items = json.loads(Path("data/items.json").read_text(encoding="utf-8"))
    return next((k for k, v in items.items() if isinstance(v, dict) and v.get("cat") == "weapon"
                 and v.get("icon") == icon), None)
CONTACT_FRAME = 4
CONTACT_MS = CONTACT_FRAME * 55     # удар «доходит» через столько мс от начала замаха (при любой частоте кадров)


def contact_ms(ent):
    """Когда удар текущего клипа доходит до цели: у 3D-набора своё время в meta (поле contact), иначе общее."""
    return getattr(ent.anim.frames(), "contact_ms", CONTACT_MS)


@lru_cache(maxsize=12)
def atlas(path):
    # листы 3D-конвейера лежат в WebP без потерь (pack.py, на ~20% легче PNG); старые наборы — PNG
    webp = Path(path).with_suffix(".webp")
    return pygame.image.load(str(webp if webp.exists() else path)).convert_alpha()


# 08.12: ряды листов (одна сторона клипа) — в памяти по бюджету. Целый лист ~21 МБ, мирных клипов у Пятнадцатой
# на 5,4 ГБ: держать листы целиком нельзя, а вытеснять — значит распаковывать WebP заново (0,14 с) на ходу.
# Житель смотрит в 1–2 стороны — храним только нужные ряды, лист распаковывается один раз и режется на все ряды.
ROW_BUDGET = 1500 * 1024 * 1024
_rows = OrderedDict()            # (путь, высота ряда, ряд) → Surface ряда
_rows_bytes = 0


def atlas_row(path, h, row):
    global _rows_bytes
    key = (path, h, row)
    img = _rows.get(key)
    if img is not None:
        _rows.move_to_end(key)
        return img
    sheet = atlas(path)
    for r in range(sheet.get_height() // h):          # разом все ряды листа: распаковка одна
        k = (path, h, r)
        if k not in _rows:
            part = sheet.subsurface((0, r * h, sheet.get_width(), h)).copy()
            _rows[k] = part
            _rows_bytes += part.get_width() * h * 4
    atlas.cache_clear()       # лист целиком больше не нужен — его ряды уже в _rows
    while _rows_bytes > ROW_BUDGET and len(_rows) > 1:
        _, old = _rows.popitem(last=False)
        _rows_bytes -= old.get_width() * old.get_height() * 4
    return _rows.get(key) or sheet.subsurface((0, row * h, sheet.get_width(), h)).copy()


class Strip:
    def __init__(self, path, layout, direction):
        self.path = path
        self.count, self.x, self.y, self.width, self.height = layout
        self.row = direction

    def __len__(self):
        return self.count

    @lru_cache(maxsize=1024)
    def __getitem__(self, i):
        if not -self.count <= i < self.count:
            raise IndexError(i)
        img = pygame.Surface((179, 179), pygame.SRCALPHA)
        img.blit(atlas_row(self.path, self.height, self.row), (self.x,self.y),
                 ((i % self.count)*self.width,0,self.width,self.height))
        return img


MIRROR = {"left": "right", "sw": "se", "nw": "ne"}   # как tools/sprite3d/pack.py: левые — зеркало правых
FOOT = (89, 141)                                     # ступни в клетке 179 px (render.py)


def muzzle_of(info, action, d):
    """Дуло в кадрах клипа (render.py, meta "muzzle"): [(dx, dy, угол°)] — от ступней, px клетки; угол ствола
    на экране (0 — вправо, по часовой). Нет — None. Зеркальная сторона: x и угол отражаются."""
    by_dir = (info.get("muzzle") or {}).get(action) or {}
    pts, mirror = by_dir.get(d), False
    if pts is None and d in MIRROR:
        pts, mirror = by_dir.get(MIRROR[d]), True
    if not pts:
        return None
    out = []
    for p in pts:
        x, y, ang = p[0], p[1], (p[2] if len(p) > 2 else None)
        if mirror:
            x = 2 * FOOT[0] - x
            ang = None if ang is None else 180 - ang
        out.append((x - FOOT[0], y - FOOT[1], ang))
    return out


def load(frames, actor, directions):
    folder = combat_dir(actor)
    layout = json.loads((folder / f"{actor}.json").read_text())
    meta = folder / f"{actor}_meta.json"
    info = json.loads(meta.read_text()) if meta.exists() else {}
    stride = info.get("stride", {})
    contact = info.get("contact") or {}
    fps = info.get("fps") or {}      # 3D-набор: своя частота кадров у каждого клипа (дыхание реже, смерть чаще)
    if info.get("weapon"):      # оружие в руке (tools/sprite3d --prop): при смерти вылетает куском, строка 4
        item = weapon_item(info["weapon"]) if info["weapon"] not in PROPS_ONLY else None
        if item:
            WEAPON.setdefault(actor, (4, item))
    for i, d in enumerate(directions):
        for action, spec in layout.items():
            strip = Strip(folder / f"{actor}_{action}.png", spec, i)
            strip.actor = actor          # по нему бой узнаёт, чьи куски и смерти брать (actor_id)
            if fps.get(action):
                strip.frame_ms = round(1000 / fps[action])
            if contact.get(action):      # миг удара в клипе, мс от начала (у движений Tripo замах долгий)
                strip.contact_ms = contact[action]
            mz = muzzle_of(info, action, d)
            if mz:                       # дуло по кадрам: вспышка и снаряд — от ствола, по его направлению
                strip.muzzle = mz
            frames[f"{action}_{d}"] = strip
        for action, length in stride.items():   # длина цикла шага в пикселях мира (tools/sprite3d)
            if f"{action}_{d}" in frames:
                frames[f"{action}_{d}"].stride = length
        if f"attack_melee_{d}" in frames:
            frames[f"attack_{d}"] = frames[f"attack_melee_{d}"]
            # промах — тот же замах (у рисованных зверей бывает отдельный клип)
            frames.setdefault(f"miss_{d}", frames[f"attack_melee_{d}"])
        for base in ("head", "arm", "half"):   # разрыв в клочья: тот же клип (части нет), другие куски
            if f"die_{base}_{d}" in frames:
                frames.setdefault(f"die_{base}_burst_{d}", frames[f"die_{base}_{d}"])


def actor_id(ent):
    """Чьи боевые клипы у существа: рисованный зверь Пятнадцатой (по типу) или любой герой с набором
    painted_clips (житель, ставший врагом, — по актёру листа). None — старые спрайты без боевых клипов."""
    frames = ent.anim.frames_by_action
    if "miss_down" not in frames:
        return None
    key = getattr(ent, "type_id", None)
    if key in BLOOD:
        return key
    return getattr(frames.get("idle_down"), "actor", None)


def death(ent, variant, delay=0, source=None):
    """source — откуда пришёл смертельный удар (точка мира): куски и кровь летят конусом от него."""
    if not actor_id(ent):
        return
    ent.death_from = source
    action = "die_" + variant
    if not variant:      # обычная смерть: одна из простых, что есть в наборе (Mixamo, 07.12), — не все падают одинаково
        import random
        have = [a for a in PLAIN_DEATHS if a + "_" + ent.anim.direction in ent.anim.frames_by_action]
        action = random.choice(have) if have else "die"
    ent.death_action = action if action+"_"+ent.anim.direction in ent.anim.frames_by_action else "die"
    ent.death_delay = delay
    if not hasattr(ent, "death_push"):
        ent.death_push = (0,0)


PLAIN_DEATHS = ("die", "die_v1", "die_v2", "die_v3")     # tools/sprite3d/build_city.py MIXAMO


# Крит-смерти людей из 3D-конвейера (tools/sprite3d): часть тела отлетает целиком (клинок) или
# разрывается в клочья (дробовик, кувалда, крупный калибр); очередь — куски отлетают с каждой пулей.
BLADES = {"knife", "machete", "fire_axe", "boathook", "spear"}
SHRED = {"sawedoff", "shotgun", "combat_shotgun", "beauty", "sledge", "super_sledge", "power_fist",
         "revolver", "justice", "voice", "sniper", "gauss", "rifle"}


def shot_side(ent, attacker):
    """С какой стороны тела пришёл выстрел: "l"/"r" — бок, None — спереди или сзади.
    Направления — экранные, как у CreatureAnimator.face (на изокарте мир → экран через w2i)."""
    import math
    from .creature_motion import DIRECTIONS
    if attacker is None or getattr(ent.anim, "direction", None) not in DIRECTIONS:
        return None
    dx = attacker.rect.centerx - ent.rect.centerx
    dy = attacker.rect.centery - ent.rect.centery
    from .creature_motion import iso_of
    if iso_of(ent.anim):
        from .iso import w2i
        dx, dy = w2i(dx, dy)
    length = math.hypot(dx, dy)
    if not length:
        return None
    a = DIRECTIONS.index(ent.anim.direction) * math.pi / 4
    fx, fy = math.sin(a), math.cos(a)                  # куда смотрит
    cross = (fx * dy - fy * dx) / length                # <0 — стрелок слева от него
    if abs(cross) < math.sin(math.radians(40)):         # спереди/сзади — пол туловища
        return None
    return "l" if cross < 0 else "r"


def human_variant(weapon, part, prof, side=None):
    if weapon in BLADES:
        return {"head": "head", "eyes": "head", "arms": "arm", "torso": "half", "groin": "half"}.get(part, "")
    if prof.get("burst", 1) > 1 and weapon not in SHRED:
        return "riddled"                              # очередь из автоматического
    if part in ("head", "eyes"):
        return "head_burst" if prof.get("ranged") or weapon in SHRED else ""
    if weapon in SHRED:
        torso = f"side_{side}" if side else "half_burst"      # сбоку — вырвало бок, спереди — пол туловища
        return {"arms": "arm_burst", "torso": torso, "groin": "half_burst"}.get(part, "riddled")
    return ""                                         # пистолет в корпус, кулак — обычная смерть, кровь


def fatal_variant(ent, weapon, part, prof, critical, attacker=None):
    if not critical:
        return ""
    actor = actor_id(ent)
    if actor and actor not in BLOOD and not weapon.startswith(("laser", "plasma")) and not prof.get("fire"):
        return human_variant(weapon, part, prof, shot_side(ent, attacker))
    if weapon.startswith(("laser","plasma")):
        return weapon.split("_")[0]
    if prof.get("fire"):
        return "fire"
    if part in ("head","eyes"):
        return "head"
    if part=="arms" and (actor_id(ent) in WEAPON or "die_arm_down" in ent.anim.frames_by_action):
        return "arm"
    if actor_id(ent)=="radroach" and weapon in ("melee","sledge","super_sledge","power_fist"):
        return "squash"
    if prof.get("burst",1)>1 or prof.get("ranged"):
        return "riddled"
    return "half" if actor_id(ent) in ("radroach","beetle","ratman") else "head"


# Куски людей: (строка листа _parts, задержка мс от начала смерти, высота вылета доля роста, быстрые?)
# строки: 0 голова, 1 рука, 2 нога, 3 мясо, 4 оружие, 5 кость, 6 клочья, 7 предплечье; 8+ половина
SHREDS = [(6, 0, .86, True)] * 8 + [(5, 0, .86, True)] * 3 + [(3, 0, .86, True)] * 2
HUMAN_PIECES = {
    "die_head": [(0, 0, .86, False)],
    "die_head_burst": SHREDS,
    "die_arm": [(1, 0, .75, False)],
    "die_arm_burst": [(6, 0, .75, True)] * 6 + [(5, 0, .75, True)] * 2,
    "die_side_l": [(6, 0, .62, True)] * 8 + [(3, 0, .62, True)] * 4 + [(5, 0, .62, True)],
    "die_side_r": [(6, 0, .62, True)] * 8 + [(3, 0, .62, True)] * 4 + [(5, 0, .62, True)],
    "die_half_burst": [(6, 0, .6, True)] * 10 + [(3, 0, .6, True)] * 5 + [(5, 0, .6, True)] * 3 + [(1, 0, .6, True)],
    # очередь: с каждой пулей — клочья, на второй отлетает предплечье (в клипе оно пропадает там же)
    # (задержки — от вылета кусков, а он на 160 мс позже начала смерти; пули клипа: 0.08 0.17 0.26 0.35 0.45 с)
    "die_riddled": [(6, -80, .6, True), (6, 10, .55, True), (7, 10, .58, False), (6, 100, .65, True),
                    (3, 100, .6, True), (6, 190, .62, True), (5, 190, .6, True), (6, 290, .5, True)],
    "die_explosion": [(0, 0, .6, True), (1, 0, .6, True), (1, 0, .6, True), (2, 0, .5, True)]
                     + [(3, 0, .55, True)] * 3 + [(6, 0, .55, True)] * 6 + [(5, 0, .55, True)] * 2,
}
BURSTS = {"die_head_burst": .86, "die_arm_burst": .75, "die_half_burst": .6, "die_explosion": .55,
          "die_side_l": .62, "die_side_r": .62,
          # и при обычном отрыве — фонтан из раны (головы, руки, половины)
          "die_head": .86, "die_arm": .75, "die_half": .6}
# лужа под телом: радиус в пикселях мира (растекается ~2.5 с и остаётся); крит — больше
POOLS = {"die": 46, "die_head": 60, "die_arm": 56, "die_half": 66, "die_half_burst": 70, "die_head_burst": 62,
         "die_arm_burst": 58, "die_riddled": 62, "die_explosion": 66, "die_side_l": 66, "die_side_r": 66,
         "die_v1": 46, "die_v2": 46, "die_v3": 46}


def has_clip(actor, clip):
    """Есть ли у набора painted_clips свой клип (а не подмена другим)."""
    try:
        return clip in json.loads((combat_dir(actor) / f"{actor}.json").read_text())
    except (OSError, ValueError, TypeError):
        return False


def pieces(key, action, direction):
    """Номера кусков (звери Пятнадцатой) или кортежи (строка, задержка, высота, быстрые) для людей."""
    if key not in BLOOD:
        from .creature_motion import DIRECTIONS
        result = list(HUMAN_PIECES.get(action, []))
        if action == "die_half" and not has_clip(key, "die_half_burst"):
            # старые наборы: верхняя половина — картинкой поверх; в новых она падает в 3D прямо в клипе
            result.append((8 + DIRECTIONS.index(direction), 0, .6, False))
        if key in WEAPON:
            result.append((WEAPON[key][0], 0, .55, False))
        return result
    result=[]
    if action=="die_head":
        result.append(0)
        if key=="mutant":
            result.append(5)
    elif action=="die_arm":
        result.append(1)
    elif action=="die_half":
        from .creature_motion import DIRECTIONS
        result.append(8 + DIRECTIONS.index(direction))
    elif action=="die_explosion":
        if key in ("radroach","beetle"):
            result.extend((0,1,1,1,1,2,2,2,3,4))
        elif key=="mutant":
            result.extend((0,1,1,2,6,6,6,6))
        else:
            result.extend((0,1,1,2,3,3,3))
            if key=="ratman":
                result.append(5)
            if key=="rat":
                result.extend((4,4,4))
            if key not in BLOOD:          # человек из 3D: строка 5 — обломки костей
                result.extend((5,5))
    if key in WEAPON:
        result.append(WEAPON[key][0])
    return result


@lru_cache(maxsize=150)
def part_image(actor, piece, phase):
    if piece >= 8:
        return atlas(combat_dir(actor) / f"{actor}_halves.png").subsurface((phase*96,(piece-8)*96,96,96))
    return atlas(combat_dir(actor) / f"{actor}_parts.png").subsurface((phase*64,piece*64,64,64))
