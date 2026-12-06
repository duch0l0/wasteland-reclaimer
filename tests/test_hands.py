"""
Оружие в руках: голые руки по умолчанию, лом — только если он есть, H — убрать оружие,
перетаскивание мышью в рюкзаке и на футер.

    .venv/bin/python tests/test_hands.py
"""
import os
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pygame  # noqa: E402

MP = [(-50, -50)]
pygame.mouse.get_pos = lambda: MP[0]
pygame.mouse.get_focused = lambda: True

from src.game import Game, saveload  # noqa: E402
from src.ui import common  # noqa: E402

saveload.SAVE_DIR = tempfile.mkdtemp()
fails = []


def ok(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def frame(g):
    g.update(16)
    g.draw()


def drag(g, src, dst):
    frame(g)
    MP[0] = src
    ev = lambda t, **kw: pygame.event.post(pygame.event.Event(t, **kw))
    ev(pygame.MOUSEBUTTONDOWN, pos=src, button=1)
    ev(pygame.MOUSEMOTION, pos=dst, rel=(1, 1), buttons=(1, 0, 0))
    g.handle_events()
    MP[0] = dst
    frame(g)
    ev(pygame.MOUSEBUTTONUP, pos=dst, button=1)
    g.handle_events()
    frame(g)


g = Game(intro=False)
for _ in range(3):
    frame(g)
for n in ("лом", "заточенный лом"):
    g.inventory.remove(n, g.inventory.count(n))
g.player.weapon = "melee"
ok(g.weapon_name() == "Голые руки", f"по умолчанию — голые руки ({g.weapon_name()})")
g.switch_weapon()
ok(g.player.weapon == "melee", "без лома и стволов F оставляет кулаки")
g.inventory.add("лом")
g.switch_weapon()
ok(g.player.weapon == "crowbar" and g.weapon_name() == "Лом", "лом в рюкзаке — F берёт лом")
dmg_crow = g.player.damage
g.inventory.add("заточенный лом")
ok(g.weapon_name() == "Заточенный лом" and g.player.damage == dmg_crow + 2, "заточенный лом: +2 к лому")
g.handle_key(pygame.K_h)
ok(g.player.weapon == "melee" and g.player.damage == dmg_crow - 1, "H — убрать оружие, в руках кулаки (урон без прибавки)")
g.switch_weapon("crowbar")
g.inventory.remove("лом"); g.inventory.remove("заточенный лом")
frame(g)
ok(g.player.weapon == "melee", "лом ушёл из рюкзака (сломан о дверь) — в руках кулаки")

# ---- перетаскивание
g.inventory.add("10-мм пистолет")
g.open_inventory() if hasattr(g, "open_inventory") else setattr(g, "inv_open", True)
frame(g)
cells = [(r, pl) for r, pl, icon in common._drag_sources if pl == ("item", "10-мм пистолет")]
slots = [(r, a) for r, a, f in common._drop_targets if a(("item", "10-мм пистолет"))]
ok(cells and slots, "в рюкзаке пистолет можно тащить, и есть куда бросить")
if cells and slots:
    drag(g, cells[0][0].center, slots[0][0].center)
    ok(g.player.weapon == "pistol10", f"пистолет перетащен в слот оружия — в руках ({g.player.weapon})")
    src = [r for r, pl, icon in common._drag_sources if pl == ("weapon",)]
    grid = [r for r, a, f in common._drop_targets if a(("weapon",))]
    ok(src and grid, "оружие из слота можно тащить обратно в рюкзак")
    if src and grid:
        drag(g, src[0].center, grid[0].center)
        ok(g.player.weapon == "melee", "оружие брошено в рюкзак — руки пусты")
g.inv_open = False
frame(g)
foot = [r for r, a, f in common._drop_targets if a(("item", "10-мм пистолет"))]
ok(bool(foot), "на футер тоже можно бросить оружие")
print("\nне прошло:", len(fails))
sys.exit(1 if fails else 0)
