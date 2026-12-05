"""Ошмётки для крит-смертей — рендер кусков с той же 3D-модели (внутри Blender).

  blender -b -P tools/sprite3d/pieces.py -- --model hero.glb --out DIR --actor ID --height 130

→ DIR/ID_parts.png  — 5 фаз × 8 строк по 64 px: 0 голова, 1 рука, 2 нога, 3 кусок мяса,
                      4 оружие (--prop), 5 кость, 6 клочья (разрыв в клочья), 7 предплечье (очередь)
→ DIR/ID_halves.png — 5 фаз × 8 строк (направления) по 96 px: верхняя половина тела
Фазы 0–3 — кувырок в полёте, 4 — лежит на земле (так читает src/gore.py / creature_battle.part_image).
Масштаб тот же, что у героя в кадре (рост --height px), куски не крупнее и не мельче тела;
нога выше клетки 64 — ужимается, чтобы влезть.
Срез — изнанка сетки, её gore3d красит мясом.
"""
import argparse
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render  # noqa: E402
from gore3d import FLESH, Gore  # noqa: E402

PART_ROWS = [("Head",), ("RightArm",), ("RightUpLeg",), "meat", None, "bone", "shred", ("LeftForeArm",)]
PART, HALF = 64, 96
# кувырок: четыре положения в полёте и «лёг»
TUMBLE = [(0, 0, 0), (90, 25, 0), (180, 0, 30), (270, -25, 0)]
LYING = (0, 90, 25)     # лёг плашмя: длинная ось вдоль земли поперёк кадра (а не «столбиком» на камеру)


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--actor", required=True)
    p.add_argument("--height", type=float, default=130)
    p.add_argument("--forward", default="auto")
    p.add_argument("--engine", default="auto")
    p.add_argument("--prop", help="оружие .glb — строка 4 (вылетает из рук при смерти)")
    p.add_argument("--pose", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                                   "art_source", "3d", "_lib", "deaths.glb") + ":die",
                   help="донор.glb:клип — первый кадр даёт стойку (руки опущены, а не «Т»)")
    p.add_argument("--style", default="", help="походка (render.py) — ошмёткам не нужна, принимается для общих аргументов")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def material(name, rgb, rough=.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def lib_model(kind, size, long_z=False):
    """Рисованный кусок из art_source/3d/_lib/gore/<kind>.glb (Tripo): по центру, наибольший размер — size м;
    long_z — длинной осью вдоль Z (как кости конечностей: LYING кладёт его на землю)."""
    from gore3d import LIB
    path = LIB / f"{kind}.glb"
    if not path.exists():
        return None
    objs = render.import_glb(path)
    ms = [o for o in objs if o.type == "MESH"]
    for o in ms:
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in objs:
        if o not in ms:
            bpy.data.objects.remove(o, do_unlink=True)
    pts = [v.co for o in ms for v in o.data.vertices]
    lo = Vector([min(q[i] for q in pts) for i in range(3)])
    hi = Vector([max(q[i] for q in pts) for i in range(3)])
    ext = hi - lo
    m = Matrix.Diagonal((*(Vector((1, 1, 1)) * (size / max(ext))), 1)) @ Matrix.Translation(-(lo + hi) / 2)
    if long_z:
        ax = max(range(3), key=lambda i: ext[i])
        if ax != 2:
            m = Matrix.Rotation(math.pi / 2, 4, "Y" if ax == 0 else "X") @ m
    for o in ms:
        o.data.transform(m)
    return ms


def meat():
    """Кусок мяса: рисованный (Tripo), запасной — бугристый комок."""
    lib = lib_model("meat", .24)
    if lib:
        return lib
    rnd = random.Random(7)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.11)
    ob = bpy.context.object
    for v in ob.data.vertices:
        v.co *= .75 + .5 * rnd.random()
        v.co.z *= .7
    ob.data.materials.append(material("meat", FLESH, .35))
    bpy.ops.object.shade_smooth()
    return [ob]


