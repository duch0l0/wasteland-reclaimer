"""Суперлокация Пятнадцатой: меса с воротами-челюстями Убежища 57 → godot/assets/lib/mesa57.glb.

  blender -b -P tools/godot/landmark_mesa57.py
Ноль — середина проёма на земле у фасада; фасад смотрит на юг (Blender −Y = юг карты). Метры.
Каждый камень — отдельный объект: по ним игра строит препятствия.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_props as L  # noqa: E402
import shanty as S  # noqa: E402

R = random.Random(57)
ROCK = [(.26, .095, .045), (.30, .12, .06), (.22, .08, .045), (.33, .15, .08), (.27, .105, .055)]


def rock(x, y, z, sx, sy, sz, col, name="rock"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.13, segments=1, affect="EDGES")
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    s = Vector((R.random() * 50, R.random() * 50, R.random() * 50))
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        v.co += noise.noise_vector(v.co * .9 + s) * .3 * min(1, sz)
    ob = S.mesh_object(name, bm, S.flat_material("rock%d" % col, ROCK[col]), (1, 1, 1), (x, y, z + sz / 2), (0, 0, R.uniform(-.14, .14)), uv=False)
    return ob


def box(name, sx, sy, sz, at, mat, rot=(0, 0, 0)):
    bm = S.slab(sx, sy, sz, base=False, rng=R)
    return S.mesh_object(name, bm, mat, (1, 1, 1), at, rot, uv=False)


def top_h(x, back):
    """силуэт горы: выше всего над воротами, к краям ступенями вниз; назад — чуть ниже"""
    h = 8.2 - .035 * x * x + 1.1 * math.sin(x * .8 + 1)
    return max(2.2, h - back * .25)


L.clear()
concrete = S.flat_material("concrete", (.27, .27, .25), .95)
teal = S.flat_material("teal", (.11, .21, .19), .6)
orange = S.flat_material("orange", (.58, .1, .03), .6)
dark = S.flat_material("dark", (.012, .011, .01), 1)
steel = S.flat_material("steel", (.12, .1, .085), .5)

# гора: цельная скала — пласты с уступами, вертикальные трещины-контрфорсы, плоская вершина
#  профиль: (доля высоты, отступ внутрь) — отвес, уступ, отвес, уступ
PROFILE = [(0, -.5), (.05, -.15), (.2, 0), (.23, .35), (.26, .3), (.45, .42), (.49, .85), (.52, .78), (.72, .95),
           (.76, 1.5), (.79, 1.42), (.93, 1.6), (.97, 1.85), (1.0, 2.4)]
NP = 760
CX, CY, RX, RY = 0.0, 4.6, 12.6, 5.0


def ring(a, inset, h):
    """точка контура: скруглённый прямоугольник + трещины (одни и те же по всей высоте) + дрожь пласта"""
    c, s = math.cos(a), math.sin(a)
    q = (abs(c) ** 5 + abs(s) ** 5) ** (-1 / 5)
    x, y = CX + RX * c * q, CY + RY * s * q
    n = Vector((x * .42, y * .42, 3.1))
    crack = abs(noise.noise(n * 1.0)) * 1.5 + abs(noise.noise(n * 2.7)) * .55      # гребни и щели
    wob = noise.noise(Vector((x * .5, y * .5, h * 9))) * .35
    # мелкая порода: выветренные пласты разной толщины и крошка — без неё художник рисует кубики
    wob += noise.noise(Vector((x * .25, y * .25, h * 31))) * .26 + noise.fractal(Vector((x * 1.7, y * 1.7, h * 14)), 1.0, 2.0, 4) * .16
    d = inset + .55 - crack * .9 + wob
    return x - c * d * 1.1, y - s * d * 1.1


def mesa_top(x, y):
    """ступенчатая вершина: главный массив над воротами, к востоку и западу — террасы ниже"""
    v = 8.6 - .02 * x * x + 1.3 * noise.noise(Vector((x * .16, y * .2, 7.7)))
    return max(3.6, v)


def mesa():
    bm = bmesh.new()
    rows = []
    prof = []
    for (h0, i0), (h1, i1) in zip(PROFILE, PROFILE[1:]):
        m = max(2, round((h1 - h0) * 8.6 / .11))
        for k in range(m):
            prof.append((h0 + (h1 - h0) * k / m, i0 + (i1 - i0) * k / m))
    prof.append(PROFILE[-1])
    for h, ins in prof:
        row = []
        for i in range(NP):
            x, y = ring(2 * math.pi * i / NP, ins, h)
            row.append(bm.verts.new((x, y, h * mesa_top(x, y))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(NP):
            f = bm.faces.new((a[i], a[(i + 1) % NP], b[(i + 1) % NP], b[i]))
    # вершина: кольца к середине, чтобы террасы читались
    last = rows[-1]
    for t_ in (.25, .5, .75, .95):
        row = []
        for v in rows[-1]:
            x, y = v.co.x * (1 - t_) + CX * t_ * .0 + v.co.x * t_ * .25, v.co.y * (1 - t_) + CY * t_
            row.append(bm.verts.new((x, y, mesa_top(x, y) + .12 * noise.noise(Vector((x, y, 1))))))
        for i in range(NP):
            bm.faces.new((last[i], last[(i + 1) % NP], row[(i + 1) % NP], row[i]))
        last = row
    bm.faces.new(last)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def strata_color(v):
    """цвет пласта — плавно, тонкими неровными слоями, по вершинам (цвет гранями нейросеть рисует «пледом»)"""
    z = v.z + .5 * noise.noise(v * .16) + .12 * noise.noise(v * .9)
    k = .5 + .5 * noise.noise(Vector((0, 0, z * 2.3))) + .28 * noise.noise(Vector((5, 0, z * 7.5)))
    k = min(1, max(0, k + .22 * noise.noise(v * 1.3)))
    a, b = Vector((.20, .07, .035)), Vector((.36, .165, .085))
    return (*a.lerp(b, k), 1)


ROCKMAT = S.flat_material("sandstone", (1, 1, 1), .95)
ROCKMAT.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1)


def part(name, planes):
    """кусок горы, отрезанный плоскостями [(точка, нормаль наружу)]; отдельно — по ним игра строит препятствия"""
    bm = mesa()
    for co, no in planes:
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, clear_outer=True)
        ed = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        bmesh.ops.holes_fill(bm, edges=ed, sides=0)
    ob = S.mesh_object(name, bm, ROCKMAT, (1, 1, 1), uv=False)
    col = ob.data.color_attributes[0]
    for lo in ob.data.loops:
        col.data[lo.index].color = strata_color(ob.data.vertices[lo.vertex_index].co)
    for f in ob.data.polygons:
        f.use_smooth = True


PX = 3.9
part("west", [((-PX, 0, 0), (1, 0, 0))])
part("east", [((PX, 0, 0), (-1, 0, 0))])
part("over", [((-PX, 0, 0), (-1, 0, 0)), ((PX, 0, 0), (1, 0, 0)), ((0, 0, 5.3), (0, 0, -1))])
part("behind", [((-PX, 0, 0), (-1, 0, 0)), ((PX, 0, 0), (1, 0, 0)), ((0, 5.3, 0), (0, -1, 0)), ((0, 0, 5.4), (0, 0, 1))])
for q in range(5):            # глыбы над перемычкой — гора навалилась на портал
    rock(-3.2 + q * 1.6, .2 + R.uniform(0, .5), 5.65, R.uniform(1.3, 1.9), 1.6, R.uniform(.5, 1.1), R.randrange(5), "over_rock")
# осыпь у подножия, в стороне от прохода
for i in range(34):
    sx = R.choice((-1, 1))
    x = sx * R.uniform(5.2, 12.8)
    s = R.uniform(.35, 1.3)
    rock(x, -R.uniform(.5, 2.0) * (1 if s < .9 else .6), -.15, s * 1.2, s, s * .8, R.randrange(5), "boulder")

# портал: два пилона, перемычка, тоннель
for s in (-1, 1):
    box("pylon", 1.5, 2.6, 5.5, (s * 3.35, .5, 2.75), concrete)
box("lintel", 8.2, 2.7, 1.5, (0, .5, 5.0), concrete)
box("tunnel_back", 5.4, .2, 4.4, (0, 5.2, 2.2), dark)
for s in (-1, 1):
    box("tunnel_side", .3, 4.0, 4.3, (s * 2.75, 3.4, 2.15), S.flat_material("tun", (.09, .09, .085), 1))
box("floor_tunnel", 5.4, 5.6, .05, (0, 2.5, .02), S.flat_material("tunf", (.11, .105, .095), 1))
box("tunnel_top", 5.4, 5.6, .2, (0, 3.0, 4.35), dark)

# челюсти: верхняя задрана и перекошена, нижняя — пандус-«язык»
a = math.radians(-38)
up = box("jaw_up", 4.9, .28, 2.5, (0, -1.55, 3.55), teal)
up.rotation_euler = (math.radians(-58), math.radians(3.5), 0)
lo = box("floor_jaw", 4.9, 3.0, .12, (0, -1.6, .09), teal)
lo.rotation_euler = (math.radians(2.5), 0, 0)
for parent, flat in ((up, False), (lo, True)):
    M = parent.matrix_basis.copy()
    for s in (-1, 1):
        for k in range(4):
            u = s * (1.45 + k * .28)
            ob = box("stripe" if not flat else "floor_stripe", .13, .7 if flat else .02, .02 if flat else .7, (0, 0, 0), orange)
            loc = Vector((u, -.95, .075)) if flat else Vector((u, -.16, -.75))
            from mathutils import Matrix
            ob.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(.6 * s, 4, "Z" if flat else "Y")
for s in (-1, 1):                # поршни
    p0, p1 = Vector((s * 2.6, -.75, .3)), Vector((s * 2.5, -1.9, 3.1))
    d = p1 - p0
    c = L.cyl(.09, d.length, mat=steel, name="piston", verts=10)
    c.location = (p0 + p1) / 2
    c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

# номер
bpy.ops.object.text_add(location=(-.2, -.88, 4.62), rotation=(math.pi / 2, 0, 0))
t = bpy.context.active_object
t.data.body = "57"
t.data.size = 1.25
t.data.align_x = "CENTER"
t.data.extrude = .02
t.data.materials.append(S.flat_material("stencil", (.05, .055, .05), .9))
bpy.ops.object.convert(target="MESH")
L.export("mesa57")
