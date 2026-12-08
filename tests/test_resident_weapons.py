"""
Житель, ставший врагом, дерётся тем, что у него в руке (data/city_art, поле weapon), а не оружием роли.

    .venv/bin/python tests/test_resident_weapons.py
"""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from src import city_art, creature_battle as battle  # noqa: E402
from src.game import crime  # noqa: E402

fails = []


def check(ok, what):
    print("OK  " if ok else "FAIL", what)
    if not ok:
        fails.append(what)


shots = {"sheriff"}                               # у кого собран клип выстрела
battle.has_clip = lambda actor, clip: clip == "attack_ranged" and actor in shots


def armed(role, icon, actor):
    d = {**crime.STATS[role], "loot": dict(crime.STATS[role].get("loot", {}))}
    crime._arm(d, icon, actor)
    return d


d = armed("guard", "knife", "nyura")
check(d["ai"] == "melee" and d["range"] == 1, "страж с ножом режет, а не стреляет")
check(d["role"] == "flanker", "стрелок из укрытия с ножом заходит с фланга")
check("10-мм пистолет" not in d["loot"], "пистолет роли не выпадает — с тела падает свой нож")
check("патроны" in d["loot"], "прочий лут роли остаётся")
d = armed("guard", "pistol", "sheriff")
check(d["ai"] == "ranged" and d["range"] == 7, "шериф с самопалом стреляет на дальность самопала")
d = armed("guard", "pistol", "dale")
check(d["ai"] == "melee", "нет клипа выстрела — бьёт рукоятью, а не стреляет без анимации")
d = armed("civilian", "spear", "tikhon")
check(d["ai"] == "melee" and "копьём" in d["hit_verb"], "копьё в руке жителя — колет, не метает")
d = armed("civilian", "bottle", "lenny")
check(d["hit_verb"] == "бьёт вас бутылкой", "Лен бьёт бутылкой")
check(battle.weapon_item("bottle") and "bottle" in battle.PROPS_ONLY, "бутылка — реквизит, не коктейль Молотова в луте")
d = armed("civilian", None, "walt")
check(d["ai"] == "melee" and d["hit_verb"] == "бьёт вас", "без оружия — как раньше")
check(city_art.weapon_of("fifteen_yard", "zina") == "knife", "оружие жителя берётся из data/city_art")
check(city_art.weapon_of("fifteen_yard", "nobody") is None, "неизвестный житель — без оружия")

print("ИТОГ:", "всё прошло" if not fails else f"провалов: {len(fails)}")
sys.exit(1 if fails else 0)
