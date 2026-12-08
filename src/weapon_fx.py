"""Как оружие ощущается в пошаговом бою: вспышка, снаряд, попадание, отдача, звук. Урон и шансы — в
src/weapons.py, здесь только картинка и звук (сложность не меняется).

Как в Fallout: пуля невидима — только вспышка у ствола, отдача и попадание (кровь, пыль, искры).
Видимы лучи и сгустки энергооружия и струя огнемёта.

kind:
  bullet   пуля: вспышка у ствола, пыль за целью при промахе
  pellets  дробь: широкая вспышка, на цели — несколько точек пыли/крови веером
  laser    красный луч от ствола к цели, свечение, прожжённая точка
  plasma   зелёный сгусток летит к цели, на попадании — всплеск
  flame    струя огня от ствола, на цели — клубок пламени
  thrown   снаряд, летит вращаясь (len — длина в px); метание ножей и копий убрано 08.12
  blade    клинок: светлый след взмаха, короткий стоп-кадр
  blunt    дубина, лом, кулак: пыльный след, толчок цели
  heavy    кувалда и силовой кулак: широкий след, тряска, стоп-кадр, цель отшатывается сильно

Поля (все необязательные): flash — размер вспышки у ствола, px; shake — (мс, амплитуда) экрана на выстреле;
recoil — на сколько px откидывает стрелка; stagger — на сколько px отшатывается цель; hitstop — мс стоп-кадра
при попадании; shot / hit — ключ звука выстрела / попадания (assets/sounds/<ключ>_N.ogg; нет файла — запасной).
"""

BASE = {
    "bullet": {"flash": 9, "recoil": 3, "stagger": 4, "shot": "shot", "hit": "hit_bullet"},
    "pellets": {"flash": 14, "recoil": 6, "stagger": 7, "shake": (90, 2), "shot": "sg_shot", "hit": "hit_bullet"},
    "laser": {"flash": 8, "recoil": 1, "stagger": 3, "shot": "laser_shot", "hit": "laser_hit"},
    "plasma": {"flash": 11, "recoil": 3, "stagger": 6, "shot": "plasma_shot", "hit": "plasma_hit"},
    "flame": {"flash": 0, "recoil": 2, "stagger": 4, "shot": "flamer_shot", "hit": "fire_hit"},
    "thrown": {"flash": 0, "recoil": 2, "stagger": 5, "shot": "throw", "hit": "hit_blade"},
    "blade": {"stagger": 4, "hitstop": 35, "shot": "swing_blade", "hit": "hit_blade"},
    "blunt": {"stagger": 6, "hitstop": 45, "shot": "swing", "hit": "hit_blunt"},
    "heavy": {"stagger": 11, "hitstop": 80, "shake": (120, 3), "shot": "swing_heavy", "hit": "hit_heavy"},
}

# id оружия из src/weapons.py → вид и поправки к BASE
WEAPON = {
    "melee": ("blunt", {"stagger": 4}),
    "crowbar": ("blunt", {}), "knife": ("blade", {}), "machete": ("blade", {"stagger": 5}),
    "fire_axe": ("heavy", {"stagger": 8, "hitstop": 60}), "sledge": ("heavy", {}),
    "power_fist": ("heavy", {"stagger": 13, "shake": (140, 4)}), "boathook": ("blunt", {"stagger": 7}),
    "super_sledge": ("heavy", {"stagger": 15, "hitstop": 100, "shake": (160, 5)}),
    "pistol": ("bullet", {"flash": 8, "shot": "shot_pipe"}), "pistol10": ("bullet", {}),
    "revolver": ("bullet", {"flash": 11, "recoil": 5, "stagger": 6}),
    "justice": ("bullet", {"flash": 12, "recoil": 5, "stagger": 7}),
    "sawedoff": ("pellets", {"flash": 16, "recoil": 7, "stagger": 9, "shake": (110, 3)}),
    "shotgun": ("pellets", {}), "combat_shotgun": ("pellets", {"recoil": 5}), "beauty": ("pellets", {"flash": 15}),
    "smg": ("bullet", {"flash": 8, "recoil": 2, "shot": "ar_shot"}),
    "assault": ("bullet", {"flash": 10, "recoil": 3, "shot": "ar_shot"}),
    "rifle": ("bullet", {"flash": 11, "recoil": 5, "stagger": 6, "shot": "rifle_shot"}),
    "voice": ("bullet", {"flash": 12, "recoil": 6, "stagger": 8, "shot": "rifle_shot"}),
    "sniper": ("bullet", {"flash": 12, "recoil": 6, "stagger": 8, "shot": "rifle_shot"}),
    "gauss": ("bullet", {"flash": 14, "recoil": 7, "stagger": 10, "shake": (100, 2), "shot": "gauss_shot"}),
    "lmg": ("bullet", {"flash": 13, "recoil": 4, "shake": (70, 2), "shot": "lmg_shot"}),
    "minigun": ("bullet", {"flash": 13, "recoil": 3, "shake": (60, 2), "shot": "minigun_shot"}),
    "mommy": ("bullet", {"flash": 14, "recoil": 3, "shake": (70, 2), "shot": "minigun_shot"}),
    "laser_pistol": ("laser", {}), "laser_rifle": ("laser", {"flash": 10, "stagger": 4}),
    "stargazer": ("laser", {"flash": 12, "stagger": 6}),
    "plasma_pistol": ("plasma", {}), "plasma_rifle": ("plasma", {"flash": 13, "stagger": 8}),
    "alien_blaster": ("plasma", {"flash": 13, "stagger": 9, "color": (120, 200, 255)}),
    "plasma": ("plasma", {"flash": 13, "stagger": 8}),
    "alien": ("plasma", {"flash": 13, "stagger": 9, "color": (120, 200, 255)}),
    "rocket": ("bullet", {"flash": 16, "recoil": 6, "shake": (120, 3), "shot": "rocket_shot"}),   # ракету рисует throws
    "spear": ("blade", {"stagger": 7}),           # 08.12: копьё — рукопашное (метание убрано)
    "flamer": ("flame", {}),
}

# враги: поле "fx" в data/enemies.json; без него — по ai (стрелок — пуля, остальные — дубина/зубы)
ENEMY_DEFAULT = {"ranged": "bullet", "turret": "bullet"}


def profile(kind, extra=None):
    p = dict(BASE[kind])
    p.update(extra or {})
    p["kind"] = kind
    return p


def for_weapon(wid):
    kind, extra = WEAPON.get(wid, ("bullet", {}))
    return profile(kind, extra)


def for_entity(ent, player):
    """Профиль бойца: игрок — по оружию в руках, враг — по полю fx или по типу ИИ."""
    if ent is player:
        return for_weapon(getattr(ent, "weapon", "melee"))
    fx = getattr(ent, "fx", None)
    if isinstance(fx, str) and fx in WEAPON:
        return for_weapon(fx)
    if isinstance(fx, str) and fx in BASE:
        return profile(fx)
    return profile(ENEMY_DEFAULT.get(getattr(ent, "ai", ""), "blunt"))