def shred():
    """Клочья: несколько рваных кусочков плоти с осколком — для разрыва головы/корпуса.
    Крупнее жизни: в настоящую величину на спрайте это 2–3 пикселя, их не видно."""
    lib = lib_model("meat", .17)
    if lib:
        return lib
    rnd = random.Random(11)
    out = []
    for i in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.04 + .015 * rnd.random(),
                                              location=(rnd.uniform(-.06, .06), rnd.uniform(-.045, .045),
                                                        rnd.uniform(-.04, .04)))
        ob = bpy.context.object
        for v in ob.data.vertices:
            v.co *= .6 + .7 * rnd.random()
        ob.data.materials.append(material("shred", (FLESH[0] * 1.2, FLESH[1], FLESH[2]), .3))
        out.append(ob)
    bpy.ops.mesh.primitive_cube_add(size=.03, location=(.05, 0, .03))
    chip = bpy.context.object
    chip.scale = (1, .5, .3)
    chip.data.materials.append(material("chip", (.86, .80, .66), .6))
    out.append(chip)
    return out


def bone():
    """Обломок кости: стержень с утолщением на конце."""
    # вдоль Z, как кости конечностей: тогда LYING кладёт его на землю, а не ставит торчком
    lib = lib_model("bone", .18, long_z=True)
    if lib:
        return lib
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.014, depth=.16)
    shaft = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=.026, location=(0, 0, .08))
    knob = bpy.context.object
    m = material("bone", (.86, .80, .66), .6)
    for o in (shaft, knob):
        o.data.materials.append(m)
    return [shaft, knob]


class Shooter:
    """Камера на кусок: центр куска в центре клетки, масштаб героя."""
    def __init__(self, sc, cam, root, ppm):
        self.sc, self.cam, self.root, self.ppm = sc, cam, root, ppm
        cam.data.shift_x = cam.data.shift_y = 0

    def shoot(self, objs, cell, path, rot, yaw=0.0):
        sc = self.sc
        sc.render.resolution_x = sc.render.resolution_y = cell * render.SS
        self.root.rotation_euler = (0, 0, 0)
        self.root.location = (0, 0, 0)
        # вращаем вокруг центра куска: центр в 0, потом поворот
        bpy.context.view_layer.update()
        lo, hi = render.rest_bounds(objs)
        centre = (lo + hi) / 2
        self.root.location = -centre
        bpy.context.view_layer.update()
        spin = Euler([math.radians(v) for v in rot], "XYZ").to_matrix().to_4x4()
        turn = Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()
        self.root.matrix_world = spin @ turn @ self.root.matrix_world   # сперва лицом по направлению, потом кувырок
        bpy.context.view_layer.update()
        lo, hi = render.rest_bounds(objs)
        # размер на экране: по X ширина, по Y — проекция под 30°
        size = max(hi.x - lo.x, (hi.z - lo.z) * math.cos(render.ELEV) + (hi.y - lo.y) * math.sin(render.ELEV))
        ppm = min(self.ppm, cell * .94 / max(size, 1e-6))
        self.cam.data.ortho_scale = cell / ppm
        mid = (lo + hi) / 2
        self.root.location -= Vector((mid.x, 0, 0))
        # вертикаль кадра: центр куска в центре клетки
        c = self.cam
        view = c.matrix_world.to_quaternion() @ Vector((0, 1, 0))
        bpy.context.view_layer.update()
        lo, hi = render.rest_bounds(objs)
        mid = (lo + hi) / 2
        up = view.normalized()
        c.data.shift_y = mid.dot(up) / (cell / ppm)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)


