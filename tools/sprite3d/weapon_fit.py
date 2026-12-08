"""Модель оружия из Tripo (weapon_art.py) → по правилу weapons.py → art_source/3d/_lib/weapons/<id>.glb.

  blender -b -P tools/sprite3d/weapon_fit.py -- [id …] [--check DIR]

Tripo кладёт предмет с картинки-профиля так: длина по Y (дуло / клинок — в +Y, как справа на картинке),
верх — +Z, толщина — X, размер ≈ 1 по длине. Здесь:
  стволы  — дуло в −Y, верх +Z, начало координат — в рукояти (там кисть), настоящая длина в метрах;
  клинки, копьё, метательное — остриё / верх в +Z, начало — середина рукояти (как заготовки knife, sledge);
  облегчение до FACES треугольников (текстура остаётся). Заготовки-коробки — в _lib/weapons_stub/ (один раз).
--check DIR — снимок каждого: профиль на сетке 10 см, красная точка — начало координат (кисть).
"""
import math
import os
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art_source/3d/_lib/weapons_src"
OUT = ROOT / "art_source/3d/_lib/weapons"
STUB = ROOT / "art_source/3d/_lib/weapons_stub"
FACES = 6000

# id: (вид, длина м, рукоять — доля длины от затыльника/торца, высота рукояти — доля высоты снизу)
SPEC = {
    "pistol": ("gun", .24, .18, .3), "pistol10": ("gun", .22, .2, .3), "laser_pistol": ("gun", .3, .22, .3),
    "sawedoff": ("gun", .48, .17, .32), "shotgun": ("gun", .98, .3, .35), "assault_rifle": ("gun", .88, .36, .35),
    "smg": ("gun", .55, .12, .32), "sniper": ("gun", 1.15, .33, .4), "flamer": ("gun", .62, .62, .55),
    "knife": ("blade", .3, .18, .5), "machete": ("blade", .6, .16, .5), "throw_knife": ("blade", .22, .2, .5),
    "spear": ("blade", 1.5, .42, .5), "hunting_rifle": ("gun", 1.1, .3, .38), "lmg": ("gun", 1.12, .35, .4),
    "sledge": ("blade", .9, .25, .5), "sharp_scrap": ("blade", .5, .15, .5), "cane": ("gun", .9, .05, .8),
    "boathook": ("blade", 1.6, .55, .5),  # 08.12: 2.2 м — бревно; бьёт как кувалда, хват у середины (крюк в кадре)
    "grenade": ("thrown", .11, .5, .5), "pulse_grenade": ("thrown", .12, .5, .5), "bottle": ("thrown", .27, .4, .5),
}


# поворот вокруг рукояти (+Z), градусы: у кувалды боёк смотрел вдоль предплечья — на махе вперёд шла рукоять
# (автор, 08.12); боёк — поперёк руки, туда, куда идёт кулак
TWIST = {"sledge": 90, "machete": 90, "boathook": 90}     # 08.12: мачете била «рукоятью» — кромка смотрела вдоль руки
# наклон рукояти вперёд, к продолжению предплечья, градусы, — только в клипах по маске (render.py Prop читает
# <id>.json рядом с моделью): на махе кувалда торчала вверх, как факел; в стойке — вдоль руки, висит у ноги
TILT = {"sledge": {"attack_*": 55, "*": 85},     # маски по порядку: первая подошедшая
        # 08.12: нож колол «кулаком» — лезвие торчало поперёк руки; на ударе остриё — вдоль руки, в противника
        "knife": {"attack_*": 90}, "sharp_scrap": {"attack_*": 90},
        "spear": {"attack_*": 90},               # бросок и укол — древко вдоль руки, не дубиной
        "machete": {"attack_*": 45},
        "boathook": {"attack_*": 55, "*": 85}}   # как кувалда (автор, 08.12)             # клинок впереди кулака: в цель приходит лезвие
# вторая рука на оружии: куда тянуть левое запястье (точка в осях модели, м; рукоять кувалды — по +Z от хвата
# правой), по маске клипа — render.py Prop ставит обратную кинематику на левую руку (автор, 08.12: «дотяни»)
LEFT = {"sledge": {"attack_*": [0, 0, -.2]},
        "boathook": {"attack_*": [0, 0, -.3]},           # как кувалда: левая ниже правой на древке
        "spear": {"attack_melee": [0, 0, .42]}}           # укол двумя руками; бросок — одной
