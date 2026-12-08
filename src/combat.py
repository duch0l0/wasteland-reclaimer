"""
Пошаговый бой в духе Fallout 2.

Мир исследуется в реальном времени, но как только враг замечает игрока
(или игрок бьёт первым), игра переходит в пошаговый режим:
  - все участники встают на клетки сетки;
  - ходят по очереди, порядок — по Реакции (кто начал бой — ходит первым);
  - в свой ход тратят очки действия (ОД): шаг, удар/выстрел, прицельная атака, крафт;
  - шанс попасть = навык − КБ цели ± модификатор части тела − штраф за дальность;
  - стрелять можно только по линии огня (стены — укрытия);
  - критическое попадание умножает урон и калечит (глаза, ноги, руки, пах);
  - панцирь (armor) гасит урон везде, кроме уязвимых частей тела.
Бой заканчивается, когда враги в бою мертвы или игрок от них ушёл.
"""
import random
from collections import deque

import pygame

from . import settings as S
from . import creature_battle as battle
from .weapons import WEAPONS, RANGE_PENALTY_PER_TILE, shortfall, skill_of
from . import magazine as MAG
from . import weapon_fx
from . import ai_roles as ROLES

T = S.TILE

# hit — модификатор шанса попасть, crit — прибавка к шансу крита,
# mult — множитель урона при крите, effect — чем крит калечит цель.
BODY_PARTS = [
    {"id": "torso", "name": "торс",   "hit": 0,   "crit": 0,  "mult": 2.0, "effect": None},
    {"id": "head",  "name": "голова", "hit": -40, "crit": 20, "mult": 3.0, "effect": None},
    {"id": "eyes",  "name": "глаза",  "hit": -60, "crit": 35, "mult": 2.0, "effect": "blinded"},
    {"id": "arms",  "name": "руки",   "hit": -30, "crit": 10, "mult": 2.0, "effect": "crippled_arms"},
    {"id": "legs",  "name": "ноги",   "hit": -20, "crit": 10, "mult": 2.0, "effect": "crippled_legs"},
    {"id": "groin", "name": "пах",    "hit": -30, "crit": 15, "mult": 1.5, "effect": "skip_turn"},
]

# Сообщения о критах игрока. {name} — имя врага с заглавной буквы.
CRIT_TEXT = {
    "torso": ["{name} складывается пополам, как шезлонг с дефектом.",
              "Прямо в корпус! {name} на секунду вспоминает всю свою мутацию."],
    "head":  ["Звонко по голове! {name} слышит колокола, которых тут не было с войны.",
              "{name} получает по макушке так, что мысли вылетают. Обе."],
    "eyes":  ["Прямо в глаз! {name} теперь видит мир мутнее, чем обычно. Ослеплён.",
              "В глаза! {name} машет конечностями наугад. Ослеплён."],
    "arms":  ["Хруст! {name} больше не может толком замахнуться. Урон вдвое меньше.",
              "По конечности! {name} теперь дерётся без огонька. Урон вдвое меньше."],
    "legs":  ["Колено хрустит! {name} хромает и теряет 3 ОД в ход.",
              "По ногам! {name} ковыляет, как Гена после праздника. −3 ОД."],
    "groin": ["Ниже пояса. {name} замирает с выражением глубокой обиды и пропускает ход.",
              "{name} получает туда, куда не принято. Пропускает ход, думает о жизни."],
}
PLAYER_MISS_MELEE = ["Вы промахиваетесь. Воздух повержен.",
                     "Вы машете: {gun}. Цель не впечатлена.",
                     "Мимо. Цель делает вид, что так и было задумано."]
PLAYER_MISS_RANGED = ["Выстрел уходит в молоко.",
                      "Пуля свистит мимо. Где-то вдали вздрагивает консервная банка.",
                      "Мимо. {gun} обиженно щёлкает."]
PLAYER_MISS_ENERGY = ["Луч прожигает воздух. Пахнет озоном и разочарованием.",
                      "Мимо — на стене дымится оплавленное пятно.",
                      "{gun} шипит впустую."]
PLAYER_MISS_THROWN = ["Бросок уходит мимо и звякает о камни.", "Мимо. Придётся поискать, куда улетело."]
ENEMY_MISS_MELEE = ["{name} кусает воздух с большим энтузиазмом.",
                    "{name} промахивается и выглядит смущённым.",
                    "{name} бросается — и промахивается."]
ENEMY_MISS_RANGED = ["{name} стреляет — пуля уходит в молоко.",
                     "{name} палит мимо. Пустошь вздрагивает.",
                     "{name} стреляет, но попадает только в чью-то старую кастрюлю."]


# какими голосами кричат (звуки — assets/sounds: <набор>_attack / _hurt / _death)
VOICE = {"feral": "ghoul", "ghoul_runner": "ghoul", "rad_mutant": "ghoul", "mutant": "ghoul", "fizruk": "ghoul",
         "rat": "rat", "ratman": "rat", "ratman_boss": "rat", "radroach": "roach", "beetle": "beetle",
         "turret": "robot", "mech": "robot"}


def voice_of(ent):
    if getattr(ent, "ally", False):
        return "dog" if getattr(ent, "type_id", "dog") == "dog" else "human"
    return VOICE.get(getattr(ent, "type_id", None), "human")


def is_female(ent):
    """Пол жителя — только у населения с анкетой (src/ambient.py: персонаж «gender» m/f,
    ключ — ent.npc_id, он же остаётся у горожанина, ставшего врагом, src/game/crime.py).
    У зверей, роботов и мутантов из data/enemies.json пола в данных нет: поля gender/sex
    нет ни в enemies.json, ни у Enemy — только спрайт и имя, а они не признак (у рейдеров
    и бандитов листы безликие, «Мамочка» — мутант с голосом гуля)."""
    from . import ambient
    p = ambient.AMBIENT.get(getattr(ent, "npc_id", "") or "")
    return bool(p) and p.get("gender") == "f"


def death_voice_of(ent):
    """Ключ крика смерти: женщина-житель кричит human_death (файл human_death_female_1.ogg),
    все прочие — своим голосом вида (<набор>_death)."""
    v = voice_of(ent)
    if v == "human" and is_female(ent):
        return "human_death_female"
    return f"{v}_death"


def _cap(text):
    return text[:1].upper() + text[1:]


def tile_of(ent):
    return ent.rect.centerx // T, ent.rect.centery // T


