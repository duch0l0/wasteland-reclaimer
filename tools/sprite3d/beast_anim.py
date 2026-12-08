"""Движения зверей, насекомых, рыб и роботов на скелете Tripo — процедурно, прямо в Blender (08.12).

Mixamo — только для человека, у Tripo для четвероногих/шестиногих есть лишь ходьба. Здесь всё строится по
ролям костей скелета Tripo: tripo::Spine_*, Head_*, Tail_*, <n>_<Left|Right>_Limb_<i> (n — пара лап от
головы), остальные цепочки от Root (крылья мухи, манипуляторы робота) — «отростки».

  render.py --anim walk=proc:walk     → make(arm, "walk") строит действие на месте

Клипы: idle, walk, run (петли), attack_melee (бросок и укус/удар), hit, hit_heavy, die (на бок), die_v1
(оседает вперёд), dodge. Миг удара — CONTACT_S (секунды от начала), его берёт build_city.set_contact.
"""
import math
import re

import bpy
from mathutils import Quaternion, Vector

from beast_anim_contact import CONTACT_S  # noqa: E402,F401  (одно место)
LENGTH_S = {"idle": 2.0, "walk": 1.0, "run": .6, "attack_melee": .9, "hit": .4, "hit_heavy": .6,
            "die": 1.4, "die_v1": 1.2, "dodge": .5}
LOOPS = {"idle", "walk", "run"}


def _short(name):
    return name.split(":")[-1]