# толщина (поперёк длины), доля: копьё Tripo толстое, как бревно (автор, 08.12)
THIN = {"spear": .5}
# осветление текстуры (подъём тёмных): после grade у кувалды ржавый боёк читался чёрным бруском (автор, 08.12)
BRIGHT = {"sledge": (.75, 1.12)}       # (гамма, усиление)
ALIGN = {"cane"}     # выпрямить по главной оси (наискось у Tripo)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def fit(wid):
    kind, length, along, high = SPEC[wid]
    clear()
    bpy.ops.import_scene.gltf(filepath=str(SRC / wid / "model.glb"))
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    for o in list(bpy.data.objects):          # пустые родители импорта
        if o is not ob:
            bpy.data.objects.remove(o)
    ob.matrix_world = ob.matrix_world.copy()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris > FACES:
        dec = ob.modifiers.new("dec", "DECIMATE")
        dec.ratio = FACES / tris
        bpy.ops.object.modifier_apply(modifier="dec")
    if wid in ALIGN:                         # Tripo положил предмет наискось: длинную ось (главную в XY) — на Y
        pts = [v.co for v in ob.data.vertices]
        mx = sum(p.x for p in pts) / len(pts)
        my = sum(p.y for p in pts) / len(pts)
        sxx = sum((p.x - mx) ** 2 for p in pts)
        syy = sum((p.y - my) ** 2 for p in pts)
        sxy = sum((p.x - mx) * (p.y - my) for p in pts)
        ang = 0.5 * math.atan2(2 * sxy, sxx - syy)       # угол главной оси от X
        turn = math.pi / 2 - ang
        turn = (turn + math.pi / 2) % math.pi - math.pi / 2     # из двух поворотов — меньший: концы не меняются местами
        ob.data.transform(Matrix.Rotation(turn, 4, "Z"))
    vs = [v.co for v in ob.data.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)])
    hi = Vector([max(v[i] for v in vs) for i in range(3)])
    size = hi - lo
    k = length / size.y
    grip = Vector((0, lo.y + size.y * along, lo.z + size.z * high))
    if kind == "gun":                        # дуло +Y → −Y: поворот на 180° вокруг Z
        rot = Matrix.Rotation(math.pi, 4, "Z")
    else:                                    # остриё / верх +Y → +Z
        rot = Matrix.Rotation(math.pi / 2, 4, "X")
    ob.data.transform(Matrix.Translation(-grip))
    ob.data.transform(rot @ Matrix.Scale(k, 4))
    if wid in THIN:                          # длина — по Z у клинков, по Y у стволов; сжимаем остальные оси
        t = THIN[wid]
        ob.data.transform(Matrix.Diagonal((t, t, 1, 1)) if kind != "gun" else Matrix.Diagonal((t, 1, t, 1)))
    if wid in TWIST:
        ob.data.transform(Matrix.Rotation(math.radians(TWIST[wid]), 4, "Z"))
    side = OUT / f"{wid}.json"
    if wid in TILT or wid in LEFT:     # список выше: TILT, LEFT
        import json
        side.write_text(json.dumps({"tilt": TILT.get(wid, {}), "left": LEFT.get(wid, {})}))
    else:
        side.unlink(missing_ok=True)
    if wid in BRIGHT:
        import numpy as np
        g, gain = BRIGHT[wid]
        for img in {n.image for m in ob.data.materials if m and m.use_nodes for n in m.node_tree.nodes
                    if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB"}:
            px = np.empty(len(img.pixels), np.float32)
            img.pixels.foreach_get(px)
            px = px.reshape(-1, 4)
            px[:, :3] = np.clip(px[:, :3] ** g * gain, 0, 1)
            img.pixels.foreach_set(px.ravel())
            img.pack()
    ob.name = wid
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{wid}.glb"), export_format="GLB", use_selection=False,
                              export_apply=True)
    return ob, size * k


def check(ob, wid, out):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 700, 500
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.9, .9, .88, 1)
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)])
    hi = Vector([max(v[i] for v in vs) for i in range(3)])
    c = (lo + hi) / 2
    span = max(hi.y - lo.y, hi.z - lo.z) * 1.4 + .05
    bpy.ops.mesh.primitive_uv_sphere_add(radius=span * .015, location=(.3, 0, 0))   # начало координат
    dot = bpy.context.object
    m = bpy.data.materials.new("dot")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 0, 0, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5
    dot.data.materials.append(m)
    cd = bpy.data.cameras.new("c")
    cd.type, cd.ortho_scale = "ORTHO", span
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (3, c.y, c.z)              # смотрим с +X: −Y — вправо экрана? (дуло влево/вправо — видно)
    cam.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    sun = bpy.data.lights.new("s", "SUN")
    so = bpy.data.objects.new("s", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (.6, .4, 1.2)
    sc.render.filepath = os.path.join(out, f"{wid}.png")
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = None
    if "--check" in args:
        i = args.index("--check")
        out = args[i + 1]
        del args[i:i + 2]
    if OUT.exists() and not STUB.exists():
        shutil.copytree(OUT, STUB)
    ids = args or [w for w in SPEC if (SRC / w / "model.glb").exists()]
    for wid in ids:
        ob, size = fit(wid)
        print(wid, "размер, м:", [round(v, 3) for v in size])
        if out:
            check(ob, wid, out)


if __name__ == "__main__":
    main()
