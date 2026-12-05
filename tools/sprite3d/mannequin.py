"""Тестовый манекен со скелетом Mixamo — чтобы отлаживать конвейер, не тратя кредиты Tripo.

Запуск: blender -b -P tools/sprite3d/mannequin.py -- out.glb
Скелет назван как у Mixamo (mixamorig:Hips …), поэтому движения, купленные у Tripo
для настоящего героя, ложатся и на манекен. Свои клипы: idle (20 кадров), walk (32).
"""
import math
import sys

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "/tmp/mannequin.glb"
# variant "fat": ниже, шире, и оси костей нарочно повёрнуты — проверка переноса движений
FAT = "fat" in ARGS
NOCLIPS = "noclips" in ARGS
TPOSE = "tpose" in ARGS   # руки в покое горизонтально — как у части автоскелетов
P = "mixamorig:"

# имя: (родитель, голова, хвост) в метрах; рост ~1.75, лицом к -Y (вперёд в Blender)
BONES = {
    "Hips": (None, (0, 0, .95), (0, 0, 1.05)),
    "Spine": ("Hips", (0, 0, 1.05), (0, 0, 1.18)),
    "Spine1": ("Spine", (0, 0, 1.18), (0, 0, 1.31)),
    "Spine2": ("Spine1", (0, 0, 1.31), (0, 0, 1.44)),
    "Neck": ("Spine2", (0, 0, 1.44), (0, 0, 1.53)),
    "Head": ("Neck", (0, 0, 1.53), (0, 0, 1.75)),
    "LeftShoulder": ("Spine2", (.04, 0, 1.40), (.17, 0, 1.40)),
    "LeftArm": ("LeftShoulder", (.17, 0, 1.40), (.30, 0, 1.15)),
    "LeftForeArm": ("LeftArm", (.30, 0, 1.15), (.38, 0, .92)),
    "LeftHand": ("LeftForeArm", (.38, 0, .92), (.41, 0, .82)),
    "RightShoulder": ("Spine2", (-.04, 0, 1.40), (-.17, 0, 1.40)),
    "RightArm": ("RightShoulder", (-.17, 0, 1.40), (-.30, 0, 1.15)),
    "RightForeArm": ("RightArm", (-.30, 0, 1.15), (-.38, 0, .92)),
    "RightHand": ("RightForeArm", (-.38, 0, .92), (-.41, 0, .82)),
    "LeftUpLeg": ("Hips", (.10, 0, .95), (.11, 0, .52)),
    "LeftLeg": ("LeftUpLeg", (.11, 0, .52), (.12, .02, .09)),
    "LeftFoot": ("LeftLeg", (.12, .02, .09), (.12, -.10, .03)),
    "LeftToeBase": ("LeftFoot", (.12, -.10, .03), (.12, -.17, .03)),
    "RightUpLeg": ("Hips", (-.10, 0, .95), (-.11, 0, .52)),
    "RightLeg": ("RightUpLeg", (-.11, 0, .52), (-.12, .02, .09)),
    "RightFoot": ("RightLeg", (-.12, .02, .09), (-.12, -.10, .03)),
    "RightToeBase": ("RightFoot", (-.12, -.10, .03), (-.12, -.17, .03)),
}
RADIUS = {"Hips": .16, "Spine": .15, "Spine1": .16, "Spine2": .17, "Neck": .05, "Head": .10,
          "LeftArm": .05, "RightArm": .05, "LeftForeArm": .04, "RightForeArm": .04,
          "LeftHand": .04, "RightHand": .04, "LeftUpLeg": .07, "RightUpLeg": .07,
          "LeftLeg": .055, "RightLeg": .055, "LeftFoot": .045, "RightFoot": .045}
COLORS = {"Head": (.85, .62, .45), "Neck": (.85, .62, .45), "LeftHand": (.85, .62, .45),
          "RightHand": (.85, .62, .45), "LeftFoot": (.30, .20, .12), "RightFoot": (.30, .20, .12)}


