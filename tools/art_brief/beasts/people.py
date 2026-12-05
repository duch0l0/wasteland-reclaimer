"""Люди мира для файла «Враги, НПС и фракции»: базовые тела, слои, сюжетные герои и жители со спрайтами."""
import collections
import importlib
import json
import os
import re

from .arms import W

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

BASES = {  # sh → (название, что важно)
    "adult": ("Взрослый", "основа большинства жителей; рост 130–145 px как у Рида"),
    "old": ("Старик / старуха", "сутулость, медленная ходьба, трость или руки за спиной"),
    "scav": ("Мусорщик / бродяга", "худой, сгорбленный, мешок за спиной, обмотки"),
    "kid": ("Ребёнок", "рост 85–95 px, быстрые движения, бег вприпрыжку"),
    "ghoul": ("Гуль", "кожа как пергамент, рваные губы, шаркающий шаг"),
    "ghoulkid": ("Ребёнок-гуль", "рост 80–90 px, покачивается"),
    "pilgrim": ("Паломник / послушник", "балахон, руки сложены, плавный шаг"),
    "nurse": ("Медик", "халат или фартук, аккуратная осанка"),
    "small": ("Маленький взрослый", "невысокий, юркий"),
    "mutant": ("Мутант — особое тело", "свой скелет: панцирь, рога, лишние конечности — рисуется отдельно"),
    "big": ("Сверхмутант / великан", "в два роста, свой скелет"),
    "robot": ("Робот", "свой корпус, без слоёв одежды"),
}
SEX = {"m": "муж.", "f": "жен."}

ROLE_W = [  # начало имени → оружие, если житель вступает в бой
    (("шериф",), "revolver"), (("помощник шерифа", "помощница шерифа", "помощник", "помощница"), "pistol10"),
    (("охранник", "охрана", "стражник", "страж", "караульный", "часовой", "дозорный", "стрелок", "охотник",
      "охотница", "постовой", "ополченец"), "rifle"),
    (("наёмник", "наемник"), "assault"), (("ковбой",), "revolver"), (("вышибала", "задира", "боксёр"), None),
]
ROLE_P = [
    (("торгов", "лоточ", "лавоч", "барыга"), "лоток или весы, фартук с карманами"),
    (("повар", "кух"), "половник, фартук"), (("прач",), "корзина белья, закатанные рукава"),
    (("механ", "кузнец", "техник"), "гаечный ключ, комбинезон в мазуте"),
    (("врач", "док", "медсестр", "санитар", "фельдшер"), "саквояж или стетоскоп"),
    (("бармен", "барменша", "трактир", "хозяйка салуна", "подавальщ", "официант"), "полотенце, поднос или кружка"),
    (("старател", "шахтёр", "шахтер"), "кирка (реквизит), фонарь"), (("фермер", "огородни", "пастух"), "мотыга или вёдра"),
    (("рыбак", "лодоч", "паромщ"), "удочка или весло"), (("учител",), "книга, мел"),
    (("пьяниц", "выпивох"), "бутылка"), (("певиц", "музыкант"), "гитара или микрофонная стойка"),
    (("гробов", "могиль"), "лопата"), (("носильщ",), "чемодан"), (("горнич", "уборщ"), "ведро, тряпка"),
    (("крупье", "дилер", "игрок", "картёжн"), "колода или фишки"),
    (("девочк", "мальчи", "сирот", "мальчишк"), "игрушка или рогатка"), (("бегунок", "почтал", "гонец"), "сумка через плечо"),
    (("беженк", "беглян", "бродяг"), "узелок, стоптанная обувь"), (("послушн", "брат", "сестра"), "балахон, чётки"),
]


def _role(name):
    low = name.lower()
    w = None
    for keys, wid in ROLE_W:
        if low.startswith(keys):
            w = wid if wid else "fists"
            break
    prop = next((p for keys, p in ROLE_P if any(k in low.split()[0] for k in keys)), "деталь по биографии")
    return w, prop


def _first(t, n=170):
    if isinstance(t, list):
        t = " ".join(t)
    t = str(t).strip("[]'\" ")
    m = re.split(r"(?<=[.!?])\s", t)
    s = m[0] if m else t
    return (s[:n] + "…") if len(s) > n else s


WEAP_RE = [(r"револьвер", "revolver"), (r"10-мм|армейский пистолет|пистолет", "pistol10"), (r"обрез", "sawedoff"),
           (r"боевой дробовик", "combat_shotgun"), (r"дробовик", "shotgun"), (r"снайперск", "sniper"),
           (r"винтовк", "rifle"), (r"автомат\b", "assault"), (r"плазм", "plasma"), (r"мачете", "machete"),
           (r"\bнож(?!к)", "knife"), (r"топор", "fire_axe"), (r"кувалд", "sledge"), (r"\bкопь", "spear")]


