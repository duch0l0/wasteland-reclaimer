"""Гифки из самой игры (без окна): как актёр 3D-конвейера ходит и дерётся на настоящей карте.

  .venv/bin/python tools/sprite3d/game_gif.py LOC NPC_ID OUT_DIR [--weapon shotgun]

Снимает в OUT_DIR:
  walk.gif   — обходит квадрат: все направления ходьбы, с остановками (стойка, движения на месте);
  fight.gif  — перестрелка с героем: он стреляет, получает пулю, отвечает, умирает от крита
               сбоку (дробовик: вырван бок), куски и кровь летят от стрелка;
Кадр — кусок экрана вокруг актёра, камера на нём. Масштаб и свет — как в игре.
"""
import argparse
import os
import subprocess
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pygame  # noqa: E402

pygame.mouse.get_pos = lambda: (-50, -50)
# часы игры = часы съёмки: падение трупа, вспышки и прочее, что игра отсчитывает по get_ticks,
# идут с той же скоростью, что и кадры гифки (рендер без окна медленнее реального времени)
CLOCK = [0]
pygame.time.get_ticks = lambda: CLOCK[0]
pygame.mouse.get_focused = lambda: True

from src import creature_battle as battle  # noqa: E402
from src.combat import rect_pos_for_tile, tile_of  # noqa: E402
from src.game import Game, saveload  # noqa: E402

STEP = 40          # мс игры на кадр гифки (25 к/с)
BOX = (300, 260)   # кусок экрана вокруг актёра


GLUE = """
import sys, glob
from PIL import Image
fs = sorted(glob.glob(sys.argv[1] + '/*.png'))
ims = [Image.open(f).convert('RGB').convert('P', palette=Image.ADAPTIVE, colors=255) for f in fs]
ims[0].save(sys.argv[2], save_all=True, append_images=ims[1:], duration=int(sys.argv[3]), loop=0)
"""