def rect_pos_for_tile(ent, tile):
    """Позиция rect.topleft, при которой хитбокс стоит в клетке (как при спавне)."""
    return (tile[0] * T + (T - ent.rect.w) // 2, tile[1] * T + T - ent.rect.h - 2)


def tile_center(tile):
    return (tile[0] * T + T // 2, tile[1] * T + T // 2)


def has_los(level, a, b):
    """Прямая видимость между двумя точками: вдоль отрезка (шаг 6 px) нет клеток,
    закрывающих обзор. Клетки самих концов не считаются — стоящий у стены видит."""
    ax, ay = a
    bx, by = b
    ends = {(int(ax) // T, int(ay) // T), (int(bx) // T, int(by) // T)}
    steps = int(max(abs(bx - ax), abs(by - ay)) / 6) + 1
    checked = set()
    for i in range(1, steps):
        t = (int(ax + (bx - ax) * i / steps) // T, int(ay + (by - ay) * i / steps) // T)
        if t in ends or t in checked:
            continue
        checked.add(t)
        if level.blocks_sight(*t):
            return False
    return True


def chebyshev(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


SHOT_3D_MS = 220  # миг выстрела в клипах 3D-набора по умолчанию (tools/sprite3d/deaths.py), мс
BLAST_MS = 1100   # картинка взрыва (кадры assets/fx/combat/explosion)


class Combat:
    def __init__(self, game):
        self.game = game
        self.shake_ms, self.shake_amp = 0, 0    # тряска экрана: крит, взрыв (S.SCREEN_SHAKE)
        self.hitstop_ms = 0                    # стоп-кадр: на крите и убийстве мир замирает на миг
        self.sparks = []                       # искры: пуля по броне и по роботу
        self.active = False
        self.order = []
        self.turn_idx = 0
        self.round = 0
        self.busy_ms = 0
        self.pending_contact = None
        self.tweens = []
        self.floaters = []  # всплывающий текст над головами: урон, «мимо», «броня»
        self.tracers = []   # пули бочек и экшена (в пошаговом бою пули невидимы — см. shots)
        self.shots = []     # выстрелы и взмахи по профилю оружия (src/weapon_fx.py): вспышка, луч, сгусток, струя
        self.kicks = []     # отдача стрелка и отшатывание цели: смещение картинки на несколько px
        self.target = None
        self.aim_menu = False
        self.throws = []    # летящие гранаты/бутылки: взрываются по прилёте
        self.blasts = []    # вспышки взрывов (для картинки)

    # ------------------------------------------------------------ состояние
    @property
    def current(self):
        return self.order[self.turn_idx] if self.active else None

    def is_player_turn(self):
        return self.active and self.current is self.game.player

    def player_can_act(self):
        return self.is_player_turn() and self.busy_ms <= 0 and not self.tweens

    @staticmethod
    def is_ally(e):
        return getattr(e, "ally", False)

    def enemies_in_combat(self):
        return [e for e in self.order if e is not self.game.player and not self.is_ally(e) and e.alive]

    def allies_in_combat(self):
        return [e for e in self.order if self.is_ally(e) and e.alive]

    def _party_here(self):
        from .companion import party
        if getattr(self.game, "ring", None):     # на ринге — один на один
            return []
        return [c for c in party(self.game) if c.alive and not c.down]

    def _party_all(self):
        from .companion import party
        return party(self.game)

    def _dist(self, a, b):
        return pygame.Vector2(a.rect.center).distance_to(b.rect.center)

    def los(self, a, b):
        return has_los(self.game.level, a.rect.center, b.rect.center)

    def enemy_notices_player(self, enemy):
        p = self.game.player
        if getattr(enemy, "hidden", False):
            return ROLES.ambush_check(self, enemy)
        return enemy.hostile and self._dist(enemy, p) <= enemy.aggro and self.los(enemy, p)

    # ------------------------------------------------------ начало и конец
    def start(self, player_first):
        g = self.game
        p = g.player
        enemies = [e for e in g.enemies if e.alive and self.enemy_notices_player(e)]
        if player_first:
            # напасть первым можно на любого, кого видишь в пределах досягаемости оружия
            reach = max(WEAPONS[p.weapon]["range"] * T, 4 * T)
            enemies += [e for e in g.enemies if e.alive and e not in enemies
                        and self._dist(e, p) <= reach and self.los(e, p)]
        if not enemies:
            return False
        for e in list(enemies):
            if not e.hostile:  # напали на нейтрального — вся его фракция теперь враждебна
                g.make_hostile(e.faction)
            enemies += [m for m in self._pack_of(e) if m not in enemies]
        enemies += [e for e in g.enemies if e not in enemies and self.hears_fight(e)]
        MAG.reload(g)                 # до боя успели дозарядиться
        self.active = True
        self.round = 1
        self.tweens.clear()
        self.pending_contact = None
        self.busy_ms = 0
        self.aim_menu = False
        g.craft_open = False
        allies = self._party_here()
        enemies = [e for e in enemies if not getattr(e, "hidden", False)]   # затаившиеся не выдают себя
        self.squad_size, self.half_lost, self.focus = len(enemies), False, None
        if player_first:  # напал сам — ходишь первым, спутник сразу за тобой
            self.order = [p] + allies + enemies
        else:             # заметили тебя — очередь по Реакции
            self.order = sorted([p] + allies + enemies, key=lambda f: -f.sequence)
        for e in [e for e in enemies if getattr(e, "ambusher", False)]:   # засада бьёт первой
            e.ambusher = False
            self.order.remove(e)
            self.order.insert(0, e)
        for f in self.order:
            self._snap_to_grid(f)
            if f is not p:
                f.anim.set_action("idle")
        g.log("— БОЙ! —" if player_first else f"{_cap(enemies[0].name)} замечает вас. — БОЙ! —")
        g.audio.play("combat_start")
        g.audio.play_combat_music()   # боевая музыка; после боя вернётся музыка локации
        self.target = None
        self.turn_idx = 0
        self._begin_turn()
        return True

    def _pack_of(self, enemy):
        """Сородичи рядом (стая, рейдеры одного лагеря) поднимаются вместе."""
        return [e for e in self.game.enemies
                if e.alive and e is not enemy and e.hostile
                and (e.type_id == enemy.type_id or (e.faction and e.faction == enemy.faction)
                     or (e.pack and e.pack == enemy.pack))
                and chebyshev(tile_of(e), tile_of(enemy)) <= 5]

    def end(self, reason):
        self.pending_contact = None
        self.active = False
        self.order = []
        self.target = None
        self.aim_menu = False
        self.tweens.clear()
        self.game.player.ap = self.game.player.max_ap
        MAG.reload(self.game)         # бой кончился — перезарядиться можно не спеша
        self.game.log(reason)
        self.game.audio.play("combat_end")
        self.game.audio.end_combat_music()   # обратно музыка локации (тот ключ, что был)

    def _snap_to_grid(self, ent):
        """Ставит бойца в ближайшую свободную проходимую клетку."""
        taken = {tile_of(o) for o in self._obstacles() if o is not ent}
        start = tile_of(ent)
        q, seen = deque([start]), {start}
        while q:
            c = q.popleft()
            if self._walkable(c) and c not in taken:
                ent.rect.topleft = rect_pos_for_tile(ent, c)
                return
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + d[0], c[1] + d[1])
                if n not in seen and 0 <= n[0] < self.game.level.width and 0 <= n[1] < self.game.level.height:
                    seen.add(n)
                    q.append(n)

    # --------------------------------------------------------------- ходы
    def _begin_turn(self):
        ent = self.current
        ent.ap = ent.max_ap
        if not ent is self.game.player and not self.is_ally(ent):
            ent.fired = False
        ROLES.begin_turn(self, ent)
        if self._tick_dots(ent):   # яд или огонь добили — ход следующему
            self.busy_ms = S.COMBAT_ATTACK_MS
            if self.active and self.game.player.alive:
                self._advance()
            return
        if ent is self.game.player:
            ent.free_steps = 2 if ent.perk_rank("bonus_move") else 0
            if getattr(self.game, "ring", None) and self.game.ring_turn():   # договорился лечь — лёг
                return
            self._check_new_enemies()
            if not self._still_threatened():
                self.end("Враги потеряли вас из виду. Бой окончен.")
                return
            if self.target not in self.enemies_in_combat():
                self.target = self._nearest_enemy()
        else:
            ent.retreated = False
        if ent.skip_turns > 0:
            ent.skip_turns -= 1
            self.game.log(f"{_cap(ent.name)} всё ещё приходит в себя и пропускает ход."
                          if ent is not self.game.player else "Вы приходите в себя и пропускаете ход.")
            self.busy_ms = S.COMBAT_ATTACK_MS
            ent.ap = 0
            if ent is self.game.player:
                ent.free_steps = 0

    def end_turn(self):
        self.aim_menu = False
        if not self.active:
            return
        if not self.enemies_in_combat():
            self.end("Бой окончен. Пустошь снова тиха.")
            return
        self._advance()

    def _advance(self):
        if not self.enemies_in_combat():
            self.end("Бой окончен. Пустошь снова тиха.")
            return
        for _ in range(len(self.order)):
            self.turn_idx = (self.turn_idx + 1) % len(self.order)
            if self.turn_idx == 0:
                self.round += 1
                self.game.crime_reinforce(self.round)
            if self.current.alive:
                break
        self._begin_turn()

    HEARING = 20 * T   # на шум боя сбегаются враждебные той же фракции, даже из-за угла

    def hears_fight(self, e):
        return (e.alive and e.hostile and e.faction is not None and e.faction != "ally"
                and self._dist(e, self.game.player) <= self.HEARING)

    def _check_new_enemies(self):
        for e in self.game.enemies:
            if e.alive and e not in self.order and (self.enemy_notices_player(e) or self.hears_fight(e)):
                rush = not self.enemy_notices_player(e)          # не видит, а услышал — сбегается бегом
                for m in [e] + self._pack_of(e):
                    if m not in self.order:
                        self._snap_to_grid(m)
                        self.order.append(m)
                        m.ap = m.max_ap
                        m.rushing = rush
                self.game.log(f"{_cap(e.name)} присоединяется к драке.")

    def _still_threatened(self):
        """Враг, уже вступивший в бой, не теряет игрока за углом — только если
        тот ушёл далеко (дальше, чем радиус, на котором враг замечает, — иначе
        бой бы начинался и заканчивался каждый кадр)."""
        p = self.game.player
        reach = max(WEAPONS[p.weapon]["range"] * T, 4 * T)   # а пока герой сам достаёт врага — бой идёт
        return any(self._dist(e, p) <= e.aggro * 1.5 or (self._dist(e, p) <= reach and self.los(e, p))
                   for e in self.enemies_in_combat())

    def _nearest_enemy(self):
        enemies = self.enemies_in_combat()
        if not enemies:
            return None
        p = tile_of(self.game.player)
        return min(enemies, key=lambda e: chebyshev(p, tile_of(e)))

    # ------------------------------------------------------------ движение
    def _walkable(self, tile):
        return not self.game.level.is_wall(*tile)

    def _obstacles(self):
        g = self.game
        return ([g.player] + [e for e in g.enemies if e.alive] + list(g.npcs)
                + [c for c in self._party_all() if c.alive])

    def _occupied(self, except_ent=None):
        return {tile_of(o) for o in self._obstacles() if o is not except_ent}

    def _can_pay_step(self, ent):
        return ent.ap >= S.AP_MOVE or (ent is self.game.player and ent.free_steps > 0)

    def try_step(self, ent, dx, dy, run=False):
        """Шаг на клетку. run — бегом: клетка проходится быстрее, клип бега (если есть); ОД те же."""
        if not self._can_pay_step(ent):
            return False
        if dx:
            ent.facing_left = dx < 0
        ent.anim.face(dx, dy)
        cur = tile_of(ent)
        nxt = (cur[0] + dx, cur[1] + dy)
        if not self._walkable(nxt) or nxt in self._occupied(except_ent=ent):
            return False
        if ent is self.game.player and ent.free_steps > 0:
            ent.free_steps -= 1
        else:
            ent.ap -= S.AP_MOVE
        self.tweens.append({"ent": ent, "from": pygame.Vector2(ent.rect.topleft),
                            "to": pygame.Vector2(rect_pos_for_tile(ent, nxt)), "t": 0,
                            "ms": S.COMBAT_RUN_STEP_MS if run else S.COMBAT_STEP_MS})
        fb = ent.anim.frames_by_action
        ent.anim.set_action("run" if run and ("run_down" in fb or "run" in fb) else "walk")
        if ent is self.game.player or self.is_ally(ent):
            ROLES.overwatch_react(self, ent, nxt)          # шагнул в сектор пулемётчика
        return True

    def find_path(self, ent, done, max_len=None):
        """BFS по свободным клеткам до первой, где done(tile) истинно.
        Список клеток пути без стартовой ([] — уже на месте, None — не дойти). max_len — не дальше стольких шагов."""
        start = tile_of(ent)
        blocked = self._occupied(except_ent=ent)
        q, prev = deque([start]), {start: None}
        depth = {start: 0}
        while q:
            c = q.popleft()
            if max_len is not None and depth[c] > max_len:
                continue
            if done(c):
                path = []
                while c != start:
                    path.append(c)
                    c = prev[c]
                return path[::-1]
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + d[0], c[1] + d[1])
                if n not in prev and self._walkable(n) and n not in blocked:
                    prev[n] = c
                    depth[n] = depth[c] + 1
                    q.append(n)
        return None

    def _path_next_step(self, ent, goal_ent, done=None):
        """Первый шаг (dx, dy) к цели; done(tile) — «сюда достаточно дойти»
        (по умолчанию — вплотную к цели). None — идти некуда."""
        goal = tile_of(goal_ent)
        path = self.find_path(ent, done or (lambda c: chebyshev(c, goal) == 1))
        if not path:
            return None
        start = tile_of(ent)
        return (path[0][0] - start[0], path[0][1] - start[1])

    # --------------------------------------------------------------- атака
    def profile(self, ent):
        """Чем атакует боец: дальний ли бой, дальность, цена в ОД, навык, урон."""
        p = self.game.player
        if ent is p:
            w = WEAPONS[p.weapon]
            short = shortfall(p, p.weapon)        # не дорос до ствола — он не слушается
            skill = skill_of(p, p.weapon) - 2 * short
            if w["ranged"]:
                single = (MAG.mode(p) == "single" or (short and len(MAG.modes(p.weapon)) > 1)) and w.get("burst", 1) > 1   # автомат одиночным (не по руке — только им)
                drill = p.perk_rank("burst_master") if w.get("burst", 1) > 1 and not single else 0   # перк автоматчика
                heavy_pen = 1 if short and w.get("skill") == "heavy" else 0
                return {"ranged": True, "range": w["range"], "ap": w["ap"] - drill + heavy_pen - (1 if single else 0),
                        "skill": skill, "damage": w["damage"], "ammo": w["ammo"], "mag": MAG.size(p.weapon),
                        "burst": 1 if short or single else w.get("burst", 1),
                        "recoil": max(0, w.get("recoil", 0) - 6 * drill),
                        "aim": True if single else w.get("aim", True), "pierce": w.get("pierce", 0), "blast": w.get("blast"),
                        "fire": w.get("fire", 0),
                        "falloff": w.get("falloff", 0), "close_bonus": w.get("close_bonus", 0)}
            return {"ranged": False, "range": 1, "ap": w["ap"], "skill": skill,
                    "damage": p.damage, "ammo": None}
        ranged = ent.ai in ("ranged", "turret")
        return {"ranged": ranged, "range": ent.range if ranged else 1,
                "ap": S.AP_ATTACK + (1 if ranged else 0), "skill": ent.skill,
                "damage": ent.damage, "ammo": None, "burst": getattr(ent, "burst", 1),
                "recoil": 10, "aim": True, "falloff": 0, "close_bonus": 0}

    def attack_cost(self, ent, part_idx=0):
        return self.profile(ent)["ap"] + (1 if part_idx else 0)

    def _has_round(self, ent, prof):
        """Есть чем выстрелить: патрон в магазине (игрок) или в рюкзаке (метательное)."""
        if not prof.get("ammo"):
            return True
        if prof.get("mag") and ent is self.game.player:
            return MAG.loaded(ent) > 0
        return self.game.inventory.has(prof["ammo"])

    def _spend_round(self, ent, prof):
        if not prof.get("ammo"):
            return
        if prof.get("mag") and ent is self.game.player:
            MAG.take(ent)
        else:
            self.game.inventory.remove(prof["ammo"], 1)

    def player_reload(self):
        """Перезарядка в бою: S.AP_RELOAD ОД. True — перезарядились."""
        g, p = self.game, self.game.player
        if not self.player_can_act():
            return False
        cap = MAG.size(p.weapon)
        if not cap:
            g.log("Это оружие не перезаряжают.")
            return False
        if MAG.loaded(p) >= cap:
            g.log("Магазин и так полон.")
            return False
        if not MAG.spare(g):
            g.log(f"Патронов нет: {WEAPONS[p.weapon]['ammo']} кончились.")
            return False
        if p.ap < S.AP_RELOAD:
            g.log(f"Не хватает ОД: перезарядка стоит {S.AP_RELOAD}.")
            return False
        p.ap -= S.AP_RELOAD
        n = MAG.reload(g)
        g.log(f"Перезарядка: +{n}, в магазине {MAG.loaded(p)}/{cap}.")
        snd = "sg_reload" if WEAPONS[p.weapon]["ammo"] == "дробь" else \
            "ar_reload" if WEAPONS[p.weapon].get("burst", 1) > 1 or WEAPONS[p.weapon]["skill"] == "heavy" else "pistol_reload"
        g.audio.play(snd, g.cam.p(*p.rect.center)[0])
        self.busy_ms = S.COMBAT_ATTACK_MS
        return True

    def can_attack(self, attacker, defender):
        """(можно ли, причина — если нельзя)."""
        prof = self.profile(attacker)
        dist = chebyshev(tile_of(attacker), tile_of(defender))
        if not prof["ranged"]:
            return (dist == 1, "подойдите вплотную")
        if not self._has_round(attacker, prof):
            return (False, "магазин пуст" if prof.get("mag") and MAG.spare(self.game) else "нет патронов")
        if dist > prof["range"]:
            return (False, "далеко")
        if dist > 1 and not self.los(attacker, defender):   # в упор (соседняя клетка) — всегда: кто бьёт, того и стреляют
            return (False, "нет линии огня")
        return (True, "")

    def hit_chance(self, attacker, defender, part_idx=0):
        prof = self.profile(attacker)
        part = BODY_PARTS[part_idx]
        aim = part["hit"]
        if aim < 0 and attacker is self.game.player and attacker.perk_rank("sniper"):
            aim //= 2   # перк «Снайпер»
        chance = prof["skill"] - self.defense(defender) + aim - (25 if attacker.blinded else 0)
        chance += ROLES.hit_bonus(self, attacker, defender)
        if getattr(attacker, "aimed_shot", False):
            chance += 30                                  # снайпер целился целый ход
        if prof["ranged"]:
            dist = chebyshev(tile_of(attacker), tile_of(defender))
            # Эффективная дистанция: до половины дальности оружия стрельба точная, дальше
            # −4% за клетку. Раньше штраф шёл с первой клетки, и пистолет на 6 клетках давал
            # 20-24% — бой превращался в двадцать раундов промахов.
            free = max(1, int(prof["range"]) // 2)
            chance -= RANGE_PENALTY_PER_TILE * max(0, dist - free)
            if prof.get("close_bonus") and dist <= 2:   # дробь вплотную — разлёт сам находит цель
                chance += prof["close_bonus"]
            if self.in_cover(attacker, defender):
                chance -= self.COVER_PENALTY
        return max(S.HIT_CHANCE_MIN, min(S.HIT_CHANCE_MAX, chance))

    COVER_PENALTY = 25      # укрытие — главный тактический козырь; ранние враги его не ищут (см. _enemy_ranged)

    def in_cover(self, attacker, defender):
        """Цель за низким укрытием (мешки, ящики, бочки) или за щитоносцем со стороны стрелка."""
        if self.cover_between(tile_of(attacker), tile_of(defender)):
            return True
        return chebyshev(tile_of(attacker), tile_of(defender)) > 1 and ROLES.shields_cover(self, tile_of(attacker), defender)

    def cover_between_ents(self, attacker, defender):
        return self.in_cover(attacker, defender)

    def cover_between(self, att_tile, def_tile):
        """Клетка def_tile прикрыта от стрелка в att_tile: соседняя клетка в его сторону непроходима,
        но обзор не закрывает (мешки, ящики, бочки, машины)."""
        (ax, ay), (dx, dy) = att_tile, def_tile
        if chebyshev((ax, ay), (dx, dy)) <= 1:
            return False
        sx = (ax > dx) - (ax < dx)
        sy = (ay > dy) - (ay < dy)
        lv = self.game.level
        for t in {(dx + sx, dy + sy), (dx + sx, dy), (dx, dy + sy)} - {(dx, dy)}:
            if lv.is_wall(*t) and not lv.blocks_sight(*t) and not lv.is_exit(*t):
                return True
        return False

    def defense(self, ent):
        """КБ бойца; у игрока — с надетой бронёй."""
        if ent is self.game.player:
            return ent.armor_class
        return ent.ac

    def crit_chance(self, attacker, part_idx=0):
        return S.BASE_CRIT_CHANCE + BODY_PARTS[part_idx]["crit"] + attacker.crit_bonus

    def armor_blocks(self, defender, part_idx):
        return defender.armor if BODY_PARTS[part_idx]["id"] not in defender.weak_parts else 0

    def attack(self, attacker, defender, part_idx=0):
        prof = self.profile(attacker)
        prof["fx"] = weapon_fx.for_entity(attacker, self.game.player)
        if not prof.get("aim", True):
            part_idx = 0   # очередью не прицелиться в глаз
        cost = self.attack_cost(attacker, part_idx)
        ok, _ = self.can_attack(attacker, defender)
        if attacker.ap < cost or not ok:
            return False
        attacker.ap -= cost
        attacker.fired = True
        attacker.facing_left = defender.rect.centerx < attacker.rect.centerx
        attacker.anim.face(defender.rect.centerx - attacker.rect.centerx,
                           defender.rect.centery - attacker.rect.centery)
        if attacker is self.game.player:
            attacker.play_attack("shoot" if prof["ranged"] else "melee")
        else:
            attacker.anim.play_once("attack_ranged" if prof["ranged"] else "attack_melee") \
                or attacker.anim.play_once("attack")
        self.busy_ms = S.COMBAT_ATTACK_MS
        sx = self.game.cam.p(*attacker.rect.center)[0]
        audio = self.game.audio
        # 3D-набор: выстрел в клипе не сразу (вскинул — выстрел в 0.22 с, винтовка — 0.45 с; meta contact) —
        # вспышка, звук и попадание ждут этот миг; очередь — с шагом анимации 0.08 с
        shot_ms, step_ms = 0, 110
        if prof["ranged"] and battle.actor_id(attacker):
            shot_ms = max(0, getattr(attacker.anim.frames(), "contact_ms", SHOT_3D_MS) - self.BULLET_DELAY)
            step_ms = 80
        if prof["ranged"]:
            audio.play(self._shot_sound(attacker, prof["fx"]), sx, delay_ms=shot_ms + self.BULLET_DELAY if shot_ms else 0)
        else:  # удар звучит в момент удара, а не замаха
            growl = f"{voice_of(attacker)}_attack"
            if attacker is not self.game.player and audio.has(growl):
                audio.play(growl, sx, volume=0.8)
            audio.play("melee", sx, delay_ms=battle.contact_ms(attacker) if battle.actor_id(attacker) else 100, volume=1.0 if attacker is self.game.player else 0.7)
        self._spend_round(attacker, prof)
        if prof.get("blast"):   # ракета: летит к цели и рвётся (промах — рядом с ней)
            tile = tile_of(defender)
            if random.randint(1, 100) > self.hit_chance(attacker, defender):
                tile = (tile[0] + random.choice((-1, 1)), tile[1] + random.choice((-1, 0, 1)))
            a = pygame.Vector2(attacker.rect.centerx, attacker.rect.top + 20)
            b = pygame.Vector2(tile_center(tile))
            self.throws.append({"from": a, "to": b, "tile": tile, "t": 0, "kind": prof["blast"], "by": attacker,
                                "dur": 200 + int(a.distance_to(b) * 0.25)})
            return True
        impact_ms = 140  # когда удар «доходит» до цели: вздрагивание, кровь, звук попадания
        if battle.actor_id(attacker) and not prof["ranged"]:
            impact_ms = battle.contact_ms(attacker)
            self.pending_contact = (impact_ms, attacker, defender, part_idx, prof)
            fr = attacker.anim.frames()
            self.busy_ms = len(fr) * getattr(fr, "frame_ms", attacker.anim.frame_ms)
            return True
        if prof["ranged"]:
            impact_ms = self._fire_bullet(attacker, defender, extra_delay=shot_ms, fx=prof["fx"],
                                          burst_i=0 if prof.get("burst", 1) > 1 else None)
        self._resolve_hit(attacker, defender, part_idx, prof, impact_ms)
        for i in range(1, prof.get("burst", 1)):   # очередь: каждая пуля — свой бросок, отдача копится
            if not defender.alive or not self._has_round(attacker, prof):
                break
            self._spend_round(attacker, prof)
            impact = self._fire_bullet(attacker, defender, extra_delay=shot_ms + i * step_ms, fx=prof["fx"], burst_i=i)
            self.game.audio.play(self._shot_sound(attacker, prof["fx"]), sx,
                                 delay_ms=(shot_ms + self.BULLET_DELAY if shot_ms else 0) + i * step_ms)
            self._resolve_hit(attacker, defender, part_idx, prof, impact, penalty=i * prof.get("recoil", 0))
        return True

    def _shot_sound(self, attacker, fx=None):
        own = fx and fx.get("shot")                  # свой звук оружия (лазер, плазма, огнемёт…), если он записан
        if own and (attacker is self.game.player or getattr(attacker, "fx", None)) and self.game.audio.has(own):
            return own
        if attacker is self.game.player:
            return {"pistol": "shot_pipe", "shotgun": "sg_shot", "sawedoff": "sg_shot", "combat_shotgun": "sg_shot",
                    "beauty": "sg_shot", "assault": "ar_shot", "smg": "ar_shot", "lmg": "ar_shot",
                    "minigun": "ar_shot", "mommy": "ar_shot"}.get(self.game.player.weapon, "shot")
        return "shot_turret" if getattr(attacker, "ai", "") == "turret" else "shot_enemy"

    def _resolve_hit(self, attacker, defender, part_idx, prof, impact_ms, penalty=0):
        """Один выстрел или удар: попал ли, урон, броня, крит, реакция и сообщения."""
        self._float_delay = impact_ms
        try:
            return self._resolve_hit_now(attacker, defender, part_idx, prof, impact_ms, penalty)
        finally:
            self._float_delay = 0

    def _resolve_hit_now(self, attacker, defender, part_idx, prof, impact_ms, penalty=0):
        part = BODY_PARTS[part_idx]
        is_player = attacker is self.game.player
        ally_attacks = self.is_ally(attacker)
        name = _cap(attacker.name)
        if not prof["ranged"]:                                # след взмаха — и при промахе, и при попадании
            self._swing(attacker, defender, prof.get("fx") or {}, impact_ms)
        if random.randint(1, 100) > self.hit_chance(attacker, defender, part_idx) - penalty:
            if battle.actor_id(attacker):
                attacker.anim.play_once("miss")
                attacker.anim.index = battle.contact_ms(attacker) // getattr(attacker.anim.frames(), "frame_ms",
                                                                    attacker.anim.frame_ms)
            self.game.audio.play("miss", self.game.cam.p(*defender.rect.center)[0], delay_ms=impact_ms, volume=0.6)
            if ally_attacks:
                self.game.log(f"{name} щёлкает зубами — мимо.")
                self._float(defender, "мимо", (200, 200, 190))
                self._react(defender, attacker, "dodge", impact_ms)
                return
            if is_player:
                w = WEAPONS[attacker.weapon]
                pool = (PLAYER_MISS_MELEE if not prof["ranged"] else PLAYER_MISS_THROWN if w.get("thrown")
                        else PLAYER_MISS_ENERGY if w.get("skill") == "energy" else PLAYER_MISS_RANGED)
                text = random.choice(pool)
            else:
                text = random.choice(ENEMY_MISS_RANGED if prof["ranged"] else ENEMY_MISS_MELEE)
            self.game.log(text.format(name=name, gun=self.game.weapon_name()))
            self._float(defender, "мимо", (200, 200, 190))
            if prof["ranged"] and self.shots:  # промах — снаряд уходит мимо цели и бьёт в землю за ней
                b = self.shots[-1]
                d = (b["to"] - b["from"])
                if d.length():
                    perp = pygame.Vector2(-d.y, d.x).normalize() * random.choice((-18, 18))
                    b["to"] = b["to"] + d.normalize() * 120 + perp
                    b["miss"] = True
            self._react(defender, attacker, "dodge", impact_ms)
            return

        dmg = random.randint(max(1, prof["damage"] - 2), prof["damage"] + 2)
        if prof.get("falloff"):   # дробь рассеивается: дальше двух клеток урон падает
            dist = chebyshev(tile_of(attacker), tile_of(defender))
            dmg = max(1, round(dmg * max(0.35, 1 - prof["falloff"] * max(0, dist - 1))))
            if dist <= 1 and is_player and attacker.perk_rank("point_blank"):
                dmg = round(dmg * 1.3)
        if attacker.crippled_arms:
            dmg = max(1, dmg // 2)
        if getattr(attacker, "aimed_shot", False):
            dmg = round(dmg * 1.5)                            # выцеленный выстрел снайпера
        crit = random.randint(1, 100) <= self.crit_chance(attacker, part_idx)
        if crit:
            dmg = int(dmg * part["mult"])
        armor = 0 if crit else self.armor_blocks(defender, part_idx)  # крит находит щель в панцире
        if prof.get("pierce"):   # луч прожигает пластины: часть брони не работает
            armor = int(armor * (1 - prof["pierce"]))
        if is_player:
            armor = max(0, armor - 3 * attacker.perk_rank("armor_piercer"))
        absorbed = min(dmg, armor)
        dmg -= absorbed
        if absorbed and (getattr(defender, "robot", False) or absorbed >= dmg):
            self.game.audio.play(random.choice(("armor_hit", "armor_ricochet")), self.game.cam.p(*defender.rect.center)[0], delay_ms=impact_ms, volume=0.8)
            self.spark(defender, attacker, 10 if absorbed >= dmg else 6)   # звяк: броня приняла удар
            if dmg <= 0:
                self._float(defender, "звяк", (200, 210, 225))
        defender.apply_damage(dmg)
        if crit and dmg > 0:
            self.game.audio.play("crit", self.game.cam.p(*defender.rect.center)[0], delay_ms=impact_ms)
        if crit and dmg > 0:                                   # крит чувствуется: экран вздрагивает, мир на миг замирает
            self.shake(140, 3)
            self.hitstop(70)
            heavy = (not prof["ranged"] and prof["damage"] >= 12) or (prof.get("close_bonus")
                                                                      and chebyshev(tile_of(attacker), tile_of(defender)) <= 1)
            if heavy and defender.alive:
                self.knockback(defender, tile_of(attacker))
        elif not defender.alive and is_player:
            self.hitstop(50)
        if not defender.alive and getattr(self.game, "ring", None) and self.game.ring_ko(defender):
            self._float(defender, "НОКАУТ!", (255, 220, 90))
            return
        if not defender.alive:
            variant = battle.fatal_variant(defender, getattr(attacker,"weapon","") or "", part["id"], prof, crit,
                                           attacker)
            battle.death(defender, variant, impact_ms, attacker.rect.center)
        elif dmg > 0:
            heavy = battle.actor_id(defender) and (crit or dmg*4 >= defender.max_hp)
            self._react(defender, attacker, "hit_heavy" if heavy else "hit", impact_ms)
        elif battle.actor_id(defender)=="beetle":
            self._react(defender, attacker, "ricochet", impact_ms)
        fx = prof.get("fx") or {}
        if dmg > 0:
            self.kick(defender, attacker, fx.get("stagger", 4) * (1.6 if crit else 1), impact_ms)
            if not prof["ranged"] and impact_ms == 0 and fx.get("hitstop"):
                self.hitstop(fx["hitstop"])                   # удар «вязнет» в цели
            if not prof["ranged"] and fx.get("shake"):
                self.shake(*fx["shake"])
        if dmg > 0:  # звук попадания — вместе с вздрагиванием цели
            dx_ = self.game.cam.p(*defender.rect.center)[0]
            own = fx.get("hit")
            snd = own if own and self.game.audio.has(own) else ("hit_bullet" if prof["ranged"] else "hit")
            self.game.audio.play(snd, dx_, delay_ms=impact_ms)
            self._cry(defender, dx_, impact_ms + 60)
        if dmg > 0 and not getattr(defender, "robot", False):  # кровь; от выстрела — ещё и ошмётки
            self.game.gore.hit(self.game.level, defender.rect, attacker.rect.center,
                               "ranged" if prof["ranged"] else "melee", crit=crit, kill=not defender.alive,
                               delay_ms=impact_ms, target=defender)
        if dmg > 0 and defender.alive and prof.get("fire"):   # огнемёт: цель горит
            self._add_dot(defender, "fire", prof["fire"], 3)
        if dmg > 0 and defender.alive and not getattr(defender, "robot", False):
            if getattr(attacker, "poison", 0):
                self._add_dot(defender, "poison", attacker.poison, 3)
            if getattr(attacker, "rads", 0) and defender is self.game.player:
                was = defender.rads
                defender.add_rads(attacker.rads)
                if defender.rads // 100 > was // 100:   # каждые 100 рад — внятное предупреждение
                    self.game.log(f"Счётчик Гейгера захлёбывается: {defender.rads} рад — максимум HP упал на "
                                  f"{defender.rads // 10}. Отступите и выпейте антирадин.")
                self.game.audio.play("geiger")
                self._float(defender, f"+{attacker.rads} рад", (140, 230, 90))
        if dmg == 0:
            self._float(defender, "броня", (150, 170, 200))
        else:
            self._float(defender, f"-{dmg}" + ("!" if crit else ""),
                        (255, 220, 90) if crit else (230, 80, 60))

        if ally_attacks:
            self.game.log(f"{name} {attacker.hit_verb} ({defender.name}): {dmg} урона" + (" — КРИТ!" if crit else "."))
            if not defender.alive:
                self.game.on_enemy_killed(defender)
                if self.target is defender:
                    self.target = self._nearest_enemy()
        elif self.is_ally(defender):
            crit_note = " — КРИТ!" if crit else ""
            self.game.log(f"{name} бьёт: {defender.name} получает {dmg} урона{crit_note}.")
            if not defender.alive:
                defender.down = True
                defender.anim.set_action("idle")
                self.game.log(f"{defender.name} скулит и отползает — выбыл из боя.")
        elif is_player:
            where = "" if part_idx == 0 else f" ({part['name']})"
            dname = _cap(defender.name)
            if crit:
                msg = random.choice(CRIT_TEXT[part["id"]]).format(name=dname)
                self.game.log(f"КРИТ{where}: {msg} {dmg} урона.")
                self._apply_crit_effect(defender, part["effect"])
            elif dmg == 0:
                self.game.log(f"{dname}: панцирь выдержал удар{where}. Цельтесь в глаза или ноги (Q)!")
            else:
                note = " Панцирь погасил часть." if absorbed else ""
                self.game.log(f"{dname} получает {dmg} урона{where}.{note}")
            if not defender.alive:
                self.game.on_enemy_killed(defender)
                if self.target is defender:
                    self.target = self._nearest_enemy()
        else:
            crit_note = " — КРИТ!" if crit else ""
            self.game.log(f"{name} {attacker.hit_verb}{crit_note}: {dmg} урона.")

    BULLET_SPEED = 2600   # px/с — пуля видна, но пролетает за доли секунды
    BULLET_DELAY = 90     # мс — вылет в момент вспышки в анимации выстрела

    # 08.12: пуля и дробь — мгновенно (невидимы, как в Fallout): урон, крит и куски — в миг вспышки, без «долёта»
    SPEED = {"bullet": 0, "pellets": 0, "laser": 0, "plasma": 1400, "flame": 650, "thrown": 520}
    AFTER = {"bullet": 520, "pellets": 560, "laser": 320, "plasma": 280, "flame": 900, "thrown": 0}   # мс картинки после прилёта

    def _fire_bullet(self, attacker, defender, extra_delay=0, fx=None, burst_i=None):
        """Выстрел от дула (уровень груди, чуть впереди) к груди цели: вспышка, снаряд по виду оружия
        (пуля невидима, как в Fallout), отдача стрелка. Возвращает, через сколько мс снаряд долетит."""
        fx = fx or weapon_fx.profile("bullet")
        side = 1 if defender.rect.centerx >= attacker.rect.centerx else -1
        a = pygame.Vector2(attacker.rect.centerx + side * 26, attacker.rect.bottom - 40)
        b = pygame.Vector2(defender.rect.centerx, defender.rect.bottom - 36)
        speed = self.SPEED.get(fx["kind"], self.BULLET_SPEED)
        travel = int(a.distance_to(b) / speed * 1000) if speed else 0
        delay = self.BULLET_DELAY + extra_delay
        self.shots.append({"kind": fx["kind"], "from": a, "to": b, "t": -delay, "travel": travel,
                           "after": self.AFTER.get(fx["kind"], 260), "flash": fx.get("flash", 0),
                           "color": fx.get("color"), "shake": fx.get("shake"), "len": fx.get("len", 10),
                           "seed": random.random(), "burst": burst_i})   # burst — номер пули в очереди (вспышки короче, чередуются)
        fr = attacker.anim.frames() if getattr(attacker, "anim", None) and hasattr(attacker.anim, "frames") else None
        mz = getattr(fr, "muzzle", None)
        if mz:                     # 3D-набор: дуло в кадре выстрела (от ступней, экран) и угол ствола
            i = min(len(mz) - 1, int(delay / max(1, getattr(fr, "frame_ms", 33))))
            self.shots[-1]["mz"], self.shots[-1]["ent"] = mz[i], attacker
            # вспышка идёт за дулом, пока горит: дробовик подбрасывает отдачей на 40 px за 2 кадра (08.12)
            self.shots[-1]["mzs"], self.shots[-1]["mzi"] = mz, i
            self.shots[-1]["mzms"] = max(1, getattr(fr, "frame_ms", 33))
        self.kick(attacker, defender, fx.get("recoil", 0), delay)
        return delay + travel

    def _swing(self, attacker, defender, fx, delay_ms):
        """След взмаха у цели: светлая дуга клинка, пыльная — дубины, широкая — кувалды."""
        kind = fx.get("kind", "blunt")
        if kind not in ("blade", "blunt", "heavy"):
            return
        self.shots.append({"kind": "swing_" + kind, "from": pygame.Vector2(attacker.rect.center),
                           "to": pygame.Vector2(defender.rect.center),
                           "t": -delay_ms, "travel": 0, "after": 220 if kind != "heavy" else 300,
                           "seed": random.random()})

    def kick(self, ent, other, px, delay_ms=0):
        """Отдача / отшатывание: картинка бойца на миг сдвигается от other на px экранных пикселей."""
        if not px or ent is None or other is None:
            return
        cam = self.game.cam
        a, b = cam.p(*ent.rect.center), cam.p(*other.rect.center)
        d = pygame.Vector2(a[0] - b[0], a[1] - b[1])
        if not d.length():
            return
        self.kicks.append({"ent": ent, "dir": d.normalize(), "px": px, "t": -delay_ms, "ms": 90 + 9 * px})

    def offset(self, ent):
        """Смещение картинки бойца сейчас (отдача, отшатывание): резкий толчок и плавный возврат."""
        x = y = 0.0
        for k in self.kicks:
            if k["ent"] is ent and 0 <= k["t"] < k["ms"]:
                u = k["t"] / k["ms"]
                amp = u / 0.25 if u < 0.25 else (1 - u) / 0.75
                x += k["dir"].x * k["px"] * amp
                y += k["dir"].y * k["px"] * amp
        return round(x), round(y)

    def _react(self, defender, attacker, kind, delay_ms=140):
        """Цель поворачивается к нападающему и вздрагивает (hit) или уворачивается (dodge) —
        чуть позже замаха, чтобы реакция шла за ударом."""
        defender.anim.face(attacker.rect.centerx - defender.rect.centerx,
                           attacker.rect.centery - defender.rect.centery)
        defender.facing_left = attacker.rect.centerx < defender.rect.centerx
        defender.anim.play_once(kind, delay_ms=delay_ms)

    def _apply_crit_effect(self, ent, effect):
        if effect == "blinded":
            ent.blinded = True
        elif effect == "crippled_arms":
            ent.crippled_arms = True
        elif effect == "crippled_legs":
            ent.crippled_legs = True
            ent.ap = min(ent.ap, ent.max_ap)
        elif effect == "skip_turn":
            ent.skip_turns = 1

    def _float(self, ent, text, color):
        # надписи над одним бойцом не должны слипаться — новая встаёт выше самой верхней
        iso = getattr(self.game.cam, "iso", False)
        rise = 110 if iso else 0
        y = ent.rect.bottom - T // 2 if iso else ent.rect.top - 58
        recent = [f["rise"] for f in self.floaters if f["ent"] is ent and f["t"] < 900]
        if recent:
            rise = max(rise, max(recent) + 22)
        # надпись выскакивает в миг попадания, а не в миг нажатия (выстрел 3D-героя — через 0.22–0.45 с)
        self.floaters.append({"text": text, "color": color, "t": -getattr(self, "_float_delay", 0), "ent": ent, "rise": rise,
                              "pos": pygame.Vector2(ent.rect.centerx, y)})

    # ------------------------------------------------- действия игрока
    def player_step(self, dx, dy):
        if self.player_can_act() and not self.aim_menu:
            p = self.game.player
            if not self.try_step(p, dx, dy) and not self._can_pay_step(p):
                self.game.log("Не хватает ОД. R — конец хода.")

    def player_attack(self, part_idx=0):
        if not self.player_can_act():
            return
        self.aim_menu = False
        p, t = self.game.player, self.target
        if t is None:
            self.game.log("Некого бить.")
            return
        prof = self.profile(p)
        if prof.get("mag") and not MAG.loaded(p) and MAG.spare(self.game):
            self.player_reload()          # пустой магазин: спуск — и руки сами меняют магазин
            return
        cost = self.attack_cost(p, part_idx)
        ok, reason = self.can_attack(p, t)
        if not ok:
            self.game.log(f"Атаковать нельзя: {reason}.")
        elif p.ap < cost:
            self.game.log(f"Не хватает ОД: атака стоит {cost}. R — конец хода.")
        else:
            self.attack(p, t, part_idx)

    def cycle_target(self):
        enemies = self.enemies_in_combat()
        if not enemies:
            return
        p = tile_of(self.game.player)
        enemies.sort(key=lambda e: chebyshev(p, tile_of(e)))
        i = enemies.index(self.target) if self.target in enemies else -1
        self.target = enemies[(i + 1) % len(enemies)]

    def spend_player_ap(self, cost):
        """Для действий вне боевого модуля (крафт, предметы). True — ОД списаны."""
        if not self.active:
            return True
        if not self.player_can_act() or self.game.player.ap < cost:
            self.game.log(f"В бою это стоит {cost} ОД — не хватает.")
            return False
        self.game.player.ap -= cost
        self.busy_ms = S.COMBAT_ATTACK_MS
        return True

    # -------------------------------------------------------------- кадр
    def update(self, dt_ms):
        if self.shake_ms > 0:
            self.shake_ms -= dt_ms
        for sp in self.sparks:
            sp["t"] += dt_ms
            sp["pos"] += sp["vel"] * dt_ms
            sp["vel"].y += 0.0009 * dt_ms
        self.sparks = [sp for sp in self.sparks if sp["t"] < sp["life"]]
        for b in self.blasts:
            b["t"] += dt_ms
        self.blasts = [b for b in self.blasts if b["t"] < BLAST_MS]
        for f in self.floaters:
            f["t"] += dt_ms
            f["rise"] += dt_ms * 0.03
        self.floaters = [f for f in self.floaters if f["t"] < 1100]
        for sh in self.shots:    # выстрелы и взмахи: тряска экрана — в миг вылета
            if sh["t"] < 0 <= sh["t"] + dt_ms and sh.get("shake"):
                self.shake(*sh["shake"])
            sh["t"] += dt_ms
        self.shots = [sh for sh in self.shots if sh["t"] < sh["travel"] + sh["after"]]
        for k in self.kicks:
            k["t"] += dt_ms
        self.kicks = [k for k in self.kicks if k["t"] < k["ms"]]
        for tr in self.tracers:  # пули: летят, пока не пройдут весь путь
            tr["t"] += dt_ms
        self.tracers = [tr for tr in self.tracers
                        if tr["t"] < tr["from"].distance_to(tr["to"]) / self.BULLET_SPEED * 1000]
        if not self.active:
            return

        for tw in self.tweens:
            tw["t"] = min(1.0, tw["t"] + dt_ms / tw.get("ms", S.COMBAT_STEP_MS))
            pos = tw["from"].lerp(tw["to"], tw["t"])
            ent = tw["ent"]
            x, y = ent.rect.topleft
            ent.rect.topleft = (round(pos.x), round(pos.y))
            if hasattr(ent.anim, "advance_walk") and ent.anim.action in ("walk","run"):
                ent.anim.advance_walk(ent.rect.x - x, ent.rect.y - y)
        for tw in self.tweens:
            if tw["t"] >= 1.0:
                tw["ent"].rect.topleft = (int(tw["to"].x), int(tw["to"].y))
                tw["ent"].anim.set_action("idle")
        self.tweens = [tw for tw in self.tweens if tw["t"] < 1.0]

        if self.pending_contact:
            remaining, attacker, defender, part, profile = self.pending_contact
            remaining -= dt_ms
            if remaining <= 0:
                self.pending_contact = None
                if attacker.alive and defender.alive:
                    self._resolve_hit(attacker, defender, part, profile, 0)
            else:
                self.pending_contact = (remaining, attacker, defender, part, profile)
        self._update_throws(dt_ms)
        if self.busy_ms > 0:
            self.busy_ms -= dt_ms
            return
        if self.tweens or self.throws:
            return
        for e in self.order:
            if e is not self.game.player and e.alive and e.anim.action == "attack" and not e.anim.busy:
                e.anim.set_action("idle")

        if not self.game.player.alive:
            self.active = False
            self.game.audio.end_combat_music()   # герой погиб — боевая музыка не должна крутиться вечно
            return
        if not self.enemies_in_combat():
            self.end("Бой окончен. Пустошь снова тиха.")
            return

        ent = self.current
        if ent is self.game.player:
            if ent.ap <= 0 and ent.free_steps <= 0:
                self.end_turn()  # как в Fallout с автозавершением: ОД кончились — ход врага
        elif self.is_ally(ent):
            self._ally_turn(ent)
        elif self._enemy_special(ent):
            return
        elif ROLES.act(self, ent):
            return
        elif ent.ai == "turret":
            self._enemy_turret(ent)
        elif ent.ai == "ranged":
            self._enemy_ranged(ent)
        else:
            self._enemy_melee(ent)

    def _enemy_target(self, enemy):
        """Кого бить: по приказу командира, иначе ближайшего из героя и спутника (при равенстве — героя)."""
        f = ROLES.focus_target(self, enemy)
        if f is not None:
            return f
        here = tile_of(enemy)
        cands = [self.game.player] + self.allies_in_combat()
        return min(cands, key=lambda c: (chebyshev(here, tile_of(c)), c is not self.game.player))

    def _ally_turn(self, ally):
        """Спутник: к ближайшему врагу и бить, пока хватает ОД; стрелок — стреляет, если видит и достаёт."""
        enemies = self.enemies_in_combat()
        if not enemies:
            self.end_turn()
            return
        here = tile_of(ally)
        t = min(enemies, key=lambda e: chebyshev(here, tile_of(e)))
        if ally.ai == "ranged":
            can, _ = self.can_attack(ally, t)
            if can and ally.ap >= self.attack_cost(ally) and self.attack(ally, t):
                return
            if not can and ally.ap >= S.AP_MOVE:
                step = self._path_next_step(ally, t)
                if step and self.try_step(ally, *step):
                    return
            self.end_turn()
            return
        if chebyshev(here, tile_of(t)) == 1:
            if ally.ap >= self.attack_cost(ally) and self.attack(ally, t):
                return
        elif ally.ap >= S.AP_MOVE:
            step = self._path_next_step(ally, t)
            if step and self.try_step(ally, *step):
                return
        self.end_turn()

    def _enemy_melee(self, enemy):
        p = self._enemy_target(enemy)
        if chebyshev(tile_of(enemy), tile_of(p)) == 1:
            if enemy.ap >= self.attack_cost(enemy):
                self.attack(enemy, p)
                return
        elif enemy.ap >= S.AP_MOVE:
            step = self._path_next_step(enemy, p)
            if step and self.try_step(enemy, *step, run=self.runs_to(enemy, p, 3)):   # бросается в атаку
                return
        self.end_turn()

    def runs_to(self, enemy, target, far):
        """Бежать к цели: она дальше far клеток (бросается в атаку) или он сбегается на шум (дальше 3)."""
        d = chebyshev(tile_of(enemy), tile_of(target))
        if getattr(enemy, "rushing", False) and d <= 3:
            enemy.rushing = False                   # добежал до драки — дальше как все
        return d > far or getattr(enemy, "rushing", False)

    def _seek_cover(self, enemy, target):
        """Шаг в укрытие от цели, если рядом есть клетка, откуда по врагу хуже попадают.

        Умный стрелок не стоит в чистом поле: сначала за мешки или угол, потом огонь.
        Возвращает True, если шаг сделан.
        """
        if self.in_cover(target, enemy):          # уже за укрытием
            return False
        here = tile_of(enemy)
        tgt = tile_of(target)
        for r in (1, 2):
            best = None
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r:
                        continue
                    tile = (here[0] + dx, here[1] + dy)
                    if not self._walkable(tile) or tile in self._occupied(except_ent=enemy):
                        continue
                    if not has_los(self.game.level, tile_center(tile), tile_center(tgt)):
                        continue                            # из укрытия всё равно надо видеть цель
                    old = enemy.rect.topleft
                    enemy.rect.topleft = rect_pos_for_tile(enemy, tile)
                    ok = self.in_cover(target, enemy)
                    enemy.rect.topleft = old
                    if ok:
                        best = tile
                        break
                if best:
                    break
            if best and enemy.ap >= S.AP_MOVE:
                return self.try_step(enemy, best[0] - here[0], best[1] - here[1])
        return False

    def _enemy_ranged(self, enemy):
        """Стрелок: держит дистанцию, ищет укрытие, стреляет по линии огня."""
        p = self._enemy_target(enemy)
        cost = self.attack_cost(enemy)
        here = tile_of(enemy)
        # один раз за ход — занять укрытие, если его нет и на это хватает ОД вместе с выстрелом.
        # Только с 4 уровня: в первом акте бандиты ещё бестолковые, иначе старт игры
        # превращается в перестрелку с инструкторами по тактике.
        if (getattr(enemy, "level", 1) >= 4 and not getattr(enemy, "cover_tried", False)
                and enemy.ap >= cost + S.AP_MOVE):
            enemy.cover_tried = True
            if self._seek_cover(enemy, p):
                return
        # игрок вплотную — один раз за ход отступает, если после этого хватит ОД на выстрел
        if chebyshev(here, tile_of(p)) == 1 and not enemy.retreated and enemy.ap >= S.AP_MOVE + cost:
            enemy.retreated = True
            if self._step_away(enemy, p):
                return
        ok, _ = self.can_attack(enemy, p)
        if ok and enemy.ap >= cost:
            self.attack(enemy, p)
            return
        if not ok and enemy.ap >= S.AP_MOVE:
            goal = tile_of(p)
            good = lambda c: (chebyshev(c, goal) <= enemy.range
                              and has_los(self.game.level, tile_center(c), tile_center(goal)))
            step = self._path_next_step(enemy, p, done=good)
            if step and self.try_step(enemy, *step, run=self.runs_to(enemy, p, enemy.range + 3)):
                return
        self.end_turn()

    def _step_away(self, enemy, p):
        here, goal = tile_of(enemy), tile_of(p)
        best = None
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (here[0] + d[0], here[1] + d[1])
            if (self._walkable(n) and n not in self._occupied(except_ent=enemy)
                    and chebyshev(n, goal) > 1
                    and has_los(self.game.level, tile_center(n), tile_center(goal))):
                best = d
                break
        return bool(best) and self.try_step(enemy, *best)

    # ------------------------------------------------------ урон вне атаки
    def _add_dot(self, ent, kind, dmg, turns):
        for d in ent.dots:
            if d["kind"] == kind:
                d["turns"] = max(d["turns"], turns)
                d["dmg"] = max(d["dmg"], dmg)
                return
        ent.dots.append({"kind": kind, "dmg": dmg, "turns": turns})
        who = "Вы" if ent is self.game.player else _cap(ent.name)
        self.game.log(f"{who}: {'яд в крови' if kind == 'poison' else 'горит'}!")

    def _tick_dots(self, ent):
        """Яд и огонь в начале хода. True — боец от этого погиб."""
        if not ent.dots or not ent.alive:
            return False
        total = 0
        for d in ent.dots:
            total += d["dmg"]
            d["turns"] -= 1
        kinds = {d["kind"] for d in ent.dots}
        ent.dots = [d for d in ent.dots if d["turns"] > 0]
        what = " и ".join(k for k in (("яд" if "poison" in kinds else ""), ("огонь" if "fire" in kinds else "")) if k)
        who = "Вас" if ent is self.game.player else _cap(ent.name)
        self.game.log(f"{what.capitalize()} жжёт: {who.lower() if ent is self.game.player else who} −{total} HP.")
        self.hurt(ent, total, (150, 220, 90) if "poison" in kinds else (255, 150, 60), death_variant="fire" if "fire" in kinds else "")
        return not ent.alive

    def _cry(self, ent, sx, delay_ms=0):
        """Крик раненого или умирающего — голосом его вида (люди, гули, собака, крысы…)."""
        kind = "death" if not ent.alive else "hurt"
        if kind == "hurt" and random.random() < 0.4:
            return
        key = death_voice_of(ent) if kind == "death" else f"{voice_of(ent)}_hurt"
        self.game.audio.play(key, sx, delay_ms=delay_ms, volume=0.85)

    def hurt(self, ent, dmg, color=(230, 120, 60), source=None, death_variant=""):
        """Урон не от удара (взрыв, яд, огонь): число над головой, вздрагивание, смерть."""
        if dmg <= 0 or not ent.alive:
            return
        ent.apply_damage(dmg)
        self._cry(ent, self.game.cam.p(*ent.rect.center)[0])
        self._float(ent, f"-{dmg}", color)
        if ent.alive:
            ent.anim.play_once("hit")
            return
        g = self.game
        if ent is g.player:
            return
        if self.is_ally(ent):
            ent.down = True
            ent.anim.set_action("idle")
            g.log(f"{ent.name} скулит и отползает — выбыл из боя.")
            return
        if ent in g.enemies:
            battle.death(ent, death_variant)
            g.on_enemy_killed(ent)
            if self.target is ent:
                self.target = self._nearest_enemy()

    # ------------------------------------------------------ броски и взрывы
    THROW_AP = 4
    THROW_RANGE = 6
    GRENADES = {"grenade": "граната", "molotov": "коктейль Молотова", "plasma": "плазменная граната",
                "pulse": "импульсная граната", "holy": "граната «Аллилуйя»"}
    THROW_MS = 520

    def throw(self, thrower, tile, kind):
        """Бросок гранаты/бутылки в клетку: летит дугой, по прилёте взрывается."""
        thrower.ap -= self.THROW_AP
        thrower.anim.face(tile[0] * T - thrower.rect.centerx, tile[1] * T - thrower.rect.centery)
        thrower.anim.play_once("attack_ranged") or thrower.anim.play_once("attack")
        a = pygame.Vector2(thrower.rect.centerx, thrower.rect.top + 10)
        b = pygame.Vector2(tile_center(tile))
        self.throws.append({"from": a, "to": b, "tile": tile, "t": 0, "kind": kind, "by": thrower,
                            "dur": self.THROW_MS + int(a.distance_to(b) * 0.4)})
        self.busy_ms = S.COMBAT_ATTACK_MS

    def _update_throws(self, dt_ms):
        for th in self.throws:
            th["t"] += dt_ms
        landed = [th for th in self.throws if th["t"] >= th["dur"]]
        self.throws = [th for th in self.throws if th["t"] < th["dur"]]
        for th in landed:
            self.explode(th["tile"], th["kind"], th["by"])

    def explode(self, tile, kind, by=None):
        """Взрыв гранаты/бочки (урон всем в радиусе 1) или вспышка коктейля (поджигает)."""
        g = self.game
        cx, cy = tile_center(tile)
        self.blasts.append({"pos": pygame.Vector2(cx, cy), "t": 0, "kind": kind})
        g.audio.play("explosion", g.cam.p(cx, cy)[0], volume=1.0)
        g.audio.play("hit", g.cam.p(cx, cy)[0], delay_ms=60)
        fighters = [g.player] + [e for e in g.enemies if e.alive] + \
            self._party_here()
        hit = [e for e in fighters if e.alive and chebyshev(tile_of(e), tile) <= 1]
        if kind == "pulse":   # ЭМИ: роботам — смерть, живым — щекотка
            g.log("Синяя вспышка ЭМИ — электроника вокруг захлёбывается!")
            for e in hit:
                robot = getattr(e, "robot", False)
                self.hurt(e, random.randint(25, 35) if robot else random.randint(2, 4), (120, 180, 255))
        elif kind == "molotov":
            g.log("Бутылка разбивается — пламя разливается по земле!")
            for e in hit:
                self.hurt(e, random.randint(3, 5), (255, 150, 60), death_variant="fire")
                if e.alive:
                    self._add_dot(e, "fire", 3, 3)
        else:
            g.log("БУМ! " + {"barrel": "Бочка взрывается!", "rocket": "Ракета рвётся!",
                             "plasma": "Плазменная граната вспыхивает зелёным!",
                             "holy": "...три! Аллилуйя! граната «Аллилуйя» обращает врагов в щебень!"}.get(kind, "Граната рвётся!"))
            lo, hi = {"barrel": (12, 18), "rocket": (18, 28), "plasma": (16, 24), "holy": (45, 60)}.get(kind, (7, 12))
            self.shake(320, 7)
            self.hitstop(60)
            for e in hit:
                dmg = random.randint(lo, hi) if tile_of(e) == tile else random.randint(lo // 2, hi // 2)
                if e is not g.player and e.alive:
                    g.gore.hit(g.level, e.rect, (cx, cy), "ranged", crit=True, kill=dmg >= e.hp, delay_ms=0, target=e)
                self.hurt(e, dmg, (255, 200, 80), death_variant="plasma" if kind=="plasma" else "explosion")
                if e.alive and tile_of(e) != tile and self.active:
                    self.knockback(e, tile)                    # взрывной волной отбрасывает
        # рядом с бочкой — цепная реакция
        for b in self.barrels_near(tile, 1):
            self.blow_barrel(b)
        # бой мог начаться со взрыва — например, герой подорвал бочку рядом с врагами
        if not self.active and any(e.alive for e in hit if e in g.enemies):
            for e in hit:
                if e in g.enemies and e.alive and not e.hostile:
                    g.make_hostile(e.faction)
            self.start(player_first=True)

    def barrels_near(self, tile, r):
        objs = getattr(self.game.level, "objects", [])
        from . import props as P
        return [o for o in objs if not o.get("hidden") and P.explosive(o)
                and any(chebyshev(t, tile) <= r for t in o["foot"])]

    def blow_barrel(self, obj):
        if obj.get("hidden"):
            return
        self.game.level.remove_object(obj)
        self.explode(obj["foot"][0], "barrel")

    def player_throw(self):
        """G: бросить гранату (или коктейль Молотова) в текущую цель."""
        if not self.player_can_act():
            return
        g, p, t = self.game, self.game.player, self.target
        robot = t is not None and getattr(t, "robot", False)
        order = (["pulse"] if robot else []) + ["holy", "plasma", "grenade", "molotov"]
        kind = next((k for k in order if g.inventory.has(self.GRENADES[k])), None)
        if kind is None:
            g.log("Бросать нечего. Гранаты бывают у бандитов, коктейль Молотова — у бандитов и в лавках с сомнительным товаром.")
            return
        if t is None or not t.alive:
            g.log("Некуда бросать — нет цели (Tab).")
            return
        dist = chebyshev(tile_of(p), tile_of(t))
        if dist > self.THROW_RANGE or not self.los(p, t):
            g.log("Не докинуть: цель далеко или за стеной.")
            return
        if dist <= 1:
            g.log("Слишком близко — заденет и вас. Отойдите хотя бы на клетку.")
            return
        if p.ap < self.THROW_AP:
            g.log(f"Бросок стоит {self.THROW_AP} ОД — не хватает.")
            return
        g.inventory.remove(self.GRENADES[kind])
        tile = tile_of(t)
        aim = min(95, 35 + p.weapon_skill("throwing"))   # Метание: 30 — две из трёх в цель, 60 — почти всегда
        if random.randint(1, 100) > aim:  # недолёт/перелёт на клетку
            tile = (tile[0] + random.choice((-1, 0, 1)), tile[1] + random.choice((-1, 0, 1)))
        g.log(f"Вы бросаете: {self.GRENADES[kind]}.")
        self.throw(p, tile, kind)

    def player_shoot_barrel(self, obj):
        """Выстрел по красной бочке: попал — взрыв."""
        if not self.player_can_act():
            return
        g, p = self.game, self.game.player
        prof = self.profile(p)
        tile = obj["foot"][0]
        dist = chebyshev(tile_of(p), tile)
        if not prof["ranged"] and dist > 1:
            g.log("Бочку ломом? Только вплотную. И лучше не надо.")
            return
        if prof["ranged"] and (dist > prof["range"] or
                               not has_los(g.level, p.rect.center, tile_center(tile))):
            g.log("Не достать: далеко или нет линии огня.")
            return
        if not self._has_round(p, prof):
            g.log("Магазин пуст — E, перезарядка." if prof.get("mag") and MAG.spare(g) else "Нет патронов.")
            return
        if p.ap < prof["ap"]:
            g.log(f"Не хватает ОД: выстрел стоит {prof['ap']}.")
            return
        p.ap -= prof["ap"]
        p.play_attack("shoot" if prof["ranged"] else "melee")
        self.busy_ms = S.COMBAT_ATTACK_MS
        self._spend_round(p, prof)
        chance = max(S.HIT_CHANCE_MIN, 95 - RANGE_PENALTY_PER_TILE * max(0, dist - 1))
        if prof["ranged"]:
            g.audio.play("shot", g.cam.p(*p.rect.center)[0])
            a = pygame.Vector2(p.rect.centerx, p.rect.bottom - 40)
            self.tracers.append({"from": a, "to": pygame.Vector2(tile_center(tile)), "t": -self.BULLET_DELAY})
        if random.randint(1, 100) <= chance:
            self.blow_barrel(obj)
        else:
            g.log("Мимо бочки. Она облегчённо булькает.")

    # ------------------------------------------------------ особые приёмы врагов
    def _enemy_special(self, enemy):
        """Трус бежит, главарь колется стимулятором, бандит бросает гранату.
        True — действие сделано (или ход закончен)."""
        g = self.game
        low = enemy.hp <= enemy.max_hp * 0.3
        if enemy.stims and enemy.hp <= enemy.max_hp * 0.4 and enemy.ap >= 2:
            enemy.stims -= 1
            enemy.ap -= 2
            heal = min(enemy.max_hp - enemy.hp, 15)
            enemy.hp += heal
            self._float(enemy, f"+{heal}", (120, 230, 120))
            g.log(f"{_cap(enemy.name)} всаживает себе стимулятор в бедро. +{heal} HP.")
            self.busy_ms = S.COMBAT_ATTACK_MS
            return True
        if (enemy.coward and low) or getattr(enemy, "broken", False):
            p = self._enemy_target(enemy)
            if chebyshev(tile_of(enemy), tile_of(p)) >= 7 and not self.los(enemy, p):
                g.log(f"{_cap(enemy.name)} удирает, поджав хвост.")
                g.loc.enemies[:] = [e for e in g.enemies if e is not enemy]
                self.order.remove(enemy)
                self.turn_idx = (self.turn_idx - 1) % max(1, len(self.order))
                self.end_turn()
                return True
            if enemy.ap >= S.AP_MOVE and self._flee_step(enemy, p):
                if not getattr(enemy, "fleeing", False):
                    enemy.fleeing = True
                    g.log(f"{_cap(enemy.name)} в панике бросается бежать!")
                return True
        if enemy.grenades and enemy.ap >= self.THROW_AP:
            p = self._enemy_target(enemy)
            dist = chebyshev(tile_of(enemy), tile_of(p))
            near_allies = [e for e in self.enemies_in_combat() if e is not enemy
                           and chebyshev(tile_of(e), tile_of(p)) <= 1]
            if 2 <= dist <= 5 and self.los(enemy, p) and not near_allies and random.random() < 0.6:
                enemy.grenades -= 1
                g.log(f"{_cap(enemy.name)} выдёргивает чеку и бросает гранату!")
                self.throw(enemy, tile_of(p), "grenade")
                return True
        return False

    def spark(self, ent, src, n=8):
        """Сноп искр от брони/металла — от стрелка через цель."""
        cx, cy = ent.rect.centerx, ent.rect.centery - 8
        away = pygame.Vector2(cx - src.rect.centerx, cy - src.rect.centery)
        away = away.normalize() if away.length() else pygame.Vector2(1, 0)
        for _ in range(n):
            v = away.rotate(random.uniform(-70, 70)) * random.uniform(0.15, 0.4)
            self.sparks.append({"pos": pygame.Vector2(cx, cy), "vel": v, "t": 0, "life": random.randint(180, 340)})

    def shake(self, ms, amp):
        if getattr(S, "SCREEN_SHAKE", True):
            self.shake_ms, self.shake_amp = max(self.shake_ms, ms), max(self.shake_amp if self.shake_ms > 0 else 0, amp)

    def hitstop(self, ms):
        self.hitstop_ms = max(self.hitstop_ms, ms)

    def knockback(self, ent, from_xy, tiles=1):
        """Отлёт от сильного удара: на клетку от удара; в стену — лишний урон; в другого — оба ушиблены."""
        if not ent.alive or getattr(ent, "robot", False) and ent.max_hp >= 100:
            return
        ex, ey = tile_of(ent)
        fx, fy = from_xy
        dx, dy = (ex > fx) - (ex < fx), (ey > fy) - (ey < fy)
        if not dx and not dy:
            return
        g = self.game
        for _ in range(tiles):
            nxt = (ex + dx, ey + dy)
            others = [o for o in self._obstacles() if o is not ent and tile_of(o) == nxt and o.alive]
            if not self._walkable(nxt):
                self.hurt(ent, 3, (230, 160, 90))
                if ent.alive:
                    g.log(f"{_cap(ent.name) if ent is not g.player else 'Вас'} впечатывает в стену!")
                return
            if others:
                self.hurt(ent, 2, (230, 160, 90))
                self.hurt(others[0], 2, (230, 160, 90))
                return
            self.tweens.append({"ent": ent, "from": pygame.Vector2(ent.rect.topleft),
                                "to": pygame.Vector2(rect_pos_for_tile(ent, nxt)), "t": 0})
            ex, ey = nxt

    def shout(self, ent, text):
        """Крик бойца — облачко над головой (роли узнаются на слух)."""
        self.game.speech = {"ent": ent, "text": text, "t": 1600}

    def call_reinforcements(self, runner):
        """Гонец добежал: с края карты приходят двое из его отряда."""
        from .location import make_enemy
        g = self.game
        kinds = [e.type_id for e in self.order if e is not g.player and not self.is_ally(e)
                 and getattr(e, "role", None) != "runner"] or [runner.type_id]
        here = tile_of(runner)
        me = tile_of(g.player)
        spots = sorted(((x, y) for y in range(g.level.height) for x in range(g.level.width)
                        if self._walkable((x, y)) and (x, y) not in self._occupied()
                        and chebyshev((x, y), me) >= 7 and chebyshev((x, y), here) <= 8),
                       key=lambda t: (self.los_tile(g.player, t), chebyshev(t, here)))   # лучше — из-за угла
        come = []
        for t in spots[:2]:
            e = make_enemy((t[0] * T, t[1] * T), random.choice(kinds), getattr(g.level, "iso", False))
            e.hostile = True
            g.loc.enemies.append(e)
            self.order.append(e)
            self._snap_to_grid(e)
            come.append(e)
        if come:
            g.log(f"{_cap(runner.name)} привёл подмогу: ещё {len(come)}!")
            self.shout(runner, "Сюда, все сюда!")
            self.squad_size += len(come)
        return come

    def los_tile(self, ent, tile):
        return has_los(self.game.level, ent.rect.center, tile_center(tile))

    def _flee_step(self, enemy, p):
        here, goal = tile_of(enemy), tile_of(p)
        options = []
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (here[0] + d[0], here[1] + d[1])
            if self._walkable(n) and n not in self._occupied(except_ent=enemy):
                options.append((chebyshev(n, goal), d))
        options = [o for o in options if o[0] > chebyshev(here, goal) or o[0] >= 7]
        if not options:
            return False
        return self.try_step(enemy, *max(options)[1], run=True)    # удирает — бегом

    def _enemy_turret(self, enemy):
        """Турель: не двигается, стреляет, пока хватает ОД (очередь)."""
        p = self._enemy_target(enemy)
        if self.can_attack(enemy, p)[0] and enemy.ap >= self.attack_cost(enemy):
            self.attack(enemy, p)
            return
        self.end_turn()
