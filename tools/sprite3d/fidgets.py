"""Свои непроизвольные движения (и позже смерти) — ставим ключи на манекене, переносим на любого героя.

Запуск: blender -b -P tools/sprite3d/fidgets.py -- out.glb
→ манекен с клипами fidget_* (дорожки NLA). Рендер на герое:
  render.py --model mo/rig.glb --clip fidget_wipe:44 --anim fidget_wipe=fidgets.glb:fidget_wipe

Почему руками, а не библиотекой Tripo: «протирает стакан», «поправил шляпу», «курит» — таких
движений в библиотеке нет. Позы задаём не углами каждой кости, а так, как думает аниматор:
«правая кисть — к затылку, локоть в сторону», «корпус наклонить на 5°». Руки решает IK из двух
костей, а retarget.py переносит абсолютные направления костей, так что клип ложится на скелет
с любым покоем (руки «А» или «Т») и любыми осями.

Оси манекена: лицо к −Y, вверх +Z, правая сторона героя — −X.
Повороты (x, y, z) в градусах: +x — наклон вперёд / кивок, +y — к левому плечу, +z — поворот влево.
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mannequin  # noqa: E402

P = mannequin.P
FPS = 18                     # движок листает кадры раз в 55 мс
Y = Vector((0, 1, 0))
SIDES = {"R": ("Right", -1), "L": ("Left", 1)}
# руки свободно висят: кисть чуть впереди бедра, локоть почти прямой
NEUTRAL = {"R": (-.21, -.03, .90), "L": (.21, -.03, .90)}
POLE = {"R": (-.5, .7, -.3), "L": (.5, .7, -.3)}       # локоть наружу и назад
SPLIT = {"spine": (("Spine", .3), ("Spine1", .35), ("Spine2", .35)),
         "head": (("Neck", .4), ("Head", .6))}


def sec(t):
    return round(t * FPS)


# ---------------------------------------------------------------- клипы
# каждый ключ: (секунда, поза). Поза: spine/head — повороты, R/L — точка кисти (в покое тела,
# дальше едет вместе с грудью), Rp/Lp — куда смотрит локоть, rot — доп. повороты костей,
# hips — присесть (м), body — повернуть всё тело вокруг таза, move — сдвинуть таз (x, y, z) м. Нет поля — значит нейтраль. Первый и последний ключ — нейтраль, чтобы
# клип стыковался с «стоянием».
# кулаки на поясе, локти в стороны
AKIMBO = {"R": (-.24, -.06, 1.04), "L": (.24, -.06, 1.04), "Rp": (-1, .5, 0), "Lp": (1, .5, 0),
          "spine": (-4, 0, 0), "rot": {"RightHand": (0, 0, -30), "LeftHand": (0, 0, 30)}}

CLIPS = {
    # почесал затылок: кисть к затылку, голова навстречу, пару раз почесал
    "fidget_scratch": [
        (0, {}),
        (.55, {"R": (-.10, .06, 1.70), "Rp": (-1, -.2, .1), "head": (8, -6, 4), "spine": (2, 0, 0)}),
        (.75, {"R": (-.06, .07, 1.74), "Rp": (-1, -.2, .1), "head": (10, -8, 4), "spine": (2, 0, 0)}),
        (.95, {"R": (-.10, .05, 1.69), "Rp": (-1, -.2, .1), "head": (8, -6, 4), "spine": (2, 0, 0)}),
        (1.15, {"R": (-.06, .07, 1.74), "Rp": (-1, -.2, .1), "head": (10, -8, 4), "spine": (2, 0, 0)}),
        (1.35, {"R": (-.10, .05, 1.69), "Rp": (-1, -.2, .1), "head": (8, -6, 4), "spine": (2, 0, 0)}),
        (2.1, {}),
    ],
    # поправил шляпу: кисть к полю шляпы надо лбом, сдвинул, отпустил
    "fidget_hat": [
        (0, {}),
        (.5, {"R": (-.06, -.14, 1.80), "Rp": (-1, .1, -.4), "head": (-4, 0, 0),
              "rot": {"RightHand": (0, 0, -20)}}),
        (.8, {"R": (-.02, -.13, 1.82), "Rp": (-1, .1, -.4), "head": (-2, 3, 0),
              "rot": {"RightHand": (0, 0, -20)}}),
        (1.05, {"R": (-.06, -.14, 1.80), "Rp": (-1, .1, -.4), "head": (-4, 0, 0),
                "rot": {"RightHand": (0, 0, -20)}}),
        (1.7, {}),
    ],
    # протирает стакан (бармен): левая держит у груди, правая крутит тряпку по кругу
    "fidget_wipe": [(0, {})] + [
        (.5 + i * .18, {"L": (.04, -.36, 1.31), "Lp": (1, .3, -.6),
                        "R": (-.03 + .035 * math.cos(i * 1.6), -.37, 1.37 + .035 * math.sin(i * 1.6)),
                        "Rp": (-1, .3, -.6), "head": (14, 0, 0), "spine": (4, 0, 0),
                        "rot": {"LeftHand": (0, 0, 70), "RightHand": (0, 0, -60)}})
        for i in range(9)
    ] + [(2.6, {})],
    # потянулся: руки вверх, прогнулся, выдохнул
    "fidget_stretch": [
        (0, {}),
        (.7, {"R": (-.25, .02, 2.05), "L": (.25, .02, 2.05), "Rp": (-1, 0, 0), "Lp": (1, 0, 0),
              "spine": (-8, 0, 0), "head": (-12, 0, 0)}),
        (1.3, {"R": (-.22, .04, 2.08), "L": (.22, .04, 2.08), "Rp": (-1, 0, 0), "Lp": (1, 0, 0),
               "spine": (-10, 0, 0), "head": (-14, 0, 0)}),
        (2.0, {"hips": -.01}),
        (2.4, {}),
    ],
    # затянулся: кисть ко рту, вдох, опустил, выдохнул вверх
    "fidget_smoke": [
        (0, {}),
        (.5, {"R": (-.03, -.13, 1.60), "Rp": (-1, .4, -.8), "head": (4, 0, 0),
              "rot": {"RightHand": (0, 0, -30)}}),
        (1.1, {"R": (-.03, -.12, 1.60), "Rp": (-1, .4, -.8), "head": (0, 0, 0), "spine": (-2, 0, 0),
               "rot": {"RightHand": (0, 0, -30)}}),
        (1.6, {"R": (-.16, -.12, 1.08), "head": (-10, 0, 0), "spine": (-2, 0, 0)}),
        (2.3, {"R": (-.16, -.12, 1.06), "head": (-4, 0, 0)}),
        (2.8, {}),
    ],
    # размял шею: наклон к одному плечу, к другому
    "fidget_neck": [
        (0, {}),
        (.5, {"head": (0, -18, 0), "R": (-.12, .02, 1.55), "Rp": (-1, .2, -.3)}),
        (1.0, {"head": (14, 0, 0), "R": (-.10, .04, 1.55), "Rp": (-1, .2, -.3)}),
        (1.5, {"head": (0, 18, 0), "R": (-.12, .02, 1.55), "Rp": (-1, .2, -.3)}),
        (2.1, {}),
    ],
    # потёр поясницу (старики): кисть за спину на поясницу, прогнулся назад, потёр, выпрямился с кряхтением
    "fidget_back": [
        (0, {}),
        (.5, {"R": (-.13, .15, 1.02), "Rp": (-1, .7, .1), "spine": (-4, 0, 0), "head": (-4, 0, 0)}),
        (.9, {"R": (-.10, .16, 1.06), "Rp": (-1, .7, .1), "spine": (-10, 0, 0), "head": (-10, 0, 0),
              "move": (0, -.02, 0)}),
        (1.2, {"R": (-.14, .15, 1.00), "Rp": (-1, .7, .1), "spine": (-8, 0, 0), "head": (-8, 0, 0)}),
        (1.5, {"R": (-.10, .16, 1.05), "Rp": (-1, .7, .1), "spine": (-10, 0, 0), "head": (-9, 0, 0)}),
        (2.2, {}),
    ],
    # --- хозяин салуна, повар (Мо): характер в стойке
    # руки в боки: кулаки на пояс, грудь вперёд, огляделся по-хозяйски
    "fidget_akimbo": [
        (0, {}),
        (.5, {**AKIMBO, "head": (0, 0, 0)}),
        (1.1, {**AKIMBO, "head": (-2, -22, 0)}),
        (1.8, {**AKIMBO, "head": (-2, 20, 0)}),
        (2.4, {**AKIMBO, "head": (0, 0, 0)}),
        (3.0, {}),
    ],
    # похлопал по пузу: ладонь на живот, два хлопка, довольно откинулся
    "fidget_belly": [
        (0, {}),
        (.45, {"R": (-.07, -.26, 1.12), "Rp": (-1, -.3, -.4), "spine": (-5, 0, 0), "head": (-4, 0, 0),
               "rot": {"RightHand": (0, 0, -70)}}),
        (.62, {"R": (-.07, -.32, 1.15), "Rp": (-1, -.3, -.4), "spine": (-5, 0, 0), "head": (-4, 0, 0),
               "rot": {"RightHand": (0, 0, -70)}}),
        (.78, {"R": (-.07, -.26, 1.12), "Rp": (-1, -.3, -.4), "spine": (-6, 0, 0), "head": (-5, 0, 0),
               "rot": {"RightHand": (0, 0, -70)}}),
        (.95, {"R": (-.07, -.32, 1.15), "Rp": (-1, -.3, -.4), "spine": (-6, 0, 0), "head": (-5, 0, 0),
               "rot": {"RightHand": (0, 0, -70)}}),
        (1.12, {"R": (-.07, -.26, 1.12), "Rp": (-1, -.3, -.4), "spine": (-8, 0, 0), "head": (-8, 0, 0),
                "rot": {"RightHand": (0, 0, -70)}}),
        (1.8, {}),
    ],
    # вытер руки о фартук: обе ладони по бёдрам спереди сверху вниз, дважды, глянул на ладони
    "fidget_apron": [(0, {})] + [
        (.45 + i * .32, {"R": (-.14, -.26, 1.0 - .14 * (i % 2)), "L": (.14, -.26, .86 + .14 * (i % 2)),
                         "Rp": (-1, -.2, 0), "Lp": (1, -.2, 0), "spine": (6, 0, 0), "head": (16, 0, 0),
                         "rot": {"RightHand": (0, 0, -80), "LeftHand": (0, 0, 80)}})
        for i in range(4)
    ] + [
        (1.9, {"R": (-.10, -.36, 1.30), "L": (.10, -.36, 1.30), "Rp": (-1, .2, -.5), "Lp": (1, .2, -.5),
               "head": (22, 0, 0), "rot": {"RightHand": (0, 0, 90), "LeftHand": (0, 0, -90)}}),
        (2.3, {"R": (-.10, -.36, 1.30), "L": (.10, -.36, 1.30), "Rp": (-1, .2, -.5), "Lp": (1, .2, -.5),
               "head": (20, 0, 0), "rot": {"RightHand": (0, 0, 90), "LeftHand": (0, 0, -90)}}),
        (2.9, {}),
    ],
    # мешает в котле: правая водит по кругу перед собой на уровне пояса, левая на боку, взгляд в котёл
    "fidget_stir": [(0, {})] + [
        (.5 + i * .2, {"R": (-.06 + .07 * math.cos(i * 1.3), -.48 + .07 * math.sin(i * 1.3), 1.02),
                       "Rp": (-1, .2, -.3), "L": AKIMBO["L"], "Lp": AKIMBO["Lp"],
                       "spine": (12, 0, 0), "head": (24, 0, 0), "rot": {"RightHand": (0, 0, -40)}})
        for i in range(10)
    ] + [(2.9, {})],
    # попробовал с половника: кисть ко рту, подул, хлебнул, пожевал губами, одобрительно кивнул
    "fidget_taste": [
        (0, {}),
        (.55, {"R": (-.04, -.18, 1.58), "Rp": (-1, .3, -.8), "head": (6, 0, 0), "rot": {"RightHand": (0, 0, -40)}}),
        (.9, {"R": (-.03, -.15, 1.60), "Rp": (-1, .3, -.8), "head": (-6, 0, 0), "spine": (-2, 0, 0),
              "rot": {"RightHand": (0, 0, -40)}}),
        (1.3, {"R": (-.12, -.26, 1.30), "Rp": (-1, .3, -.6), "head": (-4, 6, 0)}),
        (1.6, {"R": (-.12, -.26, 1.30), "Rp": (-1, .3, -.6), "head": (-4, -6, 0)}),
        (1.85, {"R": (-.12, -.26, 1.28), "Rp": (-1, .3, -.6), "head": (12, 0, 0)}),
        (2.05, {"R": (-.12, -.26, 1.28), "Rp": (-1, .3, -.6), "head": (-2, 0, 0)}),
        (2.25, {"R": (-.12, -.26, 1.28), "Rp": (-1, .3, -.6), "head": (10, 0, 0)}),
        (2.9, {}),
    ],
}


# ---------------------------------------------------------------- поза
def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def field(pose, key):
    if key in ("R", "L"):
        return pose.get(key, NEUTRAL[key])
    if key in ("Rp", "Lp"):
        return pose.get(key, POLE[key[0]])
    if key == "hips":
        return (pose.get("hips", 0),)
    if key == "pin":
        return (pose.get("pin", 1.0),)     # 1 — ступни прибиты к полу, 0 — ноги по своим углам (падение)
    return pose.get(key, (0, 0, 0))     # spine, head, body (повороты) и move (сдвиг таза, м)


def sample(keys, frame):
    """Поза в кадре: между ключами — плавно (ease in-out)."""
    times = [sec(t) for t, _ in keys]
    if frame <= times[0]:
        return keys[0][1] | {}
    for (t0, a), (t1, b), f0, f1 in zip(keys, keys[1:], times, times[1:]):
        if frame <= f1:
            t = (frame - f0) / max(1, f1 - f0)
            t = t * t * (3 - 2 * t)
            out = {}
            for k in ("spine", "head", "body", "move", "R", "L", "Rp", "Lp", "hips", "pin"):
                out[k] = lerp(field(a, k), field(b, k), t)
            out["hips"], out["pin"] = out["hips"][0], out["pin"][0]
            bones = set(a.get("rot", {})) | set(b.get("rot", {}))
            out["rot"] = {n: lerp(a.get("rot", {}).get(n, (0, 0, 0)), b.get("rot", {}).get(n, (0, 0, 0)), t)
                          for n in bones}
            return out
    return keys[-1][1] | {}


def local_turn(arm, name, deg):
    """Поворот кости в осях тела (повёрнутых вместе с родителем) → её локальный кватернион."""
    rest = arm.data.bones[name].matrix_local.to_quaternion()
    q = Euler([math.radians(v) for v in deg], "XYZ").to_quaternion()
    return rest.inverted() @ q @ rest


def point(arm, name, direction):
    """Развернуть кость хвостом в направлении (кратчайшим поворотом от того, куда её привёл родитель)."""
    pb = arm.pose.bones[name]
    cur = pb.matrix.to_quaternion()
    q = (cur @ Y).rotation_difference(direction)
    pb.matrix = Matrix.LocRotScale(pb.matrix.translation, q @ cur, None)
    bpy.context.view_layer.update()


def ik2(s, t, l1, l2, pole):
    d = (t - s).length
    d = max(abs(l1 - l2) + 1e-3, min(l1 + l2 - 1e-3, d))
    u = (t - s).normalized()
    x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0, l1 * l1 - x * x))
    p = pole - u * pole.dot(u)
    p = p.normalized() if p.length > 1e-6 else Vector((0, 1, 0))
    e = s + u * x + p * h
    return e, s + u * d


def apply(arm, pose):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location, pb.rotation_quaternion = (0, 0, 0), (1, 0, 0, 0)
    turns = {}
    for key, parts in SPLIT.items():
        v = field(pose, key)
        for bone, share in parts:
            turns[bone] = tuple(x * share for x in v)
    turns["Hips"] = field(pose, "body")
    for bone, v in pose.get("rot", {}).items():
        turns[bone] = tuple(a + b for a, b in zip(turns.get(bone, (0, 0, 0)), v))
    for bone, v in turns.items():
        arm.pose.bones[P + bone].rotation_quaternion = local_turn(arm, P + bone, v)
    hips = arm.pose.bones[P + "Hips"]
    dz = field(pose, "hips")[0]
    move = Vector(field(pose, "move")) + Vector((0, 0, dz))
    hips.location = arm.data.bones[P + "Hips"].matrix_local.to_quaternion().inverted() @ move
    bpy.context.view_layer.update()
    # руки: цели заданы в покое тела и едут вместе с грудью
    chest = arm.pose.bones[P + "Spine2"]
    c_rest = arm.data.bones[P + "Spine2"].matrix_local
    turn = chest.matrix.to_quaternion() @ c_rest.to_quaternion().inverted()
    for key, (side, _) in SIDES.items():
        up, fore = P + side + "Arm", P + side + "ForeArm"
        hand_rot = arm.pose.bones[P + side + "Hand"].rotation_quaternion.copy()
        target = chest.matrix.translation + turn @ (Vector(field(pose, key)) - c_rest.translation)
        pole = turn @ Vector(field(pose, key + "p"))
        s = arm.pose.bones[up].matrix.translation
        elbow, wrist = ik2(s, target, arm.data.bones[up].length, arm.data.bones[fore].length, pole)
        point(arm, up, (elbow - s).normalized())
        point(arm, fore, (wrist - elbow).normalized())
        arm.pose.bones[P + side + "Hand"].rotation_quaternion = hand_rot
    bpy.context.view_layer.update()
    plant(arm, field(pose, "pin")[0])


def plant(arm, pin):
    """Ступни на полу: ноги — IK из двух костей к месту ступни в покое, колено — вперёд по тазу.
    pin 0…1 смешивает с углами ног из позы (падение — ноги свободны)."""
    if pin <= 0:
        return
    hips = arm.pose.bones[P + "Hips"]
    knee = hips.matrix.to_quaternion() @ arm.data.bones[P + "Hips"].matrix_local.to_quaternion().inverted() \
        @ Vector((0, -1, 0))
    knee.z = 0
    knee = knee.normalized() if knee.length > 1e-3 else Vector((0, -1, 0))
    for side in ("Left", "Right"):
        up, low, foot = P + side + "UpLeg", P + side + "Leg", P + side + "Foot"
        h = arm.pose.bones[up].matrix.translation.copy()
        fk1 = arm.pose.bones[up].matrix.to_quaternion() @ Y
        fk2 = arm.pose.bones[low].matrix.to_quaternion() @ Y
        target = arm.data.bones[foot].head_local.copy()
        knee_at, ankle = ik2(h, target, arm.data.bones[up].length, arm.data.bones[low].length,
                             knee + Vector((0, 0, .15)))
        ik1, ik2_ = (knee_at - h).normalized(), (ankle - knee_at).normalized()
        point(arm, up, (fk1 * (1 - pin) + ik1 * pin).normalized())
        point(arm, low, (fk2 * (1 - pin) + ik2_ * pin).normalized())
        fb = arm.pose.bones[foot]          # стопа плашмя, как в покое
        flat = fb.matrix.to_quaternion().slerp(arm.data.bones[foot].matrix_local.to_quaternion(), pin)
        fb.matrix = Matrix.LocRotScale(fb.matrix.translation, flat, None)
        bpy.context.view_layer.update()


# Инерция: голова, кисти, предплечья догоняют корпус с запаздыванием и чуть докачиваются
# (пружина на локальном повороте кости). (жёсткость, затухание) — меньше жёсткость, больше запаздывание.
SPRING = {"Head": (17, .5), "Neck": (22, .6), "LeftHand": (19, .45), "RightHand": (19, .45),
          "LeftForeArm": (26, .6), "RightForeArm": (26, .6), "Spine2": (30, .7)}


def springy(series, stiff, damp, dt=1 / FPS):
    """series — кватернионы по кадрам; возвращает «догоняющие» (пружина второго порядка)."""
    x = Vector(series[0][:])
    v = Vector((0, 0, 0, 0))
    out = [series[0].copy()]
    for q in series[1:]:
        t = Vector(q[:])
        if t.dot(x) < 0:
            t = -t
        for _ in range(4):                 # мелкие шаги — устойчиво при большой жёсткости
            a = (t - x) * stiff * stiff - v * 2 * damp * stiff
            v += a * dt / 4
            x += v * dt / 4
        out.append(Quaternion(x).normalized())
    return out


def bake(arm, name, keys, spring=True):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data_create()
    arm.animation_data.use_nla = False      # дорожки прошлых клипов не подмешиваются в позу
    bpy.context.scene.frame_set(0)
    arm.animation_data.action = act
    last = sec(keys[-1][0])
    rots, locs = {pb.name: [] for pb in arm.pose.bones}, []
    for f in range(last + 1):
        apply(arm, sample(keys, f))
        for pb in arm.pose.bones:
            rots[pb.name].append(pb.rotation_quaternion.copy())
        locs.append(arm.pose.bones[P + "Hips"].location.copy())
    if spring:
        for bone, (k, z) in SPRING.items():
            rots[P + bone] = springy(rots[P + bone], k, z)
    for f in range(last + 1):
        for pb in arm.pose.bones:
            pb.rotation_quaternion = rots[pb.name][f]
            pb.keyframe_insert("rotation_quaternion", frame=f)
        hips = arm.pose.bones[P + "Hips"]
        hips.location = locs[f]
        hips.keyframe_insert("location", frame=f)
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 0, act)
    arm.animation_data.action = None
    return act


def main(clips, default_out, post=None):
    """post(arm, имя, действие) — доработка после ключей (deaths.py: физика падения)."""
    out = mannequin.ARGS[0] if mannequin.ARGS else default_out
    only = [a for a in mannequin.ARGS[1:] if a in clips] or list(clips)
    arm = mannequin.build()
    for name in only:
        act = bake(arm, name, clips[name])
        if post:
            post(arm, name, act)
        print(name, sec(clips[name][-1][0]) + 1, "кадров")
    arm.animation_data.use_nla = True       # экспорт берёт клипы из дорожек
    bpy.context.scene.render.fps = FPS      # ключи — в кадрах при FPS: иначе glTF пересчитает по 24 и ускорит
    mannequin.export(out)
    print("->", out)


def mirror(keys):
    """Зеркало справа налево (R↔L, X и повороты вокруг Y/Z — с обратным знаком), как deaths.mirror."""
    def m3(v):
        return (v[0], -v[1], -v[2])

    def swap(name):
        return name.replace("Left", "@").replace("Right", "Left").replace("@", "Right")
    out = []
    for t, pose in keys:
        q = {}
        for k, v in pose.items():
            if k in ("spine", "head", "body"):
                q[k] = m3(v)
            elif k == "move":
                q[k] = (-v[0], v[1], v[2])
            elif k in ("R", "L", "Rp", "Lp"):
                q[k.replace("R", "#").replace("L", "R").replace("#", "L")] = (-v[0], v[1], v[2])
            elif k == "rot":
                q[k] = {swap(n): m3(r) for n, r in v.items()}
            else:
                q[k] = v
        out.append((t, q))
    return out


# левой рукой — для тех, у кого правая занята (клюка, сковородка, верёвка): build_city берёт fidget_*_l
CLIPS.update({n + "_l": mirror(k) for n, k in list(CLIPS.items())})


if __name__ == "__main__":
    main(CLIPS, "/tmp/fidgets.glb")
