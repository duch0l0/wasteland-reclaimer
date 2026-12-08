"""
Ощущение оружия в пошаговом бою (src/weapon_fx.py) без окна: у каждого вида — свой выстрел или взмах,
пуля невидима (как в Fallout), отдача сдвигает стрелка, цель отшатывается, всё рисуется и исчезает.
Урон и шансы не трогаются: профиль только для картинки и звука.

    .venv/bin/python tests/test_weapon_fx.py
"""
import os
import random
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pygame  # noqa: E402

pygame.mouse.get_pos = lambda: (-50, -50)
pygame.mouse.get_focused = lambda: True

from src.game import Game, saveload  # noqa: E402
from src.combat import tile_of, rect_pos_for_tile  # noqa: E402
from src.weapons import WEAPONS  # noqa: E402
from src import weapon_fx  # noqa: E402

saveload.SAVE_DIR = tempfile.mkdtemp()
failed = []


def ok(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond:
        failed.append(msg)


# у каждого оружия игры есть профиль, и он из известного набора
unknown = [w for w in WEAPONS if w not in weapon_fx.WEAPON]
ok(not unknown, f"у каждого оружия свой профиль (нет: {unknown})")
ok(all(weapon_fx.for_weapon(w)["kind"] in weapon_fx.BASE for w in WEAPONS), "виды профилей — из BASE")
ok(weapon_fx.for_weapon("laser_pistol")["kind"] == "laser" and weapon_fx.for_weapon("flamer")["kind"] == "flame"
   and weapon_fx.for_weapon("plasma_rifle")["kind"] == "plasma" and weapon_fx.for_weapon("sledge")["kind"] == "heavy",
   "лазер — луч, огнемёт — струя, плазма — сгусток, кувалда — тяжёлый удар")

random.seed(3)
g = Game(intro=False)
g.player.max_hp = g.player.hp = 10 ** 6
enemy = next((e for e in g.enemies if e.alive), None)
ok(enemy is not None, "на стартовой карте есть враг")
enemy.max_hp = enemy.hp = 10 ** 6
pt = tile_of(enemy)
for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
    c = (pt[0] + dx, pt[1] + dy)
    if not g.level.is_wall(*c):
        g.player.rect.topleft = rect_pos_for_tile(g.player, c)
        break
g.snap_camera()
g.combat.start(player_first=True)

seen = {}
for wid in ("pistol10", "shotgun", "laser_pistol", "plasma_pistol", "flamer", "knife", "crowbar", "sledge", "assault"):
    g.player.weapon = wid
    g.player.ap = 99
    g.inventory.add("патроны", 50)
    g.inventory.add("дробь", 50)
    g.combat.shots.clear()
    g.combat.kicks.clear()
    fired = g.combat.attack(g.player, enemy)
    kind = weapon_fx.for_weapon(wid)["kind"]
    if not fired:                     # нет патронов этого вида — всё равно проверим картинку напрямую
        if WEAPONS[wid]["ranged"]:
            g.combat._fire_bullet(g.player, enemy, fx=weapon_fx.for_weapon(wid))
        else:
            g.combat._swing(g.player, enemy, weapon_fx.for_weapon(wid), 0)
    kinds = {s["kind"] for s in g.combat.shots}
    for _ in range(80):              # до конца эффекта: вспышка, полёт, попадание (взмах — в миг контакта)
        g.update(16)
        g.draw()
        kinds |= {s["kind"] for s in g.combat.shots}
    seen[wid] = kinds
    ok(not g.combat.shots, f"{wid}: эффекты гаснут сами")

ok("laser" in seen["laser_pistol"] and "plasma" in seen["plasma_pistol"] and "flame" in seen["flamer"],
   f"видимые снаряды энергооружия и огнемёта: {seen['laser_pistol']}, {seen['plasma_pistol']}, {seen['flamer']}")
ok(seen["pistol10"] <= {"bullet"} and seen["shotgun"] <= {"pellets"}, "пули и дробь — без следа, как в Fallout")
ok("swing_heavy" in seen["sledge"] and "swing_blade" in seen["knife"] and "swing_blunt" in seen["crowbar"],
   f"ближний бой — след взмаха: {seen['sledge']}, {seen['knife']}, {seen['crowbar']}")

# отдача: картинка стрелка на миг сдвигается от цели и возвращается
g.combat.kicks.clear()
g.combat.kick(g.player, enemy, 8, 0)
g.combat.update(20)
off = g.combat.offset(g.player)
ok(off != (0, 0), f"отдача сдвигает стрелка: {off}")
for _ in range(30):
    g.combat.update(16)
ok(g.combat.offset(g.player) == (0, 0), "после отдачи стрелок на месте")

print("\nИТОГ:", "всё хорошо" if not failed else f"{len(failed)} провалов")
sys.exit(1 if failed else 0)