class Body:
    """Роли костей и оси тела (в мире, в покое)."""

    def __init__(self, arm):
        self.arm = arm
        bones = arm.data.bones
        mw = arm.matrix_world
        self.to_arm = mw.inverted().to_3x3()
        idx = lambda b: int(re.findall(r"\d+$", _short(b.name))[0]) if re.findall(r"\d+$", _short(b.name)) else 0
        self.root = next((b for b in bones if _short(b.name) == "Root"), bones[0])
        self.spine = sorted([b for b in bones if _short(b.name).startswith("Spine_")], key=idx)
        self.head = sorted([b for b in bones if _short(b.name).startswith("Head_")], key=idx)
        self.tail = sorted([b for b in bones if _short(b.name).startswith("Tail_")], key=idx)
        self.legs = {}
        for b in bones:
            m = re.match(r"(\d+)_(Left|Right)_Limb_(\d+)$", _short(b.name))
            if m:
                self.legs.setdefault((int(m[1]), m[2]), []).append((int(m[3]), b))
        self.legs = {k: [b for _, b in sorted(v, key=lambda t: t[0])] for k, v in self.legs.items()}
        named = set(self.spine) | set(self.head) | set(self.tail) | {b for v in self.legs.values() for b in v}
        # «отростки»: цепочки без имени прямо от Root (крылья, манипуляторы) длиной от 3 костей
        self.sprouts = []
        for c in self.root.children:
            if c in named:
                continue
            chain, b = [c], c
            while len(b.children) == 1:
                b = b.children[0]
                chain.append(b)
            if len(chain) >= 3:
                self.sprouts.append(chain)
        pts = [mw @ b.head_local for b in bones]
        self.ground = min(p.z for p in pts)
        self.height = max(.05, max(p.z for p in pts) - self.ground)
        hp = mw @ (self.head[0].head_local if self.head else self.root.tail_local)
        rp = mw @ self.root.head_local
        f = hp - rp
        f.z = 0
        self.fwd = f.normalized() if f.length > 1e-4 else Vector((0, -1, 0))
        self.up = Vector((0, 0, 1))
        self.pitch = Vector((0, 0, -1)).cross(self.fwd)        # +угол: низ кости уходит вперёд
        self.side = self.up.cross(self.fwd)                     # влево от морды
        xs = [((mw @ b.head_local) - rp).dot(self.side) for b in bones]
        self.width = max(.05, max(xs) - min(xs))
        self.length = max(.05, max(((mw @ b.head_local) - rp).dot(self.fwd) for b in bones)
                          - min(((mw @ b.head_local) - rp).dot(self.fwd) for b in bones))
        self.root_h = rp.z - self.ground

    def local(self, bone, axis_w):
        """Мировая ось → ось в системе кости (в покое)."""
        return (bone.matrix_local.to_3x3().inverted() @ (self.to_arm @ axis_w)).normalized()

    def local_vec(self, bone, vec_w):
        return bone.matrix_local.to_3x3().inverted() @ (self.to_arm @ vec_w)


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _env(t, keys):
    """Кусочно-гладкая кривая по ключам [(t, v), ...]."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * _smooth((t - t0) / max(1e-6, t1 - t0))
    return keys[-1][1]


def make(arm, name):
    """Действие name для скелета arm (ключи на каждый кадр сцены). Возвращает bpy.types.Action."""
    kind = name if name in LENGTH_S else ("die" if name.startswith("die") else name)
    if kind not in LENGTH_S:
        raise SystemExit(f"beast_anim: нет клипа {name!r}")
    body = Body(arm)
    sc = bpy.context.scene
    fps = sc.render.fps
    sec = LENGTH_S[kind]
    n = max(2, round(sec * fps))
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot") and ad.action_slot is None and getattr(act, "slots", None):
        ad.action_slot = act.slots[0]
    pbs = arm.pose.bones
    for pb in pbs:
        pb.rotation_mode = "QUATERNION"
    loop = kind in LOOPS
    last = n if loop else n - 1
    for f in range(0, last + 1):
        t = f / n if loop else f / (n - 1)          # петля: последний кадр = первому
        rot, loc = {}, {}
        _pose(body, kind, t % 1.0 if loop else t, rot, loc)
        for pb in pbs:
            b = pb.bone
            q = Quaternion()
            for axis_w, ang in rot.get(b.name, ()):
                q = q @ Quaternion(body.local(b, axis_w), ang)
            pb.rotation_quaternion = q
            pb.location = body.local_vec(b, loc[b.name]) if b.name in loc else Vector()
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
            pb.keyframe_insert("location", frame=f + 1)
    act.use_frame_range = True
    act.frame_start, act.frame_end = 1, last + 1
    ad.action = None
    return act


def _pose(body, kind, t, rot, loc):
    """Поза в момент t (0..1 клипа): rot[кость] = [(мировая ось, угол)], loc[кость] = мировой сдвиг (м)."""
    B, H, L = body, body.height, body.length
    tau = math.tau
    add = lambda b, axis, ang: rot.setdefault(b.name, []).append((axis, ang))
    rad = math.radians
    n_legs = len(B.legs)
    walk = kind in ("walk", "run")
    root_off = Vector()

    # --- лапы: шаг (рысь у 4, тройка у 6 и больше), иначе — по позе клипа
    amp = {"walk": rad(24), "run": rad(36)}.get(kind, 0)
    for (pair, side), chain in B.legs.items():
        front = pair == 0
        if walk:
            if n_legs >= 6:
                ph = math.pi * ((pair + (side == "Right")) % 2)
            elif kind == "run":
                ph = (0 if front else math.pi) + (.5 if side == "Right" else 0)
            else:
                ph = math.pi * ((pair + (side == "Right")) % 2)
            s = math.sin(tau * t + ph)
            add(chain[0], B.pitch, amp * s)
            if len(chain) > 1:                                   # подъём лапы на махе вперёд
                lift = max(0.0, math.cos(tau * t + ph)) * amp * 1.3
                add(chain[1], B.pitch, -lift if front else lift)
        if kind == "attack_melee" and front:
            a = _env(t, [(0, 0), (.3, rad(-15)), (.45, rad(35)), (.65, rad(20)), (1, 0)])
            add(chain[0], B.pitch, a)
        if kind in ("hit", "hit_heavy"):
            k = 1.8 if kind == "hit_heavy" else 1
            add(chain[0], B.pitch, _env(t, [(0, 0), (.25, rad(-12) * k), (1, 0)]))
        if kind == "die":            # на боку: лапы обмякли, вытянуты; верхние чуть подогнуты
            add(chain[0], B.pitch, _env(t, [(0, 0), (.3, rad(-10)), (.7, rad(25 if front else -20)), (1, rad(18 if front else -15))]))
            for i, b in enumerate(chain[1:3]):
                add(b, B.pitch, _env(t, [(0, 0), (.6, rad(-20 if front else 20)), (1, rad(-8 if front else 8))]))
        if kind == "die_v1":          # оседает: лапы подламываются
            fold = _env(t, [(0, 0), (.15, rad(-8)), (.7, rad(-55 if front else 50)), (1, rad(-60 if front else 55))])
            add(chain[0], B.pitch, fold)
            if len(chain) > 1:
                add(chain[1], B.pitch, -fold * 1.3)
        if kind == "dodge":
            add(chain[0], B.pitch, _env(t, [(0, 0), (.3, rad(-20)), (1, 0)]))

    # --- корпус: дыхание, покачивание, бросок, отдача, падение
    bob = 0.0
    yaw_sway = 0.0
    pitch_body = 0.0
    roll = 0.0
    if kind == "idle":
        bob = math.sin(tau * t) * H * .008
        pitch_body = math.sin(tau * t) * rad(1.5)
    elif walk:
        k = 2 if kind == "walk" else 2
        bob = abs(math.sin(tau * t)) * H * (.025 if kind == "walk" else .06) - H * .01
        yaw_sway = math.sin(tau * t) * rad(4 if kind == "walk" else 3)
        if kind == "run":
            pitch_body = math.sin(tau * t) * rad(5)
    elif kind == "attack_melee":
        root_off += B.fwd * _env(t, [(0, 0), (.3, -.10 * L), (.45, .22 * L), (.7, .12 * L), (1, 0)])
        pitch_body = _env(t, [(0, 0), (.3, rad(-10)), (.45, rad(8)), (1, 0)])
        bob = _env(t, [(0, 0), (.3, -.03 * H), (.42, .04 * H), (1, 0)])
    elif kind in ("hit", "hit_heavy"):
        k = 1.8 if kind == "hit_heavy" else 1
        root_off += B.fwd * _env(t, [(0, 0), (.2, -.08 * L * k), (1, 0)])
        pitch_body = _env(t, [(0, 0), (.2, rad(-8) * k), (1, 0)])
        roll = _env(t, [(0, 0), (.2, rad(6) * k), (1, 0)])
    elif kind == "dodge":
        root_off += B.side * _env(t, [(0, 0), (.35, .25 * L), (1, 0)])
        roll = _env(t, [(0, 0), (.35, rad(-12)), (1, 0)])
    elif kind == "die":              # дёрнулся назад, завалился на бок, лёг
        root_off += B.fwd * _env(t, [(0, 0), (.25, -.08 * L), (1, -.1 * L)])
        roll = _env(t, [(0, 0), (.25, rad(10)), (.7, rad(92)), (.8, rad(84)), (1, rad(88))])
        lie = B.width * .45 - B.root_h          # ось корпуса на высоте полуширины тела
        bob = _env(t, [(0, 0), (.25, .02 * H), (.7, lie), (.8, lie + .03 * H), (1, lie)])
        pitch_body = _env(t, [(0, 0), (.25, rad(-10)), (1, rad(-3))])
    elif kind == "die_v1":           # ноги подломились — лёг на брюхо, голова на землю
        sink = -B.root_h * .7
        bob = _env(t, [(0, 0), (.15, .02 * H), (.7, sink), (.8, sink + .02 * H), (1, sink)])
        pitch_body = _env(t, [(0, 0), (.6, rad(6)), (1, rad(3))])
        roll = _env(t, [(0, 0), (.7, rad(6)), (1, rad(10))])

    loc[B.root.name] = root_off + B.up * bob
    if yaw_sway:
        add(B.root, B.up, yaw_sway)
    if pitch_body:
        add(B.root, B.side, pitch_body)
    if roll:
        add(B.root, B.fwd, roll)

    # --- позвоночник волной, хвост, голова
    for i, b in enumerate(B.spine[1:], 1):
        if walk:
            add(b, B.up, math.sin(tau * t - i * .6) * rad(3))
        if kind == "idle":
            add(b, B.side, math.sin(tau * t - i * .4) * rad(1))
    for i, b in enumerate(B.tail):
        w = {"idle": rad(6), "walk": rad(12), "run": rad(9)}.get(kind, rad(4))
        add(b, B.up, math.sin(tau * t * (1 if kind == "idle" else 2) - i * .9) * w)
        if kind.startswith("die"):
            add(b, B.pitch, _env(t, [(0, 0), (1, rad(-12))]))
    if B.head:
        h = B.head[0]
        if kind == "idle":
            add(h, B.up, math.sin(tau * t * .5) * rad(8))
            add(h, B.side, math.sin(tau * t) * rad(2))
        elif walk:
            add(h, B.side, math.sin(tau * t * 2) * rad(3))
        elif kind == "attack_melee":        # морда вверх на замахе, рывок вниз — укус
            add(h, B.side, _env(t, [(0, 0), (.3, rad(-18)), (.45, rad(22)), (.7, rad(10)), (1, 0)]))
            if len(B.head) > 1:                    # челюсть (Head_1, если есть) — открыть и щёлкнуть
                add(B.head[1], B.side, _env(t, [(0, 0), (.3, rad(25)), (.44, rad(-5)), (1, 0)]))
        elif kind in ("hit", "hit_heavy"):
            add(h, B.side, _env(t, [(0, 0), (.15, rad(-20)), (1, 0)]))
        elif kind == "die":
            add(h, B.side, _env(t, [(0, 0), (.25, rad(-25)), (.75, rad(15)), (1, rad(10))]))
        elif kind == "die_v1":
            add(h, B.side, _env(t, [(0, 0), (.5, rad(10)), (.8, rad(30)), (1, rad(26))]))

    # --- отростки (крылья, манипуляторы): машут/подрагивают; в смерти обвисают
    for j, chain in enumerate(B.sprouts):
        x = ((B.arm.matrix_world @ chain[-1].head_local) - (B.arm.matrix_world @ B.root.head_local)).dot(B.side)
        sgn = 1 if x >= 0 else -1
        if kind.startswith("die"):
            flap = _env(t, [(0, 0), (1, rad(-35))]) * sgn
        else:
            hz = {"idle": 6, "walk": 8, "run": 10, "attack_melee": 10}.get(kind, 6)
            cycles = max(1, round(hz * LENGTH_S[kind]))          # целое число взмахов — петля без шва
            flap = math.sin(tau * t * cycles + j) * rad(22) * sgn
        add(chain[0], B.fwd, flap)