def hero_sprites(name, rows):
    text = " ".join(v for _, v in rows).lower()
    w, _ = _role(name)
    if w == "fists":
        w = None
    w = w or next((wid for rx, wid in WEAP_RE if re.search(rx, text)), None)
    look = " ".join(v for l, v in rows if l.startswith(("Внешность", "Как выгляд", "Облик")))
    low = (name + " " + look).lower()
    base = ("robot" if re.search(r"робот|протектрон|\bии\b", low) else
            "big" if re.search(r"сверхмутант|в два роста|великан", low) else
            "ghoul" if "гуль" in low else
            "mutant" if re.search(r"панцир|мутант|рога\b|рогами", low) else
            "kid" if re.search(r"мальчи|девоч|ребён|сирот|лет (восьми|десят|девят|семи|шести|двенадцат|одиннадцат)|"
                               r"(восемь|десять|девять|семь|шесть|двенадцать) лет", low)
            else "old" if re.search(r"старик|старух|седой|под семьдесят|шестьдесят|семьдесят", low) else "adult")
    out = (f"База «{BASES[base][0]}» + слои одежды, головы и реквизита по «Внешности». Анимации: покой, ходьба, "
           f"разговор с жестом из «Жест / привычка», особая поза.")
    if w:
        out += (f" **Бой:** {W[w][0]} — общий слой «{W[w][1]}»; удар/выстрел, урон, промах, смерть, крит-смерти "
                f"набора «Человек». Оружие выпадает лутом.")
    else:
        out += " В бой не вступает — при нападении убегает или дерётся кулаками."
    return out


CITY_MODULES = [("Пятнадцатая", None), ("Бейкер", "baker"), ("Барстоу", "barstow"), ("Зайзикс", "zzyzx"), ("Нидлс", "needles"),
                ("Узел", "hub"), ("Хламтаун", "junktown"), ("Мертвоград", "necropolis"), ("Назар", "aradesh"),
                ("Костница", "boneyard"), ("Примм", "primm"), ("Гудспрингс", "goodsprings"),
                ("Убежище 36", "vault22"), ("Ниптон", "nipton"), ("Сёрчлайт", "searchlight"),
                ("Руины Вегаса", "vegas"), ("«Тритон-7»", "poseidon"), ("Марипоза", "mariposa"),
                ("Каталина", "catalina")]

CITY_LOCS = {
    "Пятнадцатая": ["ruins", "fifteen_school"], "Бейкер": ["baker", "baker_outskirts"],
    "Зайзикс": ["zzyzx", "zzyzx_hotel", "zzyzx_bath"],
    "Нидлс": ["needles", "needles_saloon", "needles_shop", "needles_depot"],
    "Узел": ["hub", "hub_old", "hub_falcon", "hub_water"],
    "Хламтаун": ["junktown", "junktown_dump", "junktown_casino", "junktown_skum", "junktown_store", "junktown_hall",
                  "junktown_clinic"],
    "Мертвоград": ["necropolis", "necropolis_hall"], "Назар": ["aradesh", "aradesh_hall"],
    "Костница": ["boneyard", "boneyard_adytum"], "Примм": ["primm", "primm_vikki", "primm_bison"],
    "Гудспрингс": ["goodsprings", "goodsprings_saloon"], "Ниптон": ["nipton", "nipton_hall"],
    "Сёрчлайт": ["searchlight", "fort_searchlight", "searchlight_firehouse"],
    "Руины Вегаса": ["vegas_strip", "vegas_boots", "vegas_snakes", "vegas_palms", "vegas_den", "vegas_library"],
    "Каталина": ["catalina", "catalina_casino"], "«Нова»": ["nova", "nova_under"],
}


def _story(city, mod):
    if mod is None:
        from fifteen_base import BLOCKS
        import fifteen
        out = []
        for b in BLOCKS[134:158]:
            if b[0] != "card":
                continue
            name, _, sub = b[1].replace("**", "").partition("   ")
            if name.startswith(("Маруська", "Рыжий пёс")):
                continue
            rows = [(l.replace("**", ""), v) for l, v in b[2]]
            for key, (h, v, g, f) in fifteen.CHARISMA.items():
                if name.startswith(key) or key in name:
                    rows[1:1] = [("Своя история", h), ("Голос и манера", v), ("Жест / привычка", g), ("Чего боится", f)]
                    break
            out.append((name.strip(), sub.strip(), rows))
        return out
    m = importlib.import_module(mod)
    story = list(getattr(m, "STORY", []))
    for k in sorted(a for a in dir(m) if a.startswith("STORY_")):   # Каталина: STORY_C, STORY_N, STORY_A
        story += list(getattr(m, k))
    try:
        import upgrades
        ch = upgrades.C.get(mod, {}).get("charisma", {})
    except ImportError:
        ch = {}
    ren = {"Голос": "Голос и манера", "Пластика": "Жест / привычка"}
    out = []
    for name, sub, rows in story:
        rows = [(ren.get(l, l), v) for l, v in rows]
        extra = [(l, v) for l, v in ch.get(name, {}).items() if l not in dict(rows)]
        if extra:
            i = next((j + 1 for j, (l, _) in enumerate(rows) if l == "Кто и где"), 0)
            rows[i:i] = extra
        out.append((name, sub, rows))
    return out


