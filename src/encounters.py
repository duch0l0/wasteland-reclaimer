"""
Случайные встречи на карте мира (как в Fallout 2): сцена собирается на лету из объектов
наборов «wasteland town» и «War ruins» — пустыня, скалы, сухие деревья, остовы машин — и в
ней что-то происходит: засада, стая, караван, тайник, чья-то трагедия.

Что выпадет, зависит от уровня героя (у каждой сцены — окно уровней и вес), от региона карты
мира (REGION_WEIGHTS: в Неваде — роботы и снайперы, у реки — ящеры, в Южной Калифорнии — рейдеры
и гули) и от сюжета (патрули культа — после Бейкера).
Есть встречи, которые не по зубам: голем, шагающая броня, звери. Они намного выше уровнем —
подсказка над врагом предупреждает, а уйти можно через край карты (выход на западе и востоке).
Опытный следопыт (навык «Выживание») опасную встречу замечает издалека и обходит.

make_encounter -> (Location, текст для лога) или (None, текст), если встречу обошли.
"""
import random
from collections import deque

from . import props as P
from .location import Location

W, H = 40, 24
MID = H // 2

# сухая трава и кусты (у травы из «War ruins» под картинкой квадрат песка — её не берём)
DRY = ["r_dry_bush", "bush_11", "bush_37", "bush_79", "grass_big"] + [f"grass_{i}" for i in (5, 6, 10, 13, 18, 26, 28, 35)]
TREES = [f"r_dtree_{c}" for c in "abcdefg"]
ROCKS = ["r_rocks", "stones_12", "stones_19", "stones_21", "stones_62", "rock_grass", "rock_grass_b"]
WRECKS = ["r_car_wreck", "r_car_a", "r_car_b", "r_car_c", "r_pickup", "r_taxi", "r_car_d"]
JUNK = ["r_trash", "r_bones", "r_planks", "r_barrels", "r_bin", "r_logs"]


# земля встреч: песок, сухая глина, щебень (как в городах)
FLOORS = {"s": ["pk:desnat/p1/0,0,1,1", "pk:desnat/p1/1,0,1,1", "pk:desnat/p1/0,1,1,1"],
          "t": ["pk:desnat/p1/4,4,1,1", "pk:desnat/p1/5,4,1,1", "pk:desnat/p1/6,4,1,1"],
          "q": ["pk:desnat/p1/10,4,1,1"]}


