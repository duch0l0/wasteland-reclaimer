"""Походка по телосложению: переделка перенесённого движения (ходьба/бег/стойка Рида) на скелете цели.

У Tripo ходьба одна на всех — старик шагал бы как молодой. Здесь (решение автора 05.12, «вариант 1»)
движение пересчитывается кадр за кадром:
  amp    — размах костей вокруг их средней позы за цикл (0.6 — короче шаг, меньше машет руками);
  bend   — постоянный доворот кости вокруг поперечной оси героя, градусы: + вперёд/вниз головой,
           для бедра − значит колено вперёд, для голени + — стопа назад (колени полусогнуты);
  drop   — таз ниже на столько метров (полусогнутые ноги), bob — размах подскока таза;
  open   — разворот кости вокруг вертикали, градусы, зеркально слева/справа (+ у ключиц — плечи расправлены);
  slow   — во сколько раз медленнее (1.3 — тот же шаг за 1.3 времени), лишь для петель.
Ключи костей — по короткому имени Mixamo (Spine, LeftUpLeg …), группа "*Arm" — плечо и предплечье обеих рук.
"""
import math

import bpy
from mathutils import Quaternion, Vector

from retarget import facing, hips_of, short

LEGS = ("LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot")
ARMS = ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm")

STYLES = {
    # мужчина: пока без поправок — Рид пересоздан прямым по картине автора (06.12), оценить шаг по сборке
    "man": {"only": ("walk", "run")},
    # сутулый старик: голова вперёд, колени полусогнуты, шаг короткий и медленный, руки почти не машут
    "old": {"amp": {LEGS: .65, ARMS: .5, ("Spine", "Spine1", "Spine2"): .6},
            "bend": {"Spine": 3, "Spine1": 4, "Spine2": 3, "Neck": 6, "Head": -7,
                     "LeftUpLeg": -6, "RightUpLeg": -6, "LeftLeg": 8, "RightLeg": 8,
                     "LeftForeArm": -12, "RightForeArm": -30, "RightArm": -16},   # правая на клюке — перед собой
            "drop": .015, "bob": .5, "slow": 1.3},   # мягко: сутулость обычно уже нарисована художником
    # женщина: шаг уже и мельче, руки ближе к телу, корпус прямой, плечи чуть назад
    "woman": {"amp": {LEGS: .85, ARMS: .7},
              "bend": {"Spine2": -3, "Head": 2, "LeftForeArm": -10, "RightForeArm": -10},
              "narrow": 4, "sway": 1.6, "drop": 0, "bob": .9, "slow": 1.08},
    # ребёнок: шаг частый, подпрыгивает, руками машет шире
    "child": {"amp": {LEGS: 1.0, ARMS: 1.25},
              "bend": {"Spine": 3, "Head": -3},
              "drop": 0, "bob": 1.45, "slow": .82},
}


def _group(table, name):
    for k, v in table.items():
        if (name in k) if isinstance(k, tuple) else name == k:
            return v
    return None


def _axes(arm):
    """Поперечная ось героя в пространстве скелета: поворот вокруг неё на + наклоняет верх вперёд."""
    inv = arm.matrix_world.to_3x3().inverted()
    fwd = (inv @ facing(arm)).normalized()
    up = (inv @ Vector((0, 0, 1))).normalized()
    return up.cross(fwd).normalized(), fwd, up


def _mean(qs):
    """Средний поворот: сумма с выровненным знаком (q и −q — один поворот), компоненты w, x, y, z явно."""
    ref, acc = qs[0], Vector((0, 0, 0, 0))
    for q in qs:
        v = Vector((q.w, q.x, q.y, q.z))
        acc += v if q.dot(ref) >= 0 else -v
    n = math.sqrt(sum(c * c for c in acc))     # Vector.normalize() у 4-мерного вектора не трогает 4-ю компоненту
    return Quaternion([c / n for c in acc])