def sheet(paths, cell, out, cols=5):
    """Склейка кадров кусков в лист (Pillow в Blender нет — читаем пиксели самим Blender'ом)."""
    rows = len(paths)
    W, H = cols * cell, rows * cell
    px = [0.0] * (W * H * 4)
    for r, row in enumerate(paths):
        for c, p in enumerate(row):
            if not p:
                continue
            im = bpy.data.images.load(p)
            im.scale(cell, cell)
            src = list(im.pixels)
            bpy.data.images.remove(im)
            for y in range(cell):
                # пиксели Blender'а — снизу вверх; строка листа r сверху
                dy = (rows - 1 - r) * cell + y
                s = y * cell * 4
                d = (dy * W + c * cell) * 4
                px[d:d + cell * 4] = src[s:s + cell * 4]
    img = bpy.data.images.new("sheet", W, H, alpha=True)
    img.pixels = px
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()


def main():
    a = args()
    sc, cam = render.setup_scene(a.engine)
    objs, arm, meshes = render.load_model(a.model)
    if a.forward == "auto":
        a.forward = render.detect_forward(arm)
    if arm and a.pose:
        path, _, clip = a.pose.partition(":")
        act = render.actions_from(path, arm, "pose", clip or None)[0]
        render.set_action(arm, act)
        sc.frame_set(int(act.frame_range[0]))
    root = bpy.data.objects.new("Pivot", None)
    sc.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    lo, hi = render.rest_bounds(meshes)
    ppm = a.height / ((hi.z - lo.z) * math.cos(render.ELEV))
    gore = Gore(meshes, arm, root)
    gore.begin("", hi.z - lo.z)
    shot = Shooter(sc, cam, root, ppm)
    tmp = os.path.join(a.out, "_pieces")
    os.makedirs(tmp, exist_ok=True)
    fwd = render.yaw_for(0, a.forward)

    def hide(objs_, flag):
        for o in objs_:
            o.hide_render = flag

    parts = []
    for r, what in enumerate(PART_ROWS):
        row = []
        if what is None:                      # оружие: та же модель, что в руке (render.py --prop)
            if not a.prop:
                parts.append([None] * 5)
                continue
            hide(meshes, True)
            extra = [o for o in render.import_glb(a.prop) if o.type == "MESH"]
            k = (hi.z - lo.z) / render.Prop.HUMAN_M
            for o in extra:
                o.parent = root
                o.scale = (k, k, k)
            for kk, rot in enumerate(TUMBLE + [LYING]):
                p = os.path.join(tmp, f"part{r}_{kk}.png")
                shot.shoot(extra, PART, p, (rot[0] + 90, rot[1], rot[2]), fwd)
                row.append(p)
            for o in extra:
                bpy.data.objects.remove(o, do_unlink=True)
            hide(meshes, False)
            parts.append(row)
            continue
        if isinstance(what, tuple):
            mods = gore.keep_only(what)
            subject, extra = meshes, []
        else:
            hide(meshes, True)
            extra = {"meat": meat, "bone": bone, "shred": shred}[what]()
            for o in extra:
                o.parent = root
            subject = extra
        for k, rot in enumerate(TUMBLE + [LYING]):
            p = os.path.join(tmp, f"part{r}_{k}.png")
            shot.shoot(subject, PART, p, rot, fwd)
            row.append(p)
        if isinstance(what, tuple):
            for o, m in zip(meshes, mods):
                o.modifiers.remove(m)
        else:
            for o in extra:
                bpy.data.objects.remove(o, do_unlink=True)
            hide(meshes, False)
        parts.append(row)
    sheet(parts, PART, os.path.join(a.out, f"{a.actor}_parts.png"))

    mods = gore.keep_only(("Spine1",))
    halves = []
    for i, d in enumerate(render.DIRECTIONS):
        row = []
        for k, rot in enumerate(TUMBLE + [LYING]):
            p = os.path.join(tmp, f"half{i}_{k}.png")
            shot.shoot(meshes, HALF, p, rot, render.yaw_for(i, a.forward))
            row.append(p)
        halves.append(row)
    for o, m in zip(meshes, mods):
        o.modifiers.remove(m)
    sheet(halves, HALF, os.path.join(a.out, f"{a.actor}_halves.png"))
    print("pieces ->", a.out)


main()