class Rec:
    def __init__(self, g):
        self.g, self.frames = g, []

    def run(self, ms, who, every=STEP):
        for _ in range(max(1, ms // every)):
            CLOCK[0] += every
            self.g.update(every)
            self.g.dialogue.active_node = None
            self.shot(who)

    def shot(self, who):
        g = self.g
        g.cam_follow = who if hasattr(g, "cam_follow") else None
        g.draw()
        # мир нарисован с масштабом g.zoom: точка мира → экран = (мир − камера) · zoom
        if hasattr(g.cam, "p"):
            sx, sy = g.cam.p(*who.rect.center)
        else:
            sx, sy = who.rect.centerx - g.cam.x, who.rect.centery - g.cam.y
        z = getattr(g, "zoom", 1)
        sx, sy = sx * z, sy * z
        w, h = BOX
        r = pygame.Rect(int(sx - w / 2), int(sy - h * .62), w, h).clip(g.screen.get_rect())
        sub = g.screen.subsurface(r).copy()
        self.frames.append(sub)

    def save(self, path):
        """Кадры — png через pygame; гифку склеивает системный python с PIL (в .venv игры его нет)."""
        if not self.frames:
            return
        tmp = tempfile.mkdtemp()
        for i, f in enumerate(self.frames):
            pygame.image.save(f, os.path.join(tmp, f"{i:04d}.png"))
        subprocess.run(["/usr/bin/python3", "-c", GLUE, tmp, path, str(STEP)], check=True)
        print(path, len(self.frames), "кадров")
        self.frames = []


def place(g, ent, tile):
    ent.rect.topleft = rect_pos_for_tile(ent, tile)


def walk_to(g, rec, ent, tile, speed=70):
    """Ведём актёра по прямой к клетке так же, как его водит игра (advance_walk + face)."""
    from src.settings import TILE
    tx, ty = rect_pos_for_tile(ent, tile)
    for _ in range(400):                  # не дольше 16 с на отрезок (если что-то держит актёра)
        dx, dy = tx - ent.rect.x, ty - ent.rect.y
        dist = (dx * dx + dy * dy) ** .5
        if dist < 2:
            ent.rect.topleft = (tx, ty)
            ent.anim.set_action("idle")
            return
        step = min(dist, speed * STEP / 1000)
        mx, my = dx / dist * step, dy / dist * step
        ent.fx = getattr(ent, "fx", float(ent.rect.x)) + mx
        ent.fy = getattr(ent, "fy", float(ent.rect.y)) + my
        ent.rect.topleft = (round(ent.fx), round(ent.fy))
        ent.anim.set_action("walk")
        ent.anim.face(mx, my)
        ent.anim.advance_walk(mx, my)
        rec.run(STEP, ent)
    print("  не дошёл до", tile, "застрял в", ent.rect.topleft, "цель", (tx, ty), flush=True)
    _ = TILE


def fire(g, a, d):
    """Выстрел как в бою: очки действия — сколько нужно (вне хода их нет)."""
    a.ap = 99
    ok = g.combat.attack(a, d)
    print("  выстрел", "героя" if a is g.player else "актёра", "прошёл" if ok else "НЕ ПРОШЁЛ",
          g.combat.can_attack(a, d), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("loc")
    ap.add_argument("npc")
    ap.add_argument("out")
    ap.add_argument("--fight-only", action="store_true", help="без walk.gif")
    ap.add_argument("--weapon", default="shotgun", help="чем герой стреляет (ключ src/weapons.py)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    saveload.SAVE_DIR = tempfile.mkdtemp()
    g = Game(intro=False)
    g.player.max_hp = g.player.hp = 10 ** 6
    g.enter_location(a.loc)
    while g.slides:
        g.update(5000)
        g.slides_next()
    npc = next(n for n in g.npcs if n.npc_id == a.npc)
    # никто не гуляет (и Мо тоже: прогулка разворачивала бы его к своей цели, пока скрипт ведёт его).
    # home ставим сами — иначе wander._init при первом шаге игры заново заведёт прогулку
    for e in g.npcs + g.enemies:
        e.home, e.wander_path, e.wander_wait, e.wander_radius = tile_of(e), [], 10 ** 9, 0
    for e in g.enemies:
        e.hostile = False
    home = tile_of(npc)
    rec = Rec(g)

    # --- открытый пол рядом с домом актёра: квадрат 4×4 свободных клеток (не за стойкой, не в мебели)
    def free(t):
        return g.combat._walkable(t)
    x, y = next(((hx + dx, hy + dy) for dy in range(2, 10) for dx in range(-6, 7)
                 for hx, hy in [home]
                 if all(free((hx + dx + i, hy + dy + j)) for i in range(5) for j in range(4))), home)
    print("площадка", (x, y), "дом", home, flush=True)

    # --- ходьба: квадрат 3×3 клетки (все стороны и диагонали), между ними стоит
    place(g, npc, (x, y))
    place(g, g.player, (x + 4, y + 3))      # внутри, рядом с площадкой: иначе зал закрыт крышей
    g.snap_camera()
    for _ in range(40):                      # камера и крыши успокоились — снимаем потом
        CLOCK[0] += STEP
        g.update(STEP)
    rec.run(600, npc)
    route = ((x + 3, y), (x + 3, y + 3), (x, y + 3), (x, y), (x + 2, y + 2), (x, y))
    for tile in () if a.fight_only else route:
        print("идёт к", tile, len(rec.frames), "кадров", flush=True)
        walk_to(g, rec, npc, tile)
        print("  смотрит", npc.anim.direction, "iso", getattr(npc.anim, "iso", "?"), "действие", npc.anim.action, flush=True)
        rec.run(300, npc)
    if not a.fight_only:
        rec.save(os.path.join(a.out, "walk.gif"))
    rec.frames = []

    # --- бой: Мо — враг (как при нападении на жителя), но город не трогаем
    fac = "town"
    mo = g._npc_to_enemy(npc, fac)
    mo.max_hp = mo.hp = 999
    g.player.weapon = a.weapon
    from src.weapons import WEAPONS
    ammo = WEAPONS.get(a.weapon, {}).get("ammo")
    if ammo:
        g.inventory.add(ammo, 50)
    place(g, mo, (x + 1, y + 1))
    place(g, g.player, (x + 4, y + 1))      # справа от него
    mo.anim.face(1, 0)
    mo.anim.armed = True
    g.snap_camera()
    for _ in range(25):
        CLOCK[0] += STEP
        g.update(STEP)
    rec.run(500, mo)
    fire(g, mo, g.player)           # стреляет он
    rec.run(1400, mo)
    g.combat.hit_chance = lambda *_a, **_k: 100     # отвечает герой: точно попал, без крита (кровь от раны)
    g.combat.crit_chance = lambda *_a, **_k: 0
    fire(g, g.player, mo)
    rec.run(1200, mo)
    fire(g, mo, g.player)
    rec.run(1300, mo)
    mo.hp = 1                               # последний выстрел — крит
    g.combat.crit_chance = lambda *_a, **_k: 100
    g.combat.hit_chance = lambda *_a, **_k: 100
    fire(g, g.player, mo)
    rec.run(2600, mo)
    rec.save(os.path.join(a.out, "fight.gif"))
    print("смерть:", getattr(mo, "death_action", "?"), "жив:", mo.alive, "hp:", mo.hp,
          "оружие героя:", g.player.weapon)


if __name__ == "__main__":
    main()
