"""Заглушки оружия для 3D-конвейера (пока нет настоящих моделей из Tripo).

  blender -b -P tools/sprite3d/weapons.py -- OUT_DIR
→ OUT_DIR/<id>.glb — id как "icon" оружия в data/items.json (pistol10, shotgun, …): по нему движок
  кладёт в лут именно этот предмет

Правило для ЛЮБОЙ модели оружия (и будущих из Tripo): начало координат — в рукояти (где кисть),
ствол/клинок смотрит в −Y, верх оружия — +Z, метры. render.py --prop кладёт такую модель в правую
кисть героя по направлению кисти, pieces.py рисует её же отлетающим куском (строка 4).
"""
import os
import sys

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "/tmp/weapons"

METAL, DARK, WOOD, BLADE = (.30, .31, .33), (.10, .10, .11), (.36, .22, .12), (.75, .76, .78)


def mat(rgb, rough=.5, metal=0.0):
    m = bpy.data.materials.new(str(rgb))
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def box(size, loc, rgb, rough=.5, metal=.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    o.data.materials.append(mat(rgb, rough, metal))
    return o


def tube(r, length, loc, rgb, axis="Y", rough=.4, metal=.6):
    rot = {"Y": (1.5708, 0, 0), "Z": (0, 0, 0), "X": (0, 1.5708, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=length, location=loc, rotation=rot)
    o = bpy.context.object
    o.data.materials.append(mat(rgb, rough, metal))
    return o


# (x, y, z): y < 0 — вперёд по стволу; рукоять в нуле
WEAPONS = {
    "pistol10": lambda: [box((.03, .07, .1), (0, .0, -.02), DARK), box((.035, .2, .045), (0, -.07, .06), METAL, .35, .7)],
    "smg": lambda: [box((.03, .07, .1), (0, 0, -.02), DARK), box((.045, .32, .07), (0, -.1, .07), METAL, .4, .6),
                    box((.03, .04, .16), (0, -.12, -.03), DARK), tube(.012, .12, (0, -.31, .08), METAL)],
    "shotgun": lambda: [box((.035, .3, .07), (0, .2, .0), WOOD, .7), box((.05, .2, .07), (0, -.08, .05), DARK),
                        tube(.016, .5, (0, -.42, .07), METAL), tube(.016, .5, (0, -.42, .04), METAL)],
    "sawedoff": lambda: [box((.035, .12, .09), (0, .06, -.02), WOOD, .7), box((.05, .14, .07), (0, -.06, .05), DARK),
                         tube(.016, .26, (0, -.26, .07), METAL), tube(.016, .26, (0, -.26, .04), METAL)],
    "hunting_rifle": lambda: [box((.035, .32, .08), (0, .22, -.01), WOOD, .7), box((.045, .3, .07), (0, -.12, .05), DARK),
                      tube(.012, .55, (0, -.52, .06), METAL), box((.03, .04, .14), (0, -.06, -.04), DARK)],
    "knife": lambda: [box((.025, .03, .11), (0, 0, 0), WOOD, .7),
                      box((.006, .03, .19), (0, -.005, .14), BLADE, .25, .9)],
    "cane": lambda: [tube(.014, .86, (0, -.38, 0), WOOD, "Y", .8, 0),     # клюка стариков: продолжает кисть —
                     tube(.016, .11, (0, .04, .03), WOOD, "Z", .8, 0)],     # в опущенной руке смотрит в пол
    "sledge": lambda: [tube(.022, .2, (0, 0, .02), WOOD, "Z", .8, 0),
                     tube(.04, .4, (0, 0, .3), WOOD, "Z", .8, 0)],
    "sharp_scrap": lambda: [tube(.02, .62, (0, 0, .2), METAL, "Z", .55, .8)],
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, make in WEAPONS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = make()
        bpy.ops.object.select_all(action="DESELECT")
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # начало = рукоять (0,0,0)
        bpy.ops.object.join()
        o = bpy.context.object
        o.name = name
        path = os.path.join(OUT, name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB")
        print(name, "->", path)


main()