class Scene:
    """Маленькая карта встречи в формате data/maps/*.json (её читает src/townmap.TownMap)."""

    def __init__(self, rnd, road=False):
        self.rnd = rnd
        self.ground = [["s"] * W for _ in range(H)]
        self.props, self.containers = [], []
        self.enemies, self.npcs, self.pickups = [], [], []
        self.blocked, self.taken = set(), set()
        self.start = (2, MID)
        self.exits = [(0, y) for y in range(MID - 2, MID + 2)] + [(W - 1, y) for y in range(MID - 2, MID + 2)]
        self.decals_floor = []
        self.road = road
        self._patches()
        if road:   # старая трасса через всю сцену, по краям — гравийные обочины
            for x in range(W):
                self.ground[MID - 3][x] = self.ground[MID + 2][x] = "g"
            for y in range(MID - 2, MID + 2):
                for x in range(W):
                    self.ground[y][x] = "a"
            for x in range(0, W, 4):
                self.ground[MID - 1][x] = self.ground[MID - 1][x + 1] = "h"
        # время суток: чаще день, но бывают закат и ночь — огонь и фонари тогда светят
        r = rnd.random()
        self.night = None if r < 0.55 else [172, 140, 134] if r < 0.8 else [92, 98, 142]
        # вход и выходы — свободны
        for x in list(range(0, 5)) + list(range(W - 4, W)):
            for y in range(MID - 3, MID + 3):
                self.taken.add((x, y))

    def _patches(self):
        """Земля пятнами: песок, сухая растрескавшаяся глина, щебень (как в городах)."""
        import math
        for code, n, rmin, rmax in (("t", self.rnd.randint(4, 7), 2, 4), ("q", self.rnd.randint(3, 6), 1, 3)):
            for _ in range(n):
                cx, cy = self.rnd.randint(0, W - 1), self.rnd.randint(0, H - 1)
                rx, ry = self.rnd.randint(rmin, rmax), self.rnd.randint(rmin, rmax)
                ph = self.rnd.uniform(0, 6.3)
                for y in range(max(0, cy - ry - 1), min(H, cy + ry + 2)):
                    for x in range(max(0, cx - rx - 1), min(W, cx + rx + 2)):
                        a = math.atan2((y - cy) / ry, (x - cx) / rx)
                        w = 1 + 0.25 * math.sin(3 * a + ph)
                        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= w * w:
                            self.ground[y][x] = code

    def _reach(self, extra=()):
        bad = self.blocked | set(extra)
        seen, q = {self.start}, deque([self.start])
        while q:
            x, y = q.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= n[0] < W and 0 <= n[1] < H and n not in seen and n not in bad:
                    seen.add(n)
                    q.append(n)
        return seen

    def put(self, name, x, y, check=True):
        inf = P.info(name)
        fw, fh = inf["foot"]
        foot = [(x + i, y + j) for i in range(fw) for j in range(fh)]
        if any(not (1 <= fx < W - 1 and 1 <= fy < H - 1) for fx, fy in foot):
            return False
        if any(t in self.taken or t in self.blocked for t in foot):
            return False
        if name in DRY and any(self.ground[fy][fx] not in "dstq" for fx, fy in foot):
            return False
        if inf["block"] and check:
            before = len(self._reach())
            if len(self._reach(foot)) < before - len(foot):
                return False   # отрезал бы кусок карты
        if inf["block"]:
            self.blocked.update(foot)
        else:
            self.taken.update(foot)
        if name in DRY or name in ROCKS:
            self.props.append([name, x, y, self.rnd.randint(-12, 12), self.rnd.randint(-8, 6)])
        else:
            self.props.append([name, x, y])
        return True

    def scatter(self, names, n, x0=1, y0=1, x1=W - 2, y1=H - 2):
        for _ in range(n * 30):
            if n <= 0:
                break
            if self.put(self.rnd.choice(names), self.rnd.randint(x0, x1), self.rnd.randint(y0, y1)):
                n -= 1

    def box(self, name, x, y, title, loot):
        """Обыскиваемое: ставится ближайшее свободное место к (x, y)."""
        for r in range(0, 6):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if self.put(name, x + dx, y + dy):
                        self.containers.append({"prop": len(self.props) - 1, "name": title, "loot": loot,
                                                "owner": None})
                        return True
        return False

    def spot(self, x0, y0, x1, y1):
        """Свободная доступная клетка в прямоугольнике."""
        reach = self._reach()
        cells = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                 if (x, y) in reach and (x, y) not in self.taken and (x, y) not in self.blocked]
        c = self.rnd.choice(cells)
        self.taken.add(c)
        return c

    def enemy(self, kind, x0=20, y0=3, x1=W - 6, y1=H - 4, role=None):
        """Враг; role — роль в отряде (src/ai_roles.py)."""
        x, y = self.spot(x0, y0, x1, y1)
        self.enemies.append([kind, x, y] + ([role] if role else []))

    def npc(self, nid, x0=18, y0=MID - 4, x1=26, y1=MID + 4):
        x, y = self.spot(x0, y0, x1, y1)
        self.npcs.append([nid, x, y])

    def dress(self, trees=6, dry=20, rocks=10, dunes=None):
        """Отложенное оформление: пустыня расставляется после главного (камни не займут место костра и палаток)."""
        self._dress_args = (trees, dry, rocks, dunes)

    def _dress_now(self, trees=6, dry=20, rocks=10, dunes=None):
        """Пустыня вокруг: дюны, сухие деревья, кусты, гряды камней, кости, колеи и пятна крови."""
        self.scatter(TREES, trees)
        self.scatter(DRY, dry)
        self.scatter(ROCKS, rocks)
        for _ in range(self.rnd.randint(2, 4) if dunes is None else dunes):
            self.put(f"enc_dune{self.rnd.randrange(5)}", self.rnd.randint(2, W - 4), self.rnd.randint(1, H - 3))
        for _ in range(self.rnd.randint(1, 3)):
            self.outcrop(self.rnd.randint(4, W - 6), self.rnd.randint(2, H - 4))
        self.scatter(["r_bones"], self.rnd.randint(1, 3))
        for _ in range(self.rnd.randint(1, 3)):
            self.floor_decal("x_vd_blood0" if self.rnd.random() < 0.6 else "x_vd_blood1",
                             self.rnd.randint(6, W - 6), self.rnd.randint(2, H - 3))
        if self.road:
            for _ in range(self.rnd.randint(2, 4)):          # колеи, шины, мусор на асфальте
                self.floor_decal("x_vd_ruts_h", self.rnd.randint(2, W - 3), MID + self.rnd.choice((-2, -1, 0, 1)))

    def floor_decal(self, name, x, y):
        """Плоский знак на земле (колея, кровь, подтёк): не мешает ходить."""
        if (x, y) not in self.blocked:
            self.props.append([name, x, y])

    def outcrop(self, cx, cy):
        """Гряда камней: несколько валунов кучкой и пучок сухой травы у подножия."""
        for dx, dy in self.rnd.sample([(0, 0), (1, 0), (2, 1), (0, 1), (-1, 1), (1, -1)], self.rnd.randint(2, 4)):
            self.put(self.rnd.choice(["r_rocks", "rock_grass", "rock_grass_b"]), cx + dx, cy + dy)
        self.put("r_dry_bush", cx - 1, cy + 2)

    def camp(self, cx, cy, tents=2, fire="campfire"):
        """Стоянка: костёр, брёвна вокруг, палатки полукругом, тряпьё и бочка."""
        self.put(fire, cx, cy, check=False)
        for dx, dy, n in ((-2, 1, "r_logs"), (2, 1, "r_logs_b"), (0, 2, "pile_rags")):
            self.put(n, cx + dx, cy + dy)
        for i, (dx, dy) in enumerate(((-4, -2), (4, -2), (0, -4))[:tents]):
            self.put(self.rnd.choice(["r_tent_beige", "r_tent_green", "r_tent_orange", "r_tent_yellow", "r_tent_low"]),
                     cx + dx, cy + dy)
        self.put("barrel_wood", cx + 3, cy + 2)

    def wreck_field(self, x0, y0, x1, y1, n=3):
        """Остовы машин, покрышки и хлам россыпью."""
        for _ in range(n):
            self.put(self.rnd.choice(WRECKS), self.rnd.randint(x0, x1), self.rnd.randint(y0, y1))
        self.scatter(["pile_tires", "r_trash", "pile_scrap"], max(1, n // 2), x0, y0, x1, y1)

    def to_map(self):
        if getattr(self, "_dress_args", None):
            args, self._dress_args = self._dress_args, None
            self._dress_now(*args)
        return {"w": W, "h": H, "player": list(self.start), "exits": [list(t) for t in self.exits],
                "ground": ["".join(r) for r in self.ground], "decals": [], "props": self.props,
                "containers": self.containers, "terminals": [], "portals": [], "roofs": [],
                "enemies": self.enemies, "npcs": self.npcs, "pickups": self.pickups, "tint": [255, 240, 212],
                "floors": FLOORS, **({"night": self.night} if self.night else {})}


# ------------------------------------------------------------ сцены
def _rats(s, lvl):
    s.dress()
    s.scatter(JUNK, 5, 18, 4, W - 6, H - 5)
    s.put("r_junk_mound", 24, MID - 4)
    s.put("pile_rags", 27, MID + 3)
    s.floor_decal("x_vd_blood1", 25, MID + 1)
    for _ in range(s.rnd.randint(3, 5)):
        s.enemy("rat")


def _mutants(s, lvl):
    s.dress()
    s.put(s.rnd.choice(WRECKS), 22, MID + 2)
    s.put("r_burning_rubble", 28, MID - 5)
    for x, y in ((24, MID - 1), (26, MID - 4), (21, MID - 3)):
        s.floor_decal("x_vd_blood0", x, y)
    s.box("r_bones", 24, MID - 3, "тело путника", {"крышки": s.rnd.randint(5, 20), "бинт": 1, "ткань": 1})
    s.put("backpack", 22, MID - 4)
    for _ in range(2 + (lvl >= 3)):
        s.enemy("mutant")


def _raiders(s, lvl):
    s.dress(trees=3)
    for x, y in ((20, MID - 4), (21, MID + 2)):   # баррикада из машин поперёк дороги
        s.put(s.rnd.choice(WRECKS), x, y)
    s.put("r_sandbag_row", 25, MID - 1)
    s.put("r_sandbag_row_b", 25, MID + 1)
    for x, y in ((23, MID - 2), (23, MID + 1), (29, MID - 5)):
        s.put("x_fire_barrel", x, y, check=False)
    s.put("ar_spikes", 18, MID - 1)
    s.put("ar_spikes", 18, MID + 1)
    s.put("r_tent_orange", 31, MID - 6)
    s.put("r_tent_low", 33, MID + 4)
    s.put("pile_bottles", 30, MID + 3)
    s.box("r_barrels", 30, MID, "заначка рейдеров", {"патроны": s.rnd.randint(4, 10), "крышки": s.rnd.randint(10, 30)})
    roles = [r for need, r in ((5, "cover"), (7, "grenadier"), (12, "flanker")) if lvl >= need]   # чем дальше, тем умнее
    for i in range(2 + (lvl >= 3)):
        s.enemy("raider", 22, 3, W - 6, H - 4, role=roles[i] if i < len(roles) else None)
    if lvl >= 4:
        s.enemy("raider_elite", 28, 3, W - 6, H - 4, role="commander" if lvl >= 9 else None)
    if lvl >= 9:
        s.enemy("raider", 30, 3, W - 4, H - 4, role="medic")


def _beetles(s, lvl):
    s.dress(trees=4, rocks=16, dunes=4)
    s.outcrop(24, MID - 3)
    s.put("r_bones", 22, MID + 1)
    s.put("r_bones", 27, MID - 1)
    s.enemy("beetle")
    for _ in range(s.rnd.randint(1, 2)):
        s.enemy("rat")


def _ferals(s, lvl):
    s.dress(trees=3)
    s.put(s.rnd.choice(["r_van", "r_tanker", "r_rv_b"]), 20, MID - 5)
    s.wreck_field(14, MID - 6, 34, MID + 6, 3)
    s.put("r_streetlamp_b", 25, MID - 4)
    s.put("r_pole_broken", 29, MID + 4)
    s.box("r_dumpster", 26, MID + 3, "мусорный бак", {"ткань": 1, "химикаты": 1, "крышки": 6})
    for x, y in ((22, MID - 1), (27, MID + 1)):
        s.floor_decal("x_vd_blood1", x, y)
    for i in range(3 + (lvl >= 6)):
        s.enemy("feral", role="flanker" if (i == 0 and lvl >= 5) else "ambush" if (i == 1 and lvl >= 8) else None)


def _roaches(s, lvl):
    s.dress(trees=2, rocks=6)
    s.put("r_junk_mound", 22, MID - 2)
    s.scatter(["r_trash", "pile_scrap", "pile_cans", "r_planks"], 7, 16, MID - 6, 32, MID + 6)
    s.box("r_dumpster_b", 28, MID + 3, "ржавый бак", {"химикаты": 2, "лом": 2})
    for _ in range(s.rnd.randint(4, 6)):
        s.enemy("radroach")


def _cult(s, lvl, hostile):
    s.dress(trees=4)
    s.camp(26, MID, tents=2, fire="campfire")
    s.put("firewood", 30, MID + 2)
    s.put("lantern_lit", 23, MID - 2)
    roles = {"cultist": "medic"} if lvl >= 6 else {}
    if lvl >= 9:
        roles["cult_guard"] = "cover"
    for kind in ("cult_guard", "cult_guard", "cultist"):
        s.enemy(kind, 20, MID - 5, 32, MID + 5, role=roles.pop(kind, None))


def _robots(s, lvl):
    s.dress(trees=2, rocks=8)
    s.put("r_bunker_small", 24, MID - 6)
    s.put("r_sandbag_row", 22, MID - 3)
    s.put("r_sandbag_row_b", 27, MID - 3)
    s.put("r_streetlamp", 21, MID + 2)
    s.put("r_streetlamp", 30, MID + 2)
    s.put("ar_spikes", 18, MID + 3)
    s.floor_decal("x_vd_sparks", 25, MID - 1)
    s.box("ammo_box", 22, MID + 3, "армейский ящик", {"патроны": 12, "дробь": 6, "граната": 1})
    for _ in range(2):
        s.enemy("robot_skel")


def _snipers(s, lvl):
    s.dress(trees=3)
    s.put("r_derrick", 30, MID - 6)
    s.put("r_sandbag_row", 27, MID + 1)
    s.put("r_sandbag_row_b", 31, MID - 2)
    s.wreck_field(22, MID - 6, 30, MID + 6, 2)
    s.put("x_fire_barrel", 33, MID - 3, check=False)
    s.put("pile_bags", 28, MID - 3)
    s.enemy("sniper", 30, 3, W - 4, MID - 3, role="sniper")
    s.enemy("sniper", 30, MID + 3, W - 4, H - 3, role="sniper" if lvl >= 8 else None)
    s.enemy("raider_elite", 26, MID - 2, 32, MID + 2, role="commander" if lvl >= 10 else "cover")


def _golem(s, lvl):
    s.dress(trees=1, dry=12, rocks=24)
    s.enemy("sand_golem", 22, MID - 4, 30, MID + 4)
    s.box("r_bones", 30, MID - 6, "кости и рюкзак", {"крышки": s.rnd.randint(20, 60), "стимулятор": 1,
                                                    "химикаты": 2})


def _beasts(s, lvl):
    s.dress(trees=5)
    for _ in range(1 + (lvl >= 7)):
        s.enemy("beast")


def _lizards(s, lvl):
    s.dress(trees=2, dry=30)
    s.scatter(["x_puddle"], 5)
    for _ in range(2):
        s.enemy("river_lizard")


def _mech(s, lvl):
    s.dress(trees=2)
    s.put("r_army_truck", 22, MID - 6)
    s.wreck_field(18, MID - 6, 34, MID + 6, 3)
    s.put("r_burning_rubble", 29, MID - 4)
    s.floor_decal("x_vd_ruts_h", 20, MID)
    s.floor_decal("x_vd_ruts_h", 26, MID + 1)
    s.enemy("mech_green", 24, MID - 2, 32, MID + 3)
    s.enemy("robot_skel")


def _caravan(s, lvl):
    s.dress(trees=3)
    s.put("r_camper", 20, MID - 5)
    s.put("r_awning", 24, MID + 2)
    s.camp(26, MID - 1, tents=1)
    s.put("crate", 22, MID + 4)
    s.put("pile_bags", 29, MID + 3)
    s.put("lantern_lit", 22, MID - 2)
    s.npc("caravan_trader", 22, MID - 2, 26, MID + 1)
    s.npc("caravan_guard", 27, MID - 3, 30, MID + 3)


def _robot_post(s, lvl):
    s.dress()
    s.npc("robot")


def _cache(s, lvl):
    s.dress()
    s.put("r_bones", 20, MID - 2)
    s.put("backpack", 24, MID + 2)
    s.put("crate_broken", 25, MID - 2)
    s.put("pile_bags", 19, MID + 2)
    s.floor_decal("x_vd_ruts_h", 17, MID)
    s.box("r_dumpster", 22, MID, "тележка каравана", {"крышки": s.rnd.randint(15, 35),
                                                     "патроны": s.rnd.randint(3, 8), "химикаты": 2, "бинт": 1})


def _dead_trailer(s, lvl):
    """Уникальная: трейлер Мэйбл — дневник и дробовик (один раз за игру)."""
    s.dress(trees=4)
    s.put("r_rv", 20, MID - 5)
    s.box("metal_chest", 24, MID - 1, "сундук Мэйбл", {"дневник Мэйбл": 1, "дробовик": 1, "дробь": 10})
    s.box("r_bones", 27, MID + 2, "останки у трейлера", {"ткань": 1})


# ---------------- особые встречи (как в Fallout 2): странные, смешные, один раз за игру
def _bridge(s, lvl):
    """Хранитель моста через пересохший каньон: три вопроса — или в пропасть."""
    s.dress(trees=1, dry=8, rocks=6)
    for y in range(0, H):
        if abs(y - MID) > 1:
            s.put("x_cliff", 21, y, check=False)
    for y in (MID - 1, MID, MID + 1):
        s.props.append(["x_planks", 21, y])             # настил поперёк каньона
    s.npcs.append(["bridge_keeper", 19, MID])
    s.box("metal_chest", 24, MID - 1, "сундук хранителя", {"граната «Аллилуйя»": 1, "крышки": 120})
    s.containers[-1]["requires"] = {"flag": "bridge_won", "msg": "Сундук прикован к мосту. Хранитель смотрит на вас."}


def _whale(s, lvl):
    s.dress(trees=0, dry=10, rocks=4)
    s.put("x_whale", 18, MID - 1)
    s.box("x_petunia", 25, MID + 2, "гондола метеозонда", {"записка из гондолы": 1})
    s.box("r_bones", 22, MID + 1, "туша кита", {"китовое мясо": 5, "амбра": 1})


def _police_box(s, lvl):
    s.dress(trees=2, dry=14, rocks=6)
    s.box("x_police_box", 22, MID - 1, "телефонная будка", {"отвёртка-камертон": 1})


def _saucer(s, lvl):
    s.dress(trees=0, dry=8, rocks=10)
    s.put("x_saucer", 18, MID - 2)
    s.box("r_bones", 23, MID + 1, "тело пришельца", {"звёздный разрядник": 1, "звёздная батарея": 24})


def _vault13(s, lvl):
    s.dress(trees=3, dry=16, rocks=8)
    s.box("r_bones", 22, MID, "скелет курьера Safe-Tec", {"фильтр-контроллер (Убежище 26)": 1, "накладная Safe-Tec": 1,
                                                          "крышки": 13})


def _cafe(s, lvl):
    """«Кафе несбывшихся надежд» (Fallout 2): закусочная, которой нет на картах. Странник в синем
    комбинезоне с «26» на спине помнит то, что случится через сорок лет; пёс в ошейнике ждёт не вас."""
    s.dress(trees=1, dry=6, rocks=4)
    s.put("r_shanty_big", 17, MID - 7)
    s.put("r_billboard", 27, MID - 7)
    s.put("campfire", 21, MID + 1)
    s.put("round_table_42", 24, MID + 2)
    s.put("stool_round_41", 23, MID + 3)
    s.put("stool_round_41", 26, MID + 3)
    s.put("lantern_lit", 19, MID - 3)
    s.put("lantern_lit", 28, MID - 3)
    s.npcs.append(["cafe_stranger", 20, MID - 1])
    s.npcs.append(["cafe_dog", 23, MID])


def _gunrunners(s, lvl):
    """Фургон «Стволовозов» (Fallout 1, Gun Runners): дорогое и сильное — не по руке, пока не вырос навык."""
    s.dress(trees=2)
    s.put("r_army_truck", 19, MID - 6)
    s.put("r_sandbag_row", 25, MID + 2)
    s.put("r_sandbag_row_b", 22, MID + 2)
    s.put("x_fire_barrel", 29, MID - 4, check=False)
    s.put("ammo_box", 21, MID - 4)
    s.put("ammo_box", 23, MID - 4)
    s.put("crate", 28, MID + 3)
    s.put("sign_stop", 17, MID + 3)
    s.npcs.append(["gun_runner", 22, MID - 1])
    s.npcs.append(["gun_runner_guard", 26, MID - 3])


def _punishers(s, lvl):
    """Каратели культа: герой слишком часто вставал у Единства на пути. Письмо брата Т. — на старшем."""
    s.dress(trees=3)
    s.put("r_car_wreck", 24, MID - 5)
    s.put("x_fire_barrel", 29, MID - 4, check=False)
    s.put("pile_rags", 27, MID + 2)
    for kind in ("cult_guard", "cultist", "cultist", "cult_guard"):
        s.enemy(kind, 22, MID - 5, W - 6, MID + 5)
    s.box("r_bones", 27, MID + 3, "сумка старшего карателя", {"письмо карателям": 1, "святая вода": 2,
                                                             "стимулятор": 1})


CULT_GRUDGES = ("blue_arrested", "robes_mayor", "robes_flee", "bell_blown", "bell_jammed", "bell_bos", "karl_home",
                "luis_free", "noa_ferried", "noa_stays", "lt_mayor", "cult_hostile", "brother_t_flees")


def _cult_angry(f, lv, reg):
    return not f.get("enc_punishers") and sum(1 for k in CULT_GRUDGES if f.get(k)) >= 2


# особые встречи: id → флаг «уже было» (сцена выпадает один раз)
SPECIALS = {"bridge": "enc_bridge", "whale": "enc_whale", "police_box": "enc_police_box", "saucer": "enc_saucer",
            "vault13": "enc_vault13", "cafe": "enc_cafe", "gunrunners": "enc_gunrunners",
            "punishers": "enc_punishers"}


def _once(enc_id):
    return lambda f, lv, reg: not f.get(SPECIALS[enc_id])


# вес, id, уровни [от, до], текст, сцена, условие (флаги, уровень, восток ли)
ENCOUNTERS = [
    (24, "rats", (1, 4), "Стая крысюков. Похоже, они тоже рады встрече.", _rats, None),
    (18, "mutants", (1, 5), "Мутанты-падальщики что-то доедают. Возможно, предыдущего путника.", _mutants, None),
    (16, "raiders", (2, 9), "Машины поперёк дороги, мешки с песком. Засада — и вас уже заметили.", _raiders, None),
    (12, "beetles", (2, 6), "Панцирный жук и его свита из крысюков греются на камнях.", _beetles, None),
    (14, "ferals", (3, 10), "У разбитого фургона бродят дикие гули. Один уже поднял голову.", _ferals, None),
    (10, "roaches", (1, 5), "Гора хлама шевелится. Это радтараканы. Много радтараканов.", _roaches, None),
    (12, "cult", (3, 12), "Патруль в белых балахонах. «Свет с тобой, путник», — говорит старший.", _cult,
     lambda f, lv, reg: f.get("seen_baker") and reg in ("mojave", "river", "nevada")),
    (10, "robots", (4, 12), "Довоенный пост: два робота-скелета всё ещё несут караул.", _robots, None),
    (8, "snipers", (4, 12), "Блик оптики на вышке. Снайперы. Голову ниже.", _snipers, None),
    (5, "golem", (1, 20), "Дюна впереди шевелится и встаёт. Это не дюна.", _golem, None),
    (6, "beasts", (3, 20), "Рогатая тварь роет землю и смотрит на вас. Очень внимательно.", _beasts, None),
    (10, "lizards", (4, 20), "У пересохшего русла греются речные ящеры. Пара голов поворачивается к вам.", _lizards,
     lambda f, lv, reg: reg == "river"),
    (3, "mech", (6, 20), "Лязг металла. Шагающая броня без опознавательных знаков идёт патрулём.", _mech, None),
    (9, "caravan", (1, 20), "Караван бродячего торговца сделал привал. Охранник машет рукой.", _caravan, None),
    (4, "robot", (1, 20), "Посреди пустоши стоит почтовый робот и терпеливо ждёт. Уже лет сто.", _robot_post,
     lambda f, lv, reg: not f.get("robot_done")),
    (7, "cache", (1, 20), "Брошенная тележка каравана. Караванщиков не видно. Может, оно и к лучшему.", _cache, None),
    (4, "trailer", (2, 20), "Ржавый трейлер у дороги. Дверь распахнута, внутри тихо.", _dead_trailer,
     lambda f, lv, reg: not f.get("mabel_found")),
    (2, "bridge", (3, 20), "Пересохший каньон и шаткий мост. У моста — старик в рваном плаще. «Стой! Ответь на три вопроса».",
     _bridge, _once("bridge")),
    (2, "whale", (2, 20), "Посреди пустыни лежит кит. Рядом — разбитая гондола метеозонда. Похоже, оба упали с неба.",
     _whale, _once("whale")),
    (2, "police_box", (4, 20), "Телефонная будка без проводов. Внутри звонит телефон — длинные довоенные гудки. На полу что-то тихо жужжит.",
     _police_box, _once("police_box")),
    (2, "saucer", (6, 20), "Воронка, и в ней — серебристый диск. Огоньки ещё мигают. Внутри никого. Почти никого.",
     _saucer, _once("saucer")),
    (2, "vault13", (2, 20), "У камня — скелет в куртке курьера Safe-Tec. Рядом — ящик с жёлтой «26» на крышке.",
     _vault13, _once("vault13")),
    (2, "cafe", (3, 20), "Посреди пустыни — закусочная с горящей вывеской «Вчерашние мечты». Вчера её здесь не было. "
     "Завтра, наверное, тоже не будет.", _cafe, _once("cafe")),
    (3, "gunrunners", (5, 20), "Армейский грузовик, мешки с песком, табличка: «СТВОЛОВОЗЫ. Скидок нет. Вопросов тоже».",
     _gunrunners, _once("gunrunners")),
    (12, "punishers", (4, 20), "Белые балахоны встают из-за машины. Без улыбок. «Брат Т. просил передать привет».",
     _punishers, _cult_angry),
]
ROADS = {"raiders", "caravan", "cache", "trailer", "mech"}


# у каждого региона карты мира свой характер: множители весов встреч (src/worldmap.region_at)
REGION_WEIGHTS = {
    "mojave": {"golem": 1.6, "beetles": 1.5, "rats": 1.2, "cult": 1.3, "lizards": 0},
    "socal": {"raiders": 1.6, "ferals": 1.8, "roaches": 1.4, "golem": 0.3, "caravan": 1.4, "lizards": 0},
    "nevada": {"robots": 2.2, "snipers": 2.0, "mech": 2.5, "raiders": 1.3, "golem": 0.5, "rats": 0.6,
               "lizards": 0},
    "river": {"lizards": 3.0, "golem": 0.3},
}


def roll(flags, level, region="mojave", rnd=random):
    mult = REGION_WEIGHTS.get(region, {})
    table = [e for e in ENCOUNTERS if e[2][0] <= level <= e[2][1] and (e[5] is None or e[5](flags, level, region))
             and mult.get(e[1], 1) > 0]
    return rnd.choices(table, weights=[e[0] * mult.get(e[1], 1) for e in table])[0]


def danger(enc_id):
    """Самый высокий уровень врага в сцене (для «обойти издалека»)."""
    from .location import ENEMY_DEFS
    kinds = {"golem": "sand_golem", "beasts": "beast", "lizards": "river_lizard", "mech": "mech_green",
             "snipers": "sniper", "robots": "robot_skel"}
    k = kinds.get(enc_id)
    return ENEMY_DEFS[k].get("level", 1) if k else 0


def make_encounter(flags, level=1, survival=20, region="mojave", rnd=random):
    if region in ("ocean", "island"):   # на острове и у воды — тихо (остров — отдельная история)
        return None, "Ветер с океана гонит песок. Никого."
    if region is True or region is False:   # старый вызов: east
        region = "river" if region else "mojave"
    _, enc_id, _lv, text, build, _cond = roll(flags, level, region, rnd)
    # следопыт замечает опасное заранее и обходит: шанс — Выживание/2 %
    if danger(enc_id) >= level + 3 and rnd.randint(1, 100) <= survival // 2:
        return None, f"Вы замечаете издалека: {text[0].lower() + text[1:]} Связываться не стоит — вы обходите стороной."
    s = Scene(rnd, road=enc_id in ROADS)
    if enc_id == "cult":
        build(s, level, flags.get("cult_hostile"))
    else:
        build(s, level)
    loc = Location(f"encounter:{enc_id}", d={"name": "Пустошь", "map": s.to_map(), "encounter": True})
    if enc_id == "punishers":
        for e in loc.enemies:
            e.hostile = True
            e.talk = None
    if enc_id == "cult" and flags.get("cult_hostile"):
        for e in loc.enemies:
            e.hostile = True
            e.talk = None
        text = "Патруль в белых балахонах. Старший узнаёт вас: «Это он! Огонь соединяет!»"
    if enc_id == "trailer":
        flags["mabel_found"] = True
    if enc_id in SPECIALS:
        flags[SPECIALS[enc_id]] = True
    return loc, text


# ------------------------------------------------------------ придорожные места (постоянные локации)
# В data/locations.json у такого места "scene": <id> и "discover": true — карта собирается один раз
# (seed по id локации), враги и обысканное запоминаются, как в любой локации.
def _spot_convoy(s, lvl):
    s.dress(trees=3, dry=16)
    for name, x, y in (("r_army_truck", 12, MID - 5), ("r_army_truck", 22, MID + 2), ("r_tanker", 30, MID - 6)):
        s.put(name, x, y)
    for x, y in ((16, MID), (26, MID - 3)):
        s.put("r_sandbag_row", x, y)
    s.put("r_burning_rubble", 20, MID - 6)
    s.put("r_burning_rubble", 33, MID + 3)
    s.wreck_field(10, MID - 7, 34, MID + 7, 2)
    for x, y in ((17, MID - 2), (24, MID + 1), (29, MID - 1)):
        s.floor_decal("x_vd_blood0", x, y)
    s.floor_decal("x_vd_ruts_h", 14, MID)
    s.floor_decal("x_vd_ruts_h", 27, MID + 1)
    s.put("crate_broken", 19, MID - 4)
    s.put("ammo_box", 25, MID + 4)
    s.box("ammo_box", 18, MID - 3, "армейский ящик", {"патроны": 14, "аптечка армейская": 1, "порох": 1})
    s.box("ammo_box", 28, MID + 4, "армейский ящик", {"дробь": 10, "граната": 1, "противогаз": 1})
    s.box("r_bones", 21, MID - 1, "останки солдата", {"жетон солдата": 1, "консервы": 1})
    for _ in range(2):
        s.enemy("robot_skel", 24, 3, W - 5, H - 4)


def _spot_caravan(s, lvl):
    s.dress(trees=4)
    for name, x, y in (("r_camper", 14, MID - 6), ("r_awning", 20, MID + 1), ("r_rv_b", 26, MID + 4)):
        s.put(name, x, y)
    s.camp(19, MID - 2, tents=2)
    s.put("crate", 23, MID + 3)
    s.put("pile_bags", 29, MID - 2)
    s.put("lantern_lit", 16, MID - 2)
    s.put("lantern_lit", 24, MID - 3)
    s.npc("caravan_trader", 17, MID - 3, 22, MID)
    s.npc("caravan_guard", 23, MID - 4, 28, MID + 1)
    s.box("crate", 25, MID - 4, "ящик каравана", {"чистая вода": 2, "консервы": 2, "сигареты": 1})


def _spot_farm(s, lvl):
    s.dress(trees=6, dry=10, rocks=6)
    for name, x, y in (("r_shack", 12, MID - 7), ("r_cabin_b", 20, MID - 7), ("r_barn", 28, MID - 8),
                       ("r_water_tower_b", 9, MID + 3)):
        s.put(name, x, y)
    for x in range(14, 30, 3):           # грядки — ряды сухих кустов за изгородью
        for y in range(MID + 2, MID + 7, 2):
            s.put("r_dry_bush", x, y)
    for x in range(13, 31, 2):           # изгородь вокруг огорода
        s.put("fence_picket", x, MID + 1, check=False)
    s.put("barrel_wood", 11, MID + 1)
    s.put("pile_bags", 27, MID + 1)
    s.put("lantern_lit", 21, MID - 3)
    s.box("r_barrels", 25, MID - 1, "бочка с зерном", {"консервы": 1, "вяленое мясо": 2})
    s.npc("farmer_miller", 16, MID - 2, 22, MID)
    for _ in range(4):
        s.enemy("radroach", 22, MID + 2, W - 6, H - 3)


def _spot_radio(s, lvl):
    s.dress(trees=2, rocks=14)
    s.put("r_derrick", 20, MID - 8)
    s.put("r_bunker_small", 24, MID - 4)
    s.put("r_water_tower_tall", 14, MID - 6)
    s.put("r_pole_wire", 17, MID - 2)
    s.put("r_pole_wire", 30, MID - 2)
    s.put("r_sandbag_row", 22, MID - 1)
    s.put("x_fire_barrel", 27, MID - 1, check=False)
    s.floor_decal("x_vd_sparks", 25, MID - 3)
    s.box("metal_chest", 22, MID + 1, "ящик радиста", {"рация": 1, "батарейки": 3, "крышки": 30, "таблица Морзе": 1})
    s.npcs.append(["radio_bot", 25, MID - 1])          # «Голос в эфире»: диктор у бункера просит позывной
    s.enemy("sniper", 26, 3, W - 4, MID - 3)
    s.enemy("raider_elite", 18, MID, 30, MID + 4)


def _spot_diner(s, lvl):
    s.dress(trees=3)
    s.put("r_shanty_big", 16, MID - 7)
    s.put("r_car_red", 24, MID - 1)
    s.put("r_billboard", 29, MID - 6)
    s.put("round_table_42", 20, MID + 3)
    s.put("stool_round_41", 19, MID + 4)
    s.put("stool_round_41", 22, MID + 4)
    s.put("lantern_lit", 18, MID - 3)
    s.put("pile_bottles", 14, MID + 2)
    s.floor_decal("x_vd_blood1", 17, MID - 1)
    s.box("r_dumpster", 26, MID + 3, "мусорный бак закусочной", {"консервы": 1, "энергетический батончик": 1})
    s.box("cabinet_small", 20, MID - 1, "касса", {"крышки": 45, "сигареты": 2})
    for _ in range(4):
        s.enemy("feral", 14, MID - 4, 28, MID + 5)


def _spot_saltlake(s, lvl):
    s.dress(trees=0, dry=6, rocks=26, dunes=4)
    s.outcrop(18, MID - 4)
    s.outcrop(30, MID + 3)
    s.enemy("sand_golem", 22, MID - 3, 28, MID + 3)
    s.box("r_bones", 27, MID - 6, "кости старателя", {"крышки": 70, "бинокль": 1, "стимулятор": 1})
    s.box("r_bones", 15, MID + 5, "кости в песке", {"батарейки": 2, "охотничий нож": 1})


def _spot_toll(s, lvl):
    s.dress(trees=2)
    for x, y in ((18, MID - 4), (18, MID + 2)):
        s.put("r_car_wreck", x, y)
    s.put("r_sandbag_row", 24, MID - 1)
    s.put("r_sandbag_row_b", 24, MID + 1)
    for x, y in ((22, MID - 3), (22, MID + 2), (31, MID - 4)):
        s.put("x_fire_barrel", x, y, check=False)
    s.put("ar_spikes", 16, MID - 1)
    s.put("ar_spikes", 16, MID + 1)
    s.put("r_tent_orange", 33, MID - 6)
    s.put("r_tent_low", 33, MID + 4)
    s.put("sign_stop", 14, MID + 3)
    s.box("r_barrels", 30, MID, "касса рейдеров", {"крышки": 60, "патроны": 10, "сигареты": 2})
    s.box("r_car_wreck", 14, MID + 4, "сожжённый фургон каравана", {"стрела Ордынцев": 1, "обрывок накладной": 1})
    for kind, role in (("raider", "cover"), ("raider", "runner"), ("raider_elite", "commander"), ("raider", "grenadier")):
        s.enemy(kind, 20, 3, W - 6, H - 4, role=role)   # застава рейдеров — отряд с ролями


SPOTS = {"convoy": (_spot_convoy, True), "caravan_camp": (_spot_caravan, True), "farm": (_spot_farm, False),
         "radio": (_spot_radio, False), "diner": (_spot_diner, True), "saltlake": (_spot_saltlake, False),
         "toll": (_spot_toll, True)}


def spot_map(loc_id, scene):
    """Карта придорожного места: та же сцена при каждом запуске (seed — по id локации)."""
    build, road = SPOTS[scene]
    s = Scene(random.Random(sum(map(ord, loc_id)) * 7919), road=road)
    build(s, 5)
    return s.to_map()
