"""Свои вещи для Godot (Blender, без покупок): чаны, корыто, гладильный стол, узлы с бельём, коробка крышек.

  blender -b -P tools/godot/lib_props.py -- [имя …]    → godot/assets/lib/<имя>.glb (метры, низ в 0, центр в 0)
В Godot подключаются правилом «lib:<имя>» в godot/data/prop_models.json.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shanty as S  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "godot/assets/lib")


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def cyl(r, h, z0=0, verts=24, mat=None, name="c", cap=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=(0, 0, z0 + h / 2),
                                        end_fill_type="NGON" if cap else "NOTHING")
    ob = bpy.context.active_object
    ob.name = name
    if mat:
        ob.data.materials.append(mat)
    return ob


def uv_obj(ob, scale=1.0):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    S.uv_box(bm, scale, (random.random(), random.random()))
    bm.to_mesh(ob.data)
    bm.free()


def tub(r, h, wall=.03, mat=None, water=None, name="tub", oval=1.0):
    """Открытая ёмкость: стенка + дно + вода (уровень 70%) + валик по краю."""
    outer = cyl(r, h, mat=mat, name=name + "_outer", cap=False)
    sol = outer.modifiers.new("s", "SOLIDIFY")
    sol.thickness = wall
    bpy.ops.object.modifier_apply(modifier="s")
    bottom = cyl(r, .02, mat=mat, name=name + "_bottom")
    parts = [outer, bottom]
    if water:
        w = cyl(r - wall, .01, z0=h * .7, mat=water, name=name + "_water")
        parts.append(w)
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.018, location=(0, 0, h),
                                     major_segments=32, minor_segments=6)
    rim = bpy.context.active_object
    rim.data.materials.append(mat)
    parts.append(rim)
    for p in parts:
        p.scale.x *= oval
        uv_obj(p, .8)
    return parts


def mat_metal():
    return S.material("rusty_painted_metal")


def water_mat():
    return S.flat_material("soapy_water", (.55, .6, .6), .08)


def vat_pair():
    """Два чана на кирпичах — кипятят бельё (под одним — зола)."""
    for dx in (-.48, .48):
        parts = tub(.42, .72, mat=S.material("rusty_metal_sheet"), water=water_mat(), name="vat")
        for p in parts:
            p.location.x += dx
            p.location.z += .18
        for k in range(4):
            a = k * math.pi / 2 + .4
            b = S.slab(.24, .12, .18, rng=random)
            ob = S.mesh_object("brick", b, S.material("broken_brick_wall"), (.9, .8, .75))
            ob.location = (dx + .33 * math.cos(a), .33 * math.sin(a), 0)
            ob.rotation_euler = (0, 0, a)
    ash = S.slab(.5, .5, .02, jitter=.02, rng=random)
    S.mesh_object("ash", ash, S.flat_material("ash", (.12, .11, .1)), (1, 1, 1), uv=False).location = (-.48, 0, 0)


def washtub():
    """Длинное корыто на козлах, стиральная доска внутри, мыльная вода."""
    parts = tub(.38, .38, mat=S.material("worn_corrugated_iron"), water=water_mat(), name="tub", oval=2.0)
    for p in parts:
        p.location.z += .45
    for dx in (-.55, .55):
        for s in (-1, 1):
            b = S.slab(.06, .06, .55, rng=random)
            ob = S.mesh_object("leg", b, S.material("rough_wood"), (.8, .75, .7))
            ob.location = (dx, s * .18, 0)
            ob.rotation_euler = (s * .25, 0, 0)
    board = S.slab(.4, .03, .65, rng=random)
    for v in board.verts:
        if .15 < v.co.z < .55:
            v.co.y += .01 * math.sin(v.co.z * 60)
    ob = S.mesh_object("washboard", board, S.material("weathered_planks"), (.95, .9, .8))
    ob.location = (.5, .15, .6)
    ob.rotation_euler = (-.5, 0, 0)


def ironing_table():
    """Гладильный стол: доска на крестовинах, утюг на подставке, стопка выглаженного."""
    top = S.slab(1.4, .45, .04, rng=random)
    S.mesh_object("board", top, S.material("weathered_brown_planks"), (1, .95, .88)).location = (0, 0, .82)
    pad = S.slab(1.3, .4, .015, rng=random)
    S.mesh_object("pad", pad, S.material("terry_cloth"), (.85, .8, .72)).location = (0, 0, .86)
    for dx in (-.5, .5):
        for s in (-1, 1):
            b = S.slab(.04, .04, .9, rng=random)
            ob = S.mesh_object("leg", b, S.material("rusty_metal_sheet"), (.7, .7, .7))
            ob.location = (dx, 0, 0)
            ob.rotation_euler = (s * .4, 0, 0)
    # чугунный утюг: «лодочка» + ручка
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=.11, radius2=.09, depth=.07)
    for v in bm.verts:
        v.co.x *= 1.6
    iron = S.mesh_object("iron", bm, S.flat_material("cast_iron", (.08, .08, .08), .5), (1, 1, 1), uv=False)
    iron.location = (.45, 0, .905)
    iron.rotation_euler = (0, 0, math.pi / 2)
    h = S.slab(.14, .025, .05, rng=random)
    S.mesh_object("iron_handle", h, S.material("rough_wood"), (.5, .4, .3)).location = (.45, 0, .94)
    for k in range(5):
        f = S.slab(.34, .28, .035, jitter=.004, rng=random)
        col = random.choice([(.9, .88, .82), (.7, .75, .8), (.8, .7, .65), (.85, .85, .78)])
        ob = S.mesh_object("linen", f, S.material("terry_cloth"), col)
        ob.location = (-.4 + random.uniform(-.01, .01), random.uniform(-.01, .01), .875 + k * .036)
        ob.rotation_euler = (0, 0, random.uniform(-.06, .06))


def sack(seed=0):
    """Узел с бельём: мягкий ком из простыни, завязан сверху."""
    r = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=.32, subdivisions=3)
    ob = bpy.context.active_object
    ob.name = "bundle"
    for v in ob.data.vertices:
        v.co.z *= .8
        v.co *= 1 + r.uniform(-.08, .1)
        if v.co.z < -.1:
            v.co.z = -.1 - (v.co.z + .1) * .2
    ob.location.z = .2
    ob.data.materials.append(S.material(r.choice(["terry_cloth", "denim_fabric"])))
    uv_obj(ob, 1.2)
    col = ob.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    c = r.choice([(.92, .9, .85, 1), (.8, .82, .88, 1), (.85, .75, .7, 1)])
    for d in col.data:
        d.color = c
    bpy.ops.mesh.primitive_cone_add(radius1=.08, radius2=.02, depth=.14, location=(0, 0, .5))
    k = bpy.context.active_object
    k.data.materials.append(ob.data.materials[0])


def cap_box():
    """Коробка Милы: крышки по цвету — красных семь, синих три, зелёная одна."""
    b = S.slab(.26, .18, .07, rng=random)
    for v in b.verts:
        if v.co.z > .06 and abs(v.co.x) < .12 and abs(v.co.y) < .08:
            v.co.z = .01
    S.mesh_object("box", b, S.material("plywood"), (.9, .8, .65))
    caps = [(.7, .1, .08)] * 7 + [(.1, .2, .6)] * 3 + [(.1, .5, .15)]
    for i, c in enumerate(caps):
        row, col = divmod(i, 4)
        bpy.ops.mesh.primitive_cylinder_add(radius=.022, depth=.012, vertices=10,
                                            location=(-.08 + col * .05, -.04 + row * .045, .075))
        cap = bpy.context.active_object
        cap.data.materials.append(S.flat_material(f"cap{c}", c, .4))


# --- салун «Последний глоток» -------------------------------------------------
# Перед (лицо к посетителю) — к −Y Blender = на юг карты; камера с юго-востока видит юг и восток.

def box_at(name, sx, sy, sz, loc, mat, tint=(1, 1, 1), rot=(0, 0, 0), jitter=0.0, uv=True):
    b = S.slab(sx, sy, sz, jitter=jitter, rng=random)
    ob = S.mesh_object(name, b, mat, tint, uv=uv)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def bottle(x, y, z, col, h=.3):
    cyl(.04, h * .65, z0=z, verts=10, mat=S.flat_material(f"glass{col}", col, .15), name="bottle").location.xy = (x, y)
    cyl(.014, h * .35, z0=z + h * .65, verts=8, mat=S.flat_material(f"glass{col}", col, .15), name="neck").location.xy = (x, y)


def bar(kind):
    """Стойка 4 м: толстая столешница из досок, перед — доски вразнобой (a) или латаное железо (b),
    медная (ржавая) труба для ног, у посетителя — стаканы, лужица, на краю — тряпка."""
    L, D, H = 4.0, .7, 1.08
    top = S.slab(L + .08, D + .12, .07, cuts=(6, 0, 0), jitter=.006, rng=random)
    S.mesh_object("top", top, S.material("weathered_brown_planks"), (.75, .6, .48)).location = (0, 0, H - .07)
    box_at("body", L, D - .1, H - .07, (0, .05, 0), S.material("rough_wood"), (.45, .35, .28))
    if kind == "a":
        x = -L / 2
        while x < L / 2 - .05:
            w = random.uniform(.16, .3)
            w = min(w, L / 2 - x)
            t = random.choice([(.8, .65, .5), (.62, .5, .4), (.7, .62, .55), (.55, .42, .33)])
            box_at("plank", w - .012, .03, H - .1 - random.uniform(0, .04), (x + w / 2, -D / 2 + .02, .02),
                   S.material(random.choice(["weathered_planks", "wood_peeling_paint_weathered", "distressed_painted_planks"])), t,
                   rot=(0, random.uniform(-.015, .015), 0))
            x += w
    else:
        for i, (cx, w, mat, t) in enumerate([(-1.25, 1.6, "rusty_corrugated_iron", (.9, .85, .8)),
                                             (.15, 1.25, "worn_corrugated_iron", (.8, .82, .85)),
                                             (1.4, 1.2, "green_metal_rust", (.85, .9, .85))]):
            b = S.slab(w, .02, H - .12 - .04 * i, cuts=(int(w / .07), 0, 0), rng=random)
            S.corrugate(b, amp=.012, period=.07)
            ob = S.mesh_object("sheet", b, S.material(mat), t)
            ob.location = (cx, -D / 2 + .01 - .006 * i, .03)
        # заплата и вывеска-жестянка «последний» — без букв, пятно краски
        box_at("patch", .42, .012, .3, (.7, -D / 2 - .012, .45), S.material("rusty_painted_metal"), (.95, .75, .6), rot=(0, .12, 0))
    # труба для ног на кронштейнах
    bpy.ops.mesh.primitive_cylinder_add(radius=.022, depth=L - .2, vertices=12, location=(0, -D / 2 - .14, .2),
                                        rotation=(0, math.pi / 2, 0))
    bpy.context.active_object.data.materials.append(S.flat_material("brass_dull", (.42, .3, .14), .45))
    for x in (-1.6, -.5, .6, 1.6):
        box_at("bracket", .03, .16, .03, (x, -D / 2 - .07, .19), S.flat_material("brass_dull", (.42, .3, .14), .45), uv=False)
    # на столешнице: стаканы, бутылка, тряпка, жестянка-пепельница
    gl = S.flat_material("glass_dirty", (.62, .64, .58), .2)
    for k in range(random.randint(2, 3)):
        cyl(.035, .09, z0=H, verts=10, mat=gl, name="glass").location.xy = (random.uniform(-1.6, 1.6), random.uniform(-.2, 0))
    bottle(random.uniform(-1.2, 1.2), .1, H, random.choice([(.2, .3, .12), (.35, .2, .08)]))
    box_at("rag", .28, .2, .015, (random.uniform(-1.5, 1.5), .12, H), S.material("terry_cloth"), (.6, .55, .45), rot=(0, 0, .4))
    cyl(.05, .025, z0=H, verts=12, mat=S.material("rusty_metal_sheet"), name="ashtray").location.xy = (random.uniform(-1.6, 1.6), -.05)


def piano():
    """Пианино по грудь: тёмный корпус в царапинах, клавиши — пары нет (чёрные дыры), свеча на крышке."""
    W, D, H = 1.5, .6, 1.3
    wood = S.material("rough_wood")
    box_at("case", W, D, H, (0, .05, 0), wood, (.32, .2, .14))
    box_at("plinth", W - .08, .25, .65, (0, -D / 2 - .05, 0), wood, (.3, .19, .13))
    box_at("bed", W - .14, .3, .05, (0, -D / 2 - .05, .65), wood, (.28, .18, .12))
    white = S.flat_material("ivory", (.78, .72, .58), .5)
    dark = S.flat_material("ebony", (.03, .03, .03), .5)
    n = 36
    for k in range(n):
        x = -(W - .2) / 2 + (k + .5) * (W - .2) / n
        if k in (7, 8, 22):           # выбитые клавиши
            continue
        box_at("key", (W - .2) / n - .004, .15, .025, (x, -D / 2 - .08, .7), white, uv=False)
    for k in range(n - 1):
        if k % 7 in (2, 6):
            continue
        x = -(W - .2) / 2 + (k + 1) * (W - .2) / n
        box_at("bkey", .018, .09, .025, (x, -D / 2 - .05, .72), dark, uv=False)
    box_at("fall", W - .1, .03, .16, (0, -D / 2 + .08, .72), wood, (.3, .19, .13), rot=(-.25, 0, 0))
    box_at("lid", W + .04, D + .04, .03, (0, .05, H), wood, (.35, .22, .15))
    box_at("music", .5, .02, .3, (0, -D / 2 + .1, .9), S.material("plywood"), (.85, .8, .65), rot=(-.2, 0, 0))
    cyl(.035, .03, z0=H + .03, verts=10, mat=S.material("rusty_metal_sheet"), name="holder").location.xy = (.5, 0)
    cyl(.016, .09, z0=H + .06, verts=8, mat=S.flat_material("wax", (.85, .8, .62), .7), name="candle").location.xy = (.5, 0)
    bottle(-.45, .1, H + .03, (.25, .32, .15), .26)
    for x in (-W / 2 + .05, W / 2 - .05):
        box_at("cheek", .06, .3, .7, (x, -D / 2 - .1, 0), wood, (.3, .19, .13))


def pool_table():
    """Бильярд: сукно с латкой и прожогом, борта, лузы, толстые ноги; пара шаров и кий на сукне."""
    L, W, H = 2.2, 1.2, .8
    wood = S.material("weathered_brown_planks")
    box_at("slate", L - .14, W - .14, .1, (0, 0, H - .12), S.flat_material("felt", (.05, .14, .08), .95), uv=False)
    box_at("patch", .35, .28, .004, (.4, .15, H - .02), S.flat_material("felt_patch", (.1, .2, .11), .95), uv=False, rot=(0, 0, .2))
    cyl(.07, .003, z0=H - .02, verts=10, mat=S.flat_material("burn", (.05, .05, .04), .95), name="burn").location.xy = (-.5, -.2)
    for side in (-1, 1):
        box_at("rail", L, .09, .12, (0, side * (W / 2 - .045), H - .1), wood, (.45, .3, .2))
        box_at("rail", .09, W - .18, .12, (side * (L / 2 - .045), 0, H - .1), wood, (.45, .3, .2))
    box_at("apron", L - .1, W - .1, .16, (0, 0, H - .28), wood, (.38, .25, .17))
    pk = S.flat_material("pocket", (.02, .02, .02), .9)
    for x in (-L / 2 + .07, 0, L / 2 - .07):
        for y in (-W / 2 + .07, W / 2 - .07):
            cyl(.05, .01, z0=H + .015, verts=12, mat=pk, name="pocket").location.xy = (x, y)
    for x in (-L / 2 + .15, L / 2 - .15):
        for y in (-W / 2 + .15, W / 2 - .15):
            box_at("leg", .14, .14, H - .28, (x, y, 0), wood, (.4, .27, .18))
    for c, (x, y) in [((.85, .82, .7), (-.3, .1)), ((.6, .1, .05), (.55, -.25)), ((.1, .1, .5), (.2, .3)), ((.05, .05, .05), (0, -.05))]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.028, segments=10, ring_count=6, location=(x, y, H - .02 + .028))
        bpy.context.active_object.data.materials.append(S.flat_material(f"ball{c}", c, .3))
    bpy.ops.mesh.primitive_cylinder_add(radius=.012, depth=1.45, vertices=8, location=(-.1, -.38, H + .02),
                                        rotation=(0, math.pi / 2, .12))
    bpy.context.active_object.data.materials.append(S.flat_material("cue", (.55, .4, .22), .6))


def poker_table():
    """Покерный стол: восьмигранник на тумбе, вытертое сукно, фишки-крышки стопками, карты, бутылка."""
    bpy.ops.mesh.primitive_cylinder_add(radius=.9, depth=.06, vertices=8, location=(0, 0, .73))
    ob = bpy.context.active_object
    ob.scale.y = .62
    ob.rotation_euler.z = math.pi / 8
    ob.data.materials.append(S.material("weathered_brown_planks"))
    uv_obj(ob, .8)
    bpy.ops.mesh.primitive_cylinder_add(radius=.8, depth=.008, vertices=8, location=(0, 0, .762))
    f = bpy.context.active_object
    f.scale.y = .62
    f.rotation_euler.z = math.pi / 8
    f.data.materials.append(S.flat_material("felt_worn", (.07, .15, .09), .95))
    cyl(.12, .66, z0=.04, verts=10, mat=S.material("rough_wood"), name="post")
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        box_at("foot", .5, .09, .06, (.22 * math.cos(a), .22 * math.sin(a), 0), S.material("rough_wood"), (.4, .3, .22), rot=(0, 0, a))
    caps = [(.6, .1, .07), (.12, .2, .5), (.82, .78, .7)]
    for k, (x, y) in enumerate([(-.45, -.18), (.5, .12), (.1, .28), (-.1, -.25)]):
        for i in range(random.randint(2, 6)):
            bpy.ops.mesh.primitive_cylinder_add(radius=.024, depth=.008, vertices=10,
                                                location=(x + random.uniform(-.004, .004), y, .77 + i * .009))
            bpy.context.active_object.data.materials.append(S.flat_material(f"cap{caps[k % 3]}", caps[k % 3], .4))
    card = S.flat_material("card", (.85, .82, .74), .7)
    for i in range(5):
        box_at("card", .06, .09, .002, (-.05 + i * .035, -.02, .767 + i * .001), card, uv=False, rot=(0, 0, random.uniform(-.3, .3)))
    box_at("deck", .065, .095, .03, (.25, -.1, .766), card, uv=False, rot=(0, 0, .5))
    bottle(-.3, .2, .766, (.35, .22, .08), .28)


def gramophone():
    """Граммофон на тумбочке: ящик, диск с пластинкой, ручка, мятая медная труба."""
    box_at("stand", .5, .42, .62, (0, 0, 0), S.material("weathered_planks"), (.55, .4, .3))
    box_at("case", .36, .36, .16, (0, 0, .62), S.material("rough_wood"), (.35, .22, .15))
    cyl(.15, .015, z0=.78, verts=20, mat=S.flat_material("record", (.03, .03, .03), .3), name="record")
    box_at("crank", .12, .015, .015, (.22, 0, .7), S.flat_material("brass_dull", (.42, .3, .14), .45), uv=False)
    brass = S.flat_material("brass_horn", (.55, .4, .16), .35)
    bpy.ops.mesh.primitive_cylinder_add(radius=.012, depth=.25, vertices=8, location=(.1, .1, .9), rotation=(.4, 0, 0))
    bpy.context.active_object.data.materials.append(brass)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.2, radius2=.02, depth=.42, end_fill_type="NOTHING",
                                    location=(.06, -.12, 1.08), rotation=(-1.15, 0, .25))
    h = bpy.context.active_object
    for v in h.data.vertices:
        if v.co.z < -.1:
            v.co.x += .02 * math.sin(v.co.y * 30)          # вмятина
    h.data.materials.append(brass)
    sol = h.modifiers.new("s", "SOLIDIFY")
    sol.thickness = .006
    bpy.context.view_layer.objects.active = h
    bpy.ops.object.modifier_apply(modifier="s")
    for i in range(3):
        box_at("record_sleeve", .31, .31, .006, (-.45, -.05, .002 + i * .007), S.material("plywood"),
               random.choice([(.7, .55, .35), (.5, .55, .6), (.75, .7, .6)]), rot=(0, 0, random.uniform(-.2, .2)))


BOTTLE_COLS = [(.2, .3, .12), (.35, .2, .08), (.5, .42, .3), (.15, .18, .2), (.55, .5, .4)]


def back_bar(kind):
    """Полки за стойкой у северной стены: бутылки разной высоты с пробелами (выпито), (a) — с кусками
    зеркала, (b) — из ящиков на кирпичах, банки с соленьями и жестянки."""
    W, D = 2.1, .36
    if kind == "a":
        wood = S.material("weathered_brown_planks")
        for x in (-W / 2, W / 2):
            box_at("side", .05, D, 2.0, (x, 0, 0), wood, (.5, .36, .26))
        box_at("back", W, .03, 1.9, (0, D / 2, .05), S.material("rough_wood"), (.35, .25, .18))
        for i, (x, w) in enumerate([(-.6, .5), (.05, .55), (.62, .45)]):     # зеркало кусками, один выбит
            if i == 1:
                continue
            box_at("mirror", w, .01, .35, (x, D / 2 - .03, 1.42), S.flat_material("mirror", (.55, .58, .6), .08), uv=False)
        levels = [.0, .55, 1.0, 1.45, 1.95]
        for z in levels:
            box_at("shelf", W, D, .04, (0, 0, z), wood, (.55, .4, .3))
        for z in levels[:-2]:
            x = -W / 2 + .1
            while x < W / 2 - .1:
                if random.random() < .78:
                    bottle(x, random.uniform(-.06, .06), z + .04, random.choice(BOTTLE_COLS), random.uniform(.24, .34))
                x += random.uniform(.09, .16)
    else:
        for k, (x, z) in enumerate([(-.55, 0), (.55, 0), (-.55, .62), (.55, .62), (0, 1.24)]):
            box_at("crate", 1.0, D, .6, (x, 0, z), S.material(random.choice(["weathered_planks", "plywood"])),
                   random.choice([(.7, .55, .4), (.6, .5, .38), (.8, .7, .55)]), rot=(0, 0, random.uniform(-.02, .02)))
            for j in range(random.randint(3, 6)):
                xx = x - .4 + j * .16
                if random.random() < .5:
                    bottle(xx, -.05, z + .03, random.choice(BOTTLE_COLS), random.uniform(.22, .3))
                else:
                    cyl(.05, .14, z0=z + .03, verts=12, mat=S.flat_material("jar", (.45, .5, .3), .2), name="jar").location.xy = (xx, -.05)
        box_at("plank", W + .1, D + .05, .04, (0, 0, 1.86), S.material("weathered_planks"), (.6, .45, .32))
        for j in range(4):
            cyl(.045, .12, z0=1.9, verts=10, mat=S.material("rusty_metal_sheet"), name="can").location.xy = (-.7 + j * .4, 0)


def keg_rack():
    """Две бочки на козлах с краном и ведро под краном — пиво Мо (бражка)."""
    for k, dx in enumerate((-.45, .45)):
        bpy.ops.mesh.primitive_cylinder_add(radius=.3 - k * .03, depth=.7, vertices=18, location=(dx, 0, .72),
                                            rotation=(math.pi / 2, 0, 0))
        b = bpy.context.active_object
        for v in b.data.vertices:
            v.co.x *= 1 + .12 * (1 - (v.co.z / .35) ** 2)
            v.co.y *= 1 + .12 * (1 - (v.co.z / .35) ** 2)
        b.data.materials.append(S.material("rough_wood"))
        uv_obj(b, .6)
        for y in (-.25, .25):
            bpy.ops.mesh.primitive_torus_add(major_radius=.32 - k * .03, minor_radius=.012, location=(dx, y, .72),
                                             rotation=(math.pi / 2, 0, 0), major_segments=24, minor_segments=4)
            bpy.context.active_object.data.materials.append(S.material("rusty_metal_sheet"))
        box_at("tap", .03, .1, .03, (dx, -.4, .62), S.flat_material("brass_dull", (.42, .3, .14), .45), uv=False)
    for x in (-.8, .8):
        box_at("trestle", .08, .5, .42, (x, 0, 0), S.material("weathered_planks"), (.6, .45, .32))
    box_at("beam", 1.7, .08, .06, (0, -.18, .4), S.material("weathered_planks"), (.6, .45, .32))
    box_at("beam", 1.7, .08, .06, (0, .18, .4), S.material("weathered_planks"), (.6, .45, .32))
    parts = tub(.12, .2, mat=S.material("rusty_metal_sheet"), water=S.flat_material("beer", (.35, .25, .08), .2), name="pail")
    for q in parts:
        q.location.x += -.45
        q.location.y += -.42


def post():
    """Опорный столб зала: бревно на железном башмаке, скоба-подкос, гвоздь с жестяной кружкой."""
    bpy.ops.mesh.primitive_cylinder_add(radius=.11, depth=2.9, vertices=10, location=(0, 0, 1.45))
    ob = bpy.context.active_object
    for v in ob.data.vertices:
        v.co.x += .015 * math.sin(v.co.z * 2.1)
    ob.data.materials.append(S.material("rough_wood"))
    uv_obj(ob, .7)
    box_at("shoe", .3, .3, .12, (0, 0, 0), S.material("rusty_metal_sheet"), (.7, .65, .6))
    box_at("brace", .08, .08, 1.0, (.3, 0, 2.1), S.material("weathered_planks"), (.6, .45, .32), rot=(0, -.75, 0))
    for k in range(5):     # зарубки — кто-то считал дни
        box_at("notch", .004, .05, .008, (-.07, -.09, 1.3 + k * .03), S.flat_material("cut", (.75, .6, .4)), uv=False)
    cyl(.04, .09, z0=1.55, verts=10, mat=S.material("rusty_metal_sheet"), name="mug").location.xy = (0, -.15)


def notice_board():
    """Доска слухов Мо: фанера на стене, записки, объявление с портретом, нож вместо кнопки."""
    box_at("board", 1.2, .04, .8, (0, 0, 1.05), S.material("plywood"), (.6, .48, .35))
    for k in range(9):
        w, h = random.uniform(.14, .26), random.uniform(.12, .22)
        c = random.choice([(.8, .76, .62), (.7, .66, .52), (.86, .8, .6)])
        box_at("note", w, .006, h, (random.uniform(-.48, .48), -.025, random.uniform(1.12, 1.7)), S.flat_material(f"paper{c}", c),
               uv=False, rot=(0, random.uniform(-.2, .2), 0))
    box_at("poster", .3, .006, .4, (.35, -.03, 1.25), S.flat_material("poster", (.78, .7, .52)), uv=False, rot=(0, .05, 0))
    box_at("face", .14, .004, .16, (.35, -.035, 1.36), S.flat_material("ink", (.18, .14, .1)), uv=False)
    box_at("knife", .015, .02, .18, (-.3, -.04, 1.55), S.flat_material("steel", (.5, .5, .5), .3), uv=False, rot=(0, .6, 0))


def hang_lamp():
    """Лампа на шнуре: жестяной абажур, лампочка; вешать над столом, низ — на 1.6 м."""
    box_at("cord", .01, .01, 1.0, (0, 0, .25), S.flat_material("cord", (.05, .05, .05)), uv=False)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.22, radius2=.05, depth=.16, end_fill_type="NOTHING", location=(0, 0, .2))
    sh = bpy.context.active_object
    sh.data.materials.append(S.material("green_metal_rust"))
    sol = sh.modifiers.new("s", "SOLIDIFY")
    sol.thickness = .005
    bpy.context.view_layer.objects.active = sh
    bpy.ops.object.modifier_apply(modifier="s")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, segments=10, ring_count=6, location=(0, 0, .12))
    bpy.context.active_object.data.materials.append(S.flat_material("bulb", (1, .85, .55), .2))


def coat_rack():
    """Вешалка у двери: стойка на крестовине, пыльник и шляпа."""
    box_at("pole", .05, .05, 1.75, (0, 0, 0), S.material("rough_wood"), (.4, .3, .22))
    for a in (0, math.pi / 2):
        box_at("foot", .5, .06, .05, (0, 0, 0), S.material("rough_wood"), (.4, .3, .22), rot=(0, 0, a))
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=.28, radius2=.1, depth=1.1, location=(0, -.08, 1.08))
    c = bpy.context.active_object
    c.scale.y = .45
    c.data.materials.append(S.flat_material("duster", (.32, .24, .15), .95))
    cyl(.17, .015, z0=1.72, verts=16, mat=S.flat_material("felt_hat", (.22, .17, .12), .9), name="brim").location.xy = (.05, 0)
    cyl(.09, .1, z0=1.735, verts=12, mat=S.flat_material("felt_hat", (.22, .17, .12), .9), name="crown").location.xy = (.05, 0)


def spittoon():
    """Плевательница у стойки: латунный горшок с раструбом."""
    br = S.flat_material("brass_old", (.26, .17, .06), .4)
    cyl(.13, .16, verts=14, mat=br, name="pot")
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=.06, radius2=.12, depth=.08, end_fill_type="NOTHING", location=(0, 0, .2))
    bpy.context.active_object.data.materials.append(br)


def len_corner():
    """Место Лена-пьяницы: стул на боку, бутылка покатилась, лужа, кепка."""
    wood = S.material("weathered_planks")
    t = (.55, .4, .3)
    root = []
    root.append(box_at("seat", .42, .42, .04, (0, 0, .21), wood, t))
    for x in (-.18, .18):
        for y in (-.18, .18):
            root.append(box_at("leg", .04, .04, .42, (x, y + .0, .0), wood, t))
        root.append(box_at("back", .04, .04, .5, (x, .19, .42), wood, t))
    root.append(box_at("rail", .4, .03, .08, (0, .19, .78), wood, t))
    for o in root:            # стул лёг на спинку-бок: поворот вокруг X на 90°
        o.location = (o.location.x, -o.location.z + .21, o.location.y + .22)
        o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(radius=.04, depth=.22, vertices=10, location=(.45, -.4, .04), rotation=(math.pi / 2, 0, .7))
    bpy.context.active_object.data.materials.append(S.flat_material("glass(0.35, 0.2, 0.08)", (.35, .2, .08), .15))
    box_at("puddle", .45, .3, .003, (.6, -.6, 0), S.flat_material("spill", (.12, .08, .04), .05), uv=False, rot=(0, 0, .5))
    cyl(.12, .06, z0=0, verts=12, mat=S.flat_material("cap_cloth", (.3, .28, .22), .9), name="cap").location.xy = (-.4, -.5)


MAKERS = {"vat_pair": vat_pair, "washtub": washtub, "ironing_table": ironing_table,
          "sack_a": lambda: sack(1), "sack_b": lambda: sack(2), "sack_c": lambda: sack(3), "cap_box": cap_box,
          "bar_a": lambda: bar("a"), "bar_b": lambda: bar("b"), "piano": piano, "pool_table": pool_table,
          "poker_table": poker_table, "gramophone": gramophone,
          "back_bar": lambda: back_bar("a"), "back_bar_b": lambda: back_bar("b"), "keg_rack": keg_rack,
          "post": post, "notice_board": notice_board, "hang_lamp": hang_lamp, "coat_rack": coat_rack,
          "spittoon": spittoon, "len_corner": len_corner}


def export(name):
    for o in bpy.context.scene.objects:
        o.select_set(True)
    os.makedirs(OUT, exist_ok=True)
    kw = dict(filepath=os.path.abspath(os.path.join(OUT, name + ".glb")), export_format="GLB", use_selection=True,
              export_image_format="JPEG", export_apply=True)
    try:
        bpy.ops.export_scene.gltf(export_vertex_color="ACTIVE", **kw)
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    print("OK", name)


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for n in names or list(MAKERS):
        clear()
        random.seed(hash(n) & 0xffff)
        MAKERS[n]()
        export(n)
