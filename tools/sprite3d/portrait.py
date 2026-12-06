"""Портрет жителя для окна диалога и торговли: 3D-модель по пояс, три четверти, тёплый свет.

Запуск (внутри Blender), по одному актёру:
  blender -b -P tools/sprite3d/portrait.py -- --model art_source/3d/CITY/KEY/rig.glb --out portrait.png

Поза — первая поза стойки манекена (у Tripo-модели покой — Т-поза с разведёнными руками).
Камера с перспективой (85 мм), чуть выше груди, смотрит в лицо; кадр — от макушки до пояса.
Свет как у портрета у костра: тёплый ключевой спереди-сбоку, холодный контровой сзади, тёмный фон
прозрачный — фон и рамку рисует игра. Всех сразу — tools/sprite3d/portraits.py.
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../art_source/3d/_lib")
SIZE = 512


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--yaw", type=float, default=22, help="поворот на камеру, градусы (три четверти)")
    p.add_argument("--rest", action="store_true", help="поза покоя модели, без стойки манекена (горбуны: перенос ломает сетку)")
    p.add_argument("--span", type=float, default=0.40, help="доля роста в кадре по вертикали")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def light(name, kind, energy, color, loc, target, size=1.0):
    ob = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
    ob.data.energy, ob.data.color = energy, color
    if kind == "AREA":
        ob.data.size = size
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def main():
    a = args()
    sc, cam = R.setup_scene("auto")
    for o in [o for o in sc.collection.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    if sc.render.engine.startswith("BLENDER_EEVEE"):
        sc.eevee.taa_render_samples = 32
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .25

    objs, arm, meshes = R.load_model(a.model)
    if arm and not a.rest:
        try:
            idle = R.actions_from(os.path.join(LIB, "mannequin.glb"), arm, "idle", clip="idle")
            if idle:
                R.set_action(arm, idle[0])
                sc.frame_set(int(idle[0].frame_range[0]))
        except SystemExit as e:
            print("стойки нет, Т-поза:", e)
    bpy.context.view_layer.update()
    lo, hi = R.rest_bounds(meshes)
    h = hi.z - lo.z
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    top = hi.z
    if arm:   # по голове, а не по рамке фигуры (руки и сумки уводят центр вбок)
        head = next((pb for pb in arm.pose.bones if pb.name.split(":")[-1] in ("Head", "head")), None)
        hp = arm.matrix_world @ head.head if head else None
        if hp is not None and hp.z > lo.z + h * 0.72:   # кость головы легла криво (горбун) — не верим ей
            cx, cy = hp.x, hp.y

    fwd = {"-Y": Vector((0, -1, 0)), "+Y": Vector((0, 1, 0)), "+X": Vector((1, 0, 0)), "-X": Vector((-1, 0, 0))}[
        R.detect_forward(arm) if arm else "-Y"]
    yaw = math.radians(a.yaw)
    side = Vector((-fwd.y, fwd.x, 0))
    view = (fwd * math.cos(yaw) + side * math.sin(yaw)).normalized()   # откуда смотрит камера

    cam.data.type = "PERSP"
    cam.data.lens = 85
    cam.data.sensor_width = cam.data.sensor_height = 36
    cam.data.sensor_fit = "VERTICAL"
    span = h * a.span
    look = Vector((cx, cy, top - span / 2 + h * 0.035))   # над макушкой — воздух
    dist = (span / 2) / math.tan(math.atan(18 / 85)) * 1.05
    cam.location = look + view * dist + Vector((0, 0, h * 0.03))
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_start, cam.data.clip_end = 0.01, dist * 4

    up = Vector((0, 0, 1))
    c = Vector((cx, cy, hi.z - h * 0.2))
    light("Key", "AREA", 70 * h * h, (1, .80, .58), c + (fwd - side * 0.9) * h * 0.9 + up * h * 0.45, c, h * 0.6)
    light("Fill", "AREA", 18 * h * h, (.62, .70, .90), c + (fwd + side * 1.1) * h * 0.9, c, h * 0.8)
    light("Rim", "AREA", 160 * h * h, (1, .72, .45), c - fwd * h * 0.9 + side * h * 0.5 + up * h * 0.4, c, h * 0.4)

    sc.render.filepath = os.path.abspath(a.out)
    bpy.ops.render.render(write_still=True)
    print("портрет:", a.out)


if __name__ == "__main__":
    main()
