"""Перенос движения с одного скелета Mixamo на другой (внутри Blender).

Скелеты у моделей Tripo ставятся автоматически: имена костей одинаковые, а оси костей в покое и пропорции —
у каждого свои. Поэтому копировать локальные повороты нельзя (у чужого героя вывернет руку).
Переносим «отклонение от позы покоя» в общем пространстве скелета:
    поворот_цели = (поза_донора · покой_донора⁻¹) · покой_цели
а смещение таза масштабируем по высоте таза (низкий Мо не подпрыгивает как долговязый Дейл).
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector


def short(name):
    return name.split(":")[-1]


def chain(arm):
    """Кости от корня к листьям — родителя ставим раньше ребёнка."""
    out = []

    def walk(b):
        out.append(b.name)
        for c in b.children:
            walk(c)
    for b in arm.data.bones:
        if b.parent is None:
            walk(b)
    return out


def hips_of(arm):
    return next((b for b in arm.data.bones if short(b.name) == "Hips"),
                next(b for b in arm.data.bones if b.parent is None))


def facing(arm):
    """Куда смотрит скелет в покое (мир, по земле): от пяток к носкам."""
    mw = arm.matrix_world
    v = Vector((0, 0, 0))
    for side in ("Left", "Right"):
        foot = next((b for b in arm.data.bones if short(b.name) == side + "Foot"), None)
        toe = next((b for b in arm.data.bones if short(b.name) == side + "ToeBase"), None)
        if foot and toe:
            v += mw @ toe.head_local - mw @ foot.head_local
    v.z = 0
    return v.normalized() if v.length > 1e-6 else Vector((0, -1, 0))


def retarget(src, act, dst, name):
    """src, dst — объекты-арматуры; act — действие донора. Возвращает новое действие цели."""
    sc = bpy.context.scene
    ad = src.animation_data or src.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot") and ad.action_slot is None and act.slots:
        ad.action_slot = act.slots[0]
    by_short = {short(b.name): b.name for b in src.data.bones}
    pairs = [(n, by_short.get(short(n))) for n in chain(dst)]
    rs, rd = src.matrix_world.to_quaternion(), dst.matrix_world.to_quaternion()
    # пространство донора → пространство цели; плюс разворот «перёд донора → перёд цели»: у Tripo и Mixamo
    # перёд внутри скелета бывает по разным осям, без этого наклон вперёд стал бы наклоном вбок
    a, b = facing(src), facing(dst)
    face = Quaternion((0, 0, 1), math.atan2(a.x * b.y - a.y * b.x, a.dot(b)))   # строго вокруг вертикали
    conv = rd.inverted() @ face @ rs
    sh, dh = hips_of(src), hips_of(dst)
    # единицы скелета: FBX от Mixamo — сантиметры с масштабом объекта 0.01, Tripo/GLB — метры (1.0);
    # смещение таза берётся в единицах донора — переводим в единицы цели (у GLB-доноров множитель ровно 1)
    units = src.matrix_world.to_scale().z / dst.matrix_world.to_scale().z
    ratio = ((dst.matrix_world @ dh.head_local).z - dst.matrix_world.translation.z) / \
            max(1e-6, (src.matrix_world @ sh.head_local).z - src.matrix_world.translation.z)
    new = bpy.data.actions.new(name)
    new.use_fake_user = True
    dad = dst.animation_data or dst.animation_data_create()
    dad.action = new
    for pb in dst.pose.bones:
        pb.rotation_mode = "QUATERNION"
    f0, f1 = (int(round(v)) for v in act.frame_range)
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for pb in dst.pose.bones:
            pb.location, pb.rotation_quaternion = (0, 0, 0), (1, 0, 0, 0)
        bpy.context.view_layer.update()
        for dn, sn in pairs:
            if sn is None:
                continue
            spb, dpb = src.pose.bones[sn], dst.pose.bones[dn]
            s_rest, d_rest = src.data.bones[sn].matrix_local, dst.data.bones[dn].matrix_local
            delta = spb.matrix.to_quaternion() @ s_rest.to_quaternion().inverted()
            delta = conv @ delta @ conv.inverted()
            # покой у скелетов разный (у одного руки «А», у другого «Т»): сперва доворачиваем
            # кость цели в направление кости донора в покое, тогда руки повторят абсолютное
            # направление, а не «на сколько отклонились от своего покоя»
            s_dir = conv @ (s_rest.to_quaternion() @ Vector((0, 1, 0)))
            d_dir = d_rest.to_quaternion() @ Vector((0, 1, 0))
            align = d_dir.rotation_difference(s_dir)
            rot = delta @ align @ d_rest.to_quaternion()
            if dn == dh.name:
                move = conv @ (spb.matrix.translation - s_rest.translation)
                loc = d_rest.translation + move * (ratio * units)
            else:
                loc = dpb.matrix.translation          # голова кости — там, куда её привёл родитель
            dpb.matrix = Matrix.LocRotScale(loc, rot, None)
            bpy.context.view_layer.update()
            dpb.keyframe_insert("rotation_quaternion", frame=f)
            if dn == dh.name:
                dpb.keyframe_insert("location", frame=f)
    dad.action = None
    return new