def render(D, h1_no):
    F = json.load(open(os.path.join(ROOT, "data", "folks.json"), encoding="utf-8"))
    L = json.load(open(os.path.join(ROOT, "data", "locations.json"), encoding="utf-8"))
    D.h1(f"{h1_no}. Люди мира: как их рисовать")
    D.p("Жители рисуются **из слоёв, как герой Рид**: базовое тело → одежда → голова → реквизит → оружие. "
        "Один базовый скелет на архетип, а различие — в слоях. Так 300+ жителей не превращаются в 300 "
        "отдельных листов, а оружие у всех общее и выпадает лутом.")
    cnt = collections.Counter((f["sh"], f["g"]) for v in F.values() for f in v)
    rows = []
    for sh, (nm, what) in BASES.items():
        n = " · ".join(f"{SEX[g]} {cnt[(sh, g)]}" for g in ("m", "f") if cnt[(sh, g)])
        rows.append([nm, sh, what, n or "—"])
    D.table(["Базовое тело", "код", "Что важно", "Жителей"], rows, [3.6, 2.0, 8.4, 3.0], size=9)
    D.h2("Анимации жителя")
    D.bl("**Все:** покой (дыхание), ходьба, разговор (жест рукой, кивок), особая поза из профессии — стирает, "
         "метёт, торгует, пьёт. 8 направлений.",
         "**Кто может драться** (стражники, шерифы, наёмники, охотники): плюс атака своим оружием, урон, "
         "промах, смерть и крит-смерти набора «Человек». Оружие — общий слой из арсенала, выпадает лутом.",
         "**Остальные** при нападении: испуг (руки к голове), бегство, смерть.")
    D.h2("Оружие — общие слои")
    cls = collections.defaultdict(list)
    for wid, (nm, c) in W.items():
        cls[c].append(nm)
    D.table(["Слой", "Оружие арсенала"], [[c, ", ".join(v)] for c, v in cls.items()], [4.0, 13.0], size=9)
    D.note("Уникальных стволов у рядовых врагов и жителей нет: что в руках — то и в луте. Модификации "
           "(гравировка, костяные рукояти, удлинённая рукоять, глушитель) — только у боссов, на секретных "
           "встречах и в пасхалках; рисуются как **надстройка** поверх общего слоя.", label="Правило")

    n = h1_no + 1
    done, seen = set(), set()
    for city, mod in CITY_MODULES + [(c, "-") for c in CITY_LOCS if c not in dict(CITY_MODULES)]:
        if city in done:
            continue
        done.add(city)
        story = _story(city, mod) if mod != "-" else []
        locs = [l for l in CITY_LOCS.get(city, []) if F.get(l)]
        if not story and not locs:
            continue
        D.h1(f"{n}. Люди: {city}")
        n += 1
        if story:
            D.h2("Герои сюжета")
            for name, sub, rows in story:
                if name in seen:       # герой уже описан в другом городе (Бондарь)
                    continue
                seen.add(name)
                rows = list(rows) + [("Спрайты", hero_sprites(name, rows))]
                D.card(name, sub, rows)
        if locs:
            D.h2("Жители")
            tr = []
            for loc in locs:
                for f in F[loc]:
                    w, prop = _role(f["name"])
                    b = BASES.get(f["sh"], (f["sh"], ""))[0]
                    sp = f"{b}, {SEX.get(f['g'], '')}; реквизит: {prop}"
                    if w == "fists":
                        sp += "; бой: кулаки"
                    elif w:
                        sp += f"; бой: {W[w][0]} (лут)"
                    tr.append([f["name"], L.get(loc, {}).get("name", loc), _first(f["bio"]),
                               _first(f.get("dream", ""), 110), sp])
            D.table(["Кто", "Где", "Кто он (из игры)", "Мечта", "Спрайт"], tr, [3.0, 2.6, 5.4, 3.0, 3.0], size=7.5)
    return n