def apply(arm, act, style, loop=True):
    """Новое действие вместо act (то же имя). style — ключ STYLES или словарь."""
    if isinstance(style, str) and style.startswith("{"):      # проба из командной строки: JSON, группы LEGS/ARMS
        import json
        style = json.loads(style)
        style["amp"] = {(LEGS if k == "LEGS" else ARMS if k == "ARMS" else (k,)): v
                        for k, v in style.get("amp", {}).items()}
    st = STYLES[style] if isinstance(style, str) else style
    sc = bpy.context.scene
    lat, fwd, up = _axes(arm)
    hips = hips_of(arm).name
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot") and ad.action_slot is None and act.slots:
        ad.action_slot = act.slots[0]
    f0, f1 = act.frame_range
    slow = st.get("slow", 1) if loop else 1
    n_src = int(round(f1 - f0))
    n_new = max(2, int(round(n_src * slow)))
    bones = [pb for pb in arm.pose.bones]
    samples = []                                    # [(кадр, {кость: (loc, quat)})]
    for g in range(n_new + 1):
        fr = f0 + g * (f1 - f0) / n_new
        sc.frame_set(int(fr), subframe=fr - int(fr))
        samples.append({pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in bones})
    mean = {pb.name: _mean([s[pb.name][1] for s in samples]) for pb in bones}
    loc_mean = sum((s[hips][0] for s in samples), Vector()) / len(samples)
    rest = {pb.name: arm.data.bones[pb.name].matrix_local.to_quaternion() for pb in bones}
    hip_rest = arm.data.bones[hips].matrix_local.to_3x3()
    new = bpy.data.actions.new(act.name + "_st")
    new.use_fake_user = True
    ad.action = new
    sway = st.get("sway", 0)
    for g, s in enumerate(samples):
        ph = 2 * math.pi * g / n_new
        for pb in bones:
            loc, q = s[pb.name]
            nm = short(pb.name)
            k = _group(st.get("amp", {}), nm)
            if k is not None and k != 1:
                m = mean[pb.name]
                if m.dot(q) < 0:
                    q = -q
                q = m.slerp(q, k) if k <= 1 else _extrap(m, q, k)
            deg = st.get("bend", {}).get(nm, 0)
            if nm in ("LeftUpLeg", "RightUpLeg") and st.get("narrow"):
                side = -1 if nm.startswith("Left") else 1
                q = (rest[pb.name].inverted() @ Quaternion(fwd, math.radians(side * st["narrow"])) @
                     rest[pb.name]) @ q
            if nm == "Hips" and sway:                 # бёдра покачиваются в такт шагу
                q = (rest[pb.name].inverted() @ Quaternion(fwd, math.radians(sway) * math.sin(ph)) @
                     rest[pb.name]) @ q
            if deg:
                q = (rest[pb.name].inverted() @ Quaternion(lat, math.radians(deg)) @ rest[pb.name]) @ q
            yaw = st.get("open", {}).get(nm, 0)   # разворот вокруг вертикали: + у ключиц — плечо назад
            if yaw:
                side = 1 if nm.startswith("Left") else -1
                q = (rest[pb.name].inverted() @ Quaternion(up, math.radians(side * yaw)) @ rest[pb.name]) @ q
            pb.rotation_quaternion = q.normalized()
            pb.keyframe_insert("rotation_quaternion", frame=f0 + g)
            if pb.name == hips:
                d = loc - loc_mean
                drop_local = hip_rest.inverted() @ (up * -st.get("drop", 0))
                pb.location = loc_mean + d * st.get("bob", 1) + drop_local
                pb.keyframe_insert("location", frame=f0 + g)
    ad.action = None
    name = act.name
    bpy.data.actions.remove(act)
    new.name = name
    return new


def _extrap(m, q, k):
    """Размах больше 1: продолжить поворот от средней позы дальше по той же дуге."""
    d = m.inverted() @ q
    axis, ang = d.to_axis_angle()
    return m @ Quaternion(axis, ang * k)