def material(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
    return m


def shaped():
    bones = dict(BONES)
    if TPOSE:
        for side, sx in (("Left", 1), ("Right", -1)):
            bones[side + "Arm"] = (side + "Shoulder", (.17 * sx, 0, 1.40), (.47 * sx, 0, 1.40))
            bones[side + "ForeArm"] = (side + "Arm", (.47 * sx, 0, 1.40), (.71 * sx, 0, 1.40))
            bones[side + "Hand"] = (side + "ForeArm", (.71 * sx, 0, 1.40), (.81 * sx, 0, 1.40))
    if not FAT:
        return bones, RADIUS
    k = .82
    bones = {n: (p, tuple(v * (k if i == 2 else 1.25 if i == 0 else 1) for i, v in enumerate(h)),
                 tuple(v * (k if i == 2 else 1.25 if i == 0 else 1) for i, v in enumerate(t)))
             for n, (p, h, t) in bones.items()}
    radius = {n: r * (1.7 if n.startswith(("Spine", "Hips")) else 1.3) for n, r in RADIUS.items()}
    return bones, radius


def build():
    global BONES, RADIUS
    BONES, RADIUS = shaped()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm_data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (parent, head, tail) in BONES.items():
        b = arm_data.edit_bones.new(P + name)
        b.head, b.tail = Vector(head), Vector(tail)
        if FAT:
            b.roll = math.radians((sum(map(ord, name)) % 7) * 25)   # чужие оси у каждой кости
        if parent:
            b.parent = arm_data.edit_bones[P + parent]
            b.use_connect = Vector(head) == arm_data.edit_bones[P + parent].tail
    bpy.ops.object.mode_set(mode="OBJECT")
    # Одна сетка на всё тело со взвешиванием «одна кость — один кусок»: как у настоящего скина.
    parts = []
    for name, r in RADIUS.items():
        _, head, tail = BONES[name]
        h, t = Vector(head), Vector(tail)
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(t - h).length, vertices=12,
                                            location=(h + t) / 2)
        ob = bpy.context.object
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((t - h).normalized())
        if name == "Head":
            bpy.ops.object.shade_smooth()
        ob.data.materials.append(material(name, COLORS.get(name, (.55, .42, .30) if "Leg" in name
                                                            else (.62, .30, .22))))
        g = ob.vertex_groups.new(name=P + name)
        g.add(range(len(ob.data.vertices)), 1.0, "REPLACE")
        parts.append(ob)
    # нос — чтобы было видно, куда смотрит голова
    hz = BONES["Head"][1][2]
    hr = RADIUS["Head"]
    bpy.ops.mesh.primitive_cone_add(radius1=.03, depth=.08, location=(0, -hr - .01, hz + .11),
                                    rotation=(math.pi / 2, 0, 0))
    nose = bpy.context.object
    nose.data.materials.append(material("Nose", (.9, .2, .2)))
    nose.vertex_groups.new(name=P + "Head").add(range(len(nose.data.vertices)), 1.0, "REPLACE")
    parts.append(nose)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = "Body"
    body.parent = arm
    mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    return arm


def key(arm, frame, poses):
    for bone, (axis, deg) in poses.items():
        pb = arm.pose.bones[P + bone]
        pb.rotation_mode = "XYZ"
        e = [0, 0, 0]
        e["XYZ".index(axis)] = math.radians(deg)
        pb.rotation_euler = e
        pb.keyframe_insert("rotation_euler", frame=frame)


def clip(arm, name, frames, fn):
    act = bpy.data.actions.new(name)
    arm.animation_data_create()
    arm.animation_data.action = act
    for f in range(frames + 1):
        poses, lift = fn(f / frames * math.tau)
        key(arm, f, poses)
        hips = arm.pose.bones[P + "Hips"]
        hips.location = (0, lift, 0)  # локально по кости: Y вдоль кости = вверх
        hips.keyframe_insert("location", frame=f)
    act.use_fake_user = True
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 0, act)
    arm.animation_data.action = None


def walk(p):
    s = math.sin(p)
    return ({"LeftUpLeg": ("X", 28 * s), "RightUpLeg": ("X", -28 * s),
             "LeftLeg": ("X", -30 * max(0, -math.sin(p + .6))),
             "RightLeg": ("X", -30 * max(0, math.sin(p + .6))),
             "LeftArm": ("X", -22 * s), "RightArm": ("X", 22 * s),
             "Spine1": ("Y", 4 * s)}, .02 * abs(math.cos(p)))


def idle(p):
    return ({"Spine1": ("X", 1.5 * math.sin(p)), "Head": ("X", -1.5 * math.sin(p)),
             "LeftArm": ("Y", 2 * math.sin(p)), "RightArm": ("Y", -2 * math.sin(p))},
            -.004 * (1 - math.cos(p)))


def export(path, animations=True):
    bpy.context.scene.render.fps = 18      # клипы ключуются кадрами при 18 к/с — glTF пишет секунды по этой частоте
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_animations=animations,
                              export_animation_mode="NLA_TRACKS")


if __name__ == "__main__":
    arm = build()
    if not NOCLIPS:
        clip(arm, "idle", 60, idle)     # вдох-выдох ≈3.3 с при 18 к/с (живое дыхание, не одышка)
        clip(arm, "walk", 32, walk)
    export(OUT, not NOCLIPS)
    print("mannequin ->", OUT)
