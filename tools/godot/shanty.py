"""Дом-полуруина «из говна и палок» по клеткам карты → glb для Godot (Blender).

  blender -b -P tools/godot/shanty.py -- --map godot/data/maps/town.json --sign ПРАЧЕЧНАЯ \
      --out godot/houses/town/laundry.glb [--seed 7] [--lean n]

Каждая стена — из разнородных кусков (доски, профнастил, остаток кладки с латкой сверху, фанера, блоки),
куски чуть завалены и разной высоты; окна заколочены, выбиты или со ставнем на одной петле; дверь — проём
с занавеской из старой простыни; крыша — листы внахлёст разного металла, провисает к середине, прижата
покрышками и камнями; навес-пристройка. Правило автора: [[shanty-not-straight]] — ничего по линейке.

Оси: Blender X = x карты, Blender −Y = y карты (Godot +Z), Z — вверх. Начало — угол (x0, y0) дома.
Имена: far_* (север/запад), near_* (юг/восток) — срезаются; roof_* — тает; floor — пол.
Цвет вершин — оттенок куска (Godot умножает текстуру на него).
"""
import argparse
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "art_source/3d/_lib/tex")
H = 2.4

# палитра Пятнадцатой: что идёт на стены и крыши (вес, текстура, толщина, оттенки)
WALL_KINDS = {
    "planks": (0.38, ["weathered_planks", "weathered_brown_planks", "distressed_painted_planks",
                      "wood_peeling_paint_weathered", "blue_painted_planks"], 0.1),
    "sheet": (0.27, ["rusty_corrugated_iron", "worn_corrugated_iron", "corrugated_iron_02",
                     "rusty_metal_sheet", "green_metal_rust"], 0.06),
    "brick": (0.2, ["broken_brick_wall", "slumped_mortar_brick", "rough_plaster_broken"], 0.34),
    "ply": (0.08, ["plywood"], 0.05),
    "block": (0.07, ["concrete_block_wall"], 0.28),
}
ROOF_TEX = [("rusty_corrugated_iron", .45), ("worn_corrugated_iron", .2), ("corrugated_iron_02", .12),
            ("asbestos_sheet", .15), ("rusty_painted_metal", .08)]
TINTS = [(1, 1, 1), (.92, .88, .8), (1, .95, .85), (.85, .9, .88), (.95, .85, .75), (.8, .8, .78)]


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--map", required=True)
    p.add_argument("--sign", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--lean", default="", help="навес-пристройка со стороны n/s/w/e")
    p.add_argument("--ceiling", action="store_true", help="сплошной настил под дырявой кровлей")
    p.add_argument("--open-door", action="store_true", help="свободный проём без занавески")
    p.add_argument("--brick-remnants", action="store_true", help="остатки кирпича вместо фанеры и блоков")
    p.add_argument("--walls", default="", help="своя смесь стен: brick=.6,planks=.2,sheet=.2 — дома города не одинаковые")
    p.add_argument("--wall-tex", default="", help="sheet:green_metal_rust+worn_corrugated_iron — текстуры вида стен")
    p.add_argument("--roofs", default="", help="своя кровля: asbestos_sheet=.8,rusty_corrugated_iron=.2")
    p.add_argument("--rise", type=float, default=.9, help="высота конька над стеной, м")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


# --- материалы ----------------------------------------------------------------

MATS = {}


def material(tid):
    if tid in MATS:
        return MATS[tid]
    m = bpy.data.materials.new(tid)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    d = os.path.join(TEX, tid)

    def img(name, non_color=False):
        p = os.path.join(d, name + ".jpg")
        if not os.path.exists(p):
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(p, check_existing=True)
        if non_color:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    c = img("diff")
    if c:
        nt.links.new(c.outputs["Color"], bs.inputs["Base Color"])
    a = img("arm", True)
    if a:
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(a.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bs.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bs.inputs["Metallic"])
    else:
        bs.inputs["Roughness"].default_value = .85
    n = img("nor", True)
    if n:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    MATS[tid] = m
    return m


def flat_material(name, rgb, rough=.9):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1)
    bs.inputs["Roughness"].default_value = rough
    MATS[name] = m
    return m


# --- геометрия ----------------------------------------------------------------

def uv_box(bm, scale=0.5, off=(0, 0)):
    """UV по доминирующей оси нормали, в метрах (текстура на 2 м), со сдвигом — куски не одинаковые."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lo in f.loops:
            v = lo.vert.co
            if ax == 0:
                u, w = v.y, v.z
            elif ax == 1:
                u, w = v.x, v.z
            else:
                u, w = v.x, v.y
            lo[uv].uv = (u * scale + off[0], w * scale + off[1])


def mesh_object(name, bm, mat, tint, loc=(0, 0, 0), rot=(0, 0, 0), uv=True, rng=None):
    if uv:
        r = rng or random
        uv_box(bm, 0.5, (r.random(), r.random()))
    col = bm.loops.layers.color.verify()
    t = (*tint, 1.0)
    for f in bm.faces:
        for lo in f.loops:
            lo[col] = t
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    bpy.context.scene.collection.objects.link(ob)
    return ob


def slab(sx, sy, sz, cuts=(0, 0, 0), jitter=0.0, topjag=0.0, rng=None, base=True):
    """Брусок sx×sy×sz (низ в z=0 если base), с разбиением и неровностью: дрожь вершин и рваный верх."""
    r = rng or random
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz + (sz / 2 if base else 0)))
    for axis, n in enumerate(cuts):
        if n <= 0:
            continue
        lo = -[sx, sy, sz][axis] / 2 + (0 if axis < 2 or not base else [sx, sy, sz][axis] / 2)
        span = [sx, sy, sz][axis]
        for k in range(1, n + 1):
            co = Vector((0, 0, 0))
            co[axis] = lo + span * k / (n + 1)
            no = Vector((0, 0, 0))
            no[axis] = 1
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    top = max(v.co.z for v in bm.verts)
    # рваный верх: столбики по длине поднимаются/опускаются вместе (обе грани толщины)
    cols = {}
    for v in bm.verts:
        key = round(v.co.x, 3)
        cols.setdefault(key, r.uniform(-topjag, topjag * .4))
    for v in bm.verts:
        if topjag and abs(v.co.z - top) < 1e-4:
            v.co.z += cols[round(v.co.x, 3)]
        if jitter:
            v.co += Vector((r.uniform(-jitter, jitter), r.uniform(-jitter, jitter) * .5, r.uniform(-jitter, jitter)))
    bm.normal_update()
    return bm


def corrugate(bm, amp=0.025, period=0.15, axis=0, face_axis=1):
    """Волна профнастила: вершины смещаются по нормали листа синусом вдоль axis."""
    for v in bm.verts:
        v.co[face_axis] += amp * math.sin(v.co[axis] * 2 * math.pi / period)


# --- стены ----------------------------------------------------------------------

class House:
    def __init__(self, rect, walls, seed, sign):
        self.wall_kinds = WALL_KINDS.copy()
        self.roof_tex = ROOF_TEX
        self.rise = .9
        self.x0, self.y0, self.x1, self.y1 = rect
        self.W = self.x1 - self.x0 + 1
        self.D = self.y1 - self.y0 + 1
        self.walls = walls
        self.r = random.Random(seed)
        self.sign = sign
        self.n = 0
        self.tops = {}          # сторона → [(u0, u1, высота)] — на что ложится крыша

    def name(self, kind, side):
        self.n += 1
        grp = "far" if side in ("n", "w") else "near"
        if kind.startswith("roof"):
            grp = "roof"
        return f"{grp}_{kind}_{self.n}"

    def side_frame(self, side):
        """Начало линии стены (в Blender), направление вдоль, наружу; длина в клетках."""
        W, D = self.W, self.D
        if side == "n":
            return Vector((0, -0.5, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), W
        if side == "s":
            return Vector((0, -(D - 0.5), 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), W
        if side == "w":
            return Vector((0.5, 0, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0)), D
        return Vector((W - 0.5, 0, 0)), Vector((0, -1, 0)), Vector((1, 0, 0)), D

    def cells(self, side):
        out = []
        if side in ("n", "s"):
            yy = self.y0 if side == "n" else self.y1
            for x in range(self.x0, self.x1 + 1):
                out.append((x, yy) in self.walls)
        else:
            xx = self.x0 if side == "w" else self.x1
            for y in range(self.y0, self.y1 + 1):
                out.append((xx, y) in self.walls)
        return out

    def piece(self, side, u0, u1, z0, z1, kind, tid, t, out_off=0.0, lean=0.0, jag=0.0, tag="wall"):
        """Кусок стены от u0 до u1 (клетки вдоль стороны), высотой z0..z1, толщиной t."""
        o, along, out, L = self.side_frame(side)
        r = self.r
        ln = max(0.05, u1 - u0)
        bm = slab(ln, t, z1 - z0, cuts=(max(1, int(ln * 3)), 0, 2), jitter=0.008, topjag=jag, rng=r)
        if kind == "sheet":
            for v in bm.verts:          # волна по длине, на наружной и внутренней грани одинаково
                v.co.y += 0.02 * math.sin(v.co.x * 2 * math.pi / 0.16)
        mid = o + along * ((u0 + u1) / 2) + out * out_off
        ang = math.atan2(along.y, along.x)
        # завал наружу/внутрь — поворот вокруг оси стены у основания
        tilt = Matrix.Rotation(lean, 4, "X")
        for v in bm.verts:
            v.co = tilt @ v.co
        mat = material(tid)
        tint = r.choice(TINTS)
        ob = mesh_object(self.name(tag + "_" + kind, side), bm, mat, tint, rng=r)
        ob.location = (mid.x, mid.y, z0)
        # своя «внешняя» ось: у бруска наружу смотрит +Y локально → повернуть так, чтобы +Y = out
        ob.rotation_euler = (0, 0, math.atan2(out.y, out.x) - math.pi / 2)
        return ob

    def post(self, side, u, h, lean=0.0):
        o, along, out, L = self.side_frame(side)
        p = o + along * u
        bm = slab(0.14, 0.14, h, cuts=(0, 0, 3), jitter=0.006, rng=self.r)
        ob = mesh_object(self.name("post", side), bm, material("rough_wood"), (.75, .7, .62), rng=self.r)
        ob.location = (p.x, p.y, 0)
        ob.rotation_euler = (self.r.uniform(-lean, lean), self.r.uniform(-lean, lean), self.r.uniform(0, 1))
        return ob

    def pick_kind(self):
        r = self.r
        x = r.random()
        acc = 0
        for k, (w, texs, t) in self.wall_kinds.items():
            acc += w
            if x <= acc:
                return k, r.choice(texs), t
        return "planks", WALL_KINDS["planks"][1][0], 0.1

    def build_side(self, side):
        cells = self.cells(side)
        L = len(cells)
        r = self.r
        tops = []
        # окна: в длинных участках, не у углов и не у дверей, через ~3 м
        win = [False] * L
        i = 0
        while i < L:
            if not cells[i]:
                i += 1
                continue
            k = i
            while k < L and cells[k]:
                k += 1
            for c in range(i + 2, k - 2, 3):
                if r.random() < .8:
                    win[c] = True
            i = k
        # двери — дыры в периметре
        i = 0
        while i < L:
            if cells[i]:
                i += 1
                continue
            k = i
            while k < L and not cells[k]:
                k += 1
            if 0 < i and k < L:
                self.door(side, i, k)
            i = k
        # куски по 1..3 клетки; окно — своя клетка (подоконник + перемычка)
        i = 0
        while i < L:
            if not cells[i]:
                i += 1
                continue
            if win[i]:
                self.window(side, i, tops)
                i += 1
                continue
            n = r.randint(1, 3)
            k = i
            while k < L and k - i < n and cells[k] and not win[k]:
                k += 1
            kind, tid, t = self.pick_kind()
            h = H + r.uniform(-0.18, 0.08)
            lean = r.uniform(-0.035, 0.035)
            off = r.uniform(-0.04, 0.04)
            u0 = i - (0.02 if i > 0 else 0)
            u1 = k + (0.02 if k < L else 0)
            if kind == "brick":
                # остаток довоенной кладки, сверху латка из чего было
                bh = r.uniform(0.9, 1.9)
                self.piece(side, u0, u1, 0, bh, kind, tid, t, off, 0, jag=0.22)
                k2, tid2, t2 = r.choice([("planks", r.choice(WALL_KINDS["planks"][1]), .08),
                                         ("sheet", r.choice(WALL_KINDS["sheet"][1]), .05)])
                self.piece(side, u0, u1, bh - 0.12, h, k2, tid2, t2, off + t / 2 - t2 / 2 + 0.015, lean)
            else:
                self.piece(side, u0, u1, 0, h, kind, tid, t, off, lean, jag=0.03 if kind == "planks" else 0)
            if r.random() < .55 or i == 0:
                self.post(side, i, h + 0.05, 0.03)
            tops.append((i, k, h))
            i = k
        if cells and cells[-1]:
            self.post(side, L, H, 0.03)
        self.tops[side] = tops

    def window(self, side, u, tops):
        r = self.r
        kind, tid, t = self.pick_kind()
        if kind == "brick":
            kind, tid, t = "planks", r.choice(WALL_KINDS["planks"][1]), .1
        h = H + r.uniform(-0.15, 0.05)
        sill, lintel = 0.9 + r.uniform(-.05, .05), 1.75 + r.uniform(-.04, .04)
        self.piece(side, u - .02, u + 1.02, 0, sill, kind, tid, t, 0, r.uniform(-.02, .02), tag="win")
        self.piece(side, u - .02, u + 1.02, lintel, h, kind, tid, t, 0, 0, jag=.03, tag="win")
        tops.append((u, u + 1, h))
        o, along, out, L = self.side_frame(side)
        c = o + along * (u + .5)
        ang = math.atan2(out.y, out.x) - math.pi / 2
        grp_side = side
        # рама
        for (du, dz, sx, sz) in ((-.48, (sill + lintel) / 2, .07, lintel - sill), (.48, (sill + lintel) / 2, .07, lintel - sill),
                                 (0, sill, 1.0, .07), (0, lintel, 1.0, .07)):
            bm = slab(sx, t + .03, sz, base=False, rng=r)
            ob = mesh_object(self.name("win_frame", grp_side), bm, material("weathered_planks"), (.8, .75, .68), rng=r)
            p = c + along * du
            ob.location = (p.x, p.y, dz)
            ob.rotation_euler = (0, 0, ang)
        v = r.random()
        dark = flat_material("glass_dark", (.05, .05, .05), .25)
        bm = slab(.9, .02, lintel - sill, base=False, rng=r)
        ob = mesh_object(self.name("win_glass", grp_side), bm, dark, (1, 1, 1), uv=False)
        ob.location = (c.x, c.y, (sill + lintel) / 2)
        ob.rotation_euler = (0, 0, ang)
        if v < .5:   # заколочено: 2–3 доски вкривь
            for j in range(r.randint(2, 3)):
                bm = slab(1.15, .025, .13, base=False, rng=r)
                ob = mesh_object(self.name("win_board", grp_side), bm, material(r.choice(WALL_KINDS["planks"][1])),
                                 r.choice(TINTS), rng=r)
                p = c + out * (t / 2 + .03)
                ob.location = (p.x, p.y, sill + .15 + j * (lintel - sill - .2) / 2.2 + r.uniform(-.05, .05))
                ob.rotation_euler = Euler((0, r.uniform(-.35, .35), ang), "ZXY")
                ob.rotation_euler = (0, 0, 0)
                ob.matrix_world = Matrix.Translation(ob.location) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(r.uniform(-.35, .35), 4, "Y")
        elif v < .8:  # ставень висит на одной петле
            bm = slab(.5, .03, lintel - sill, base=False, rng=r)
            ob = mesh_object(self.name("win_shutter", grp_side), bm, material("blue_painted_planks"), r.choice(TINTS), rng=r)
            p = c + along * .72 + out * (t / 2 + .04)
            ob.matrix_world = (Matrix.Translation((p.x, p.y, (sill + lintel) / 2 - .05)) @ Matrix.Rotation(ang, 4, "Z")
                               @ Matrix.Rotation(r.uniform(.15, .3), 4, "Y"))

    def door(self, side, i, k):
        r = self.r
        o, along, out, L = self.side_frame(side)
        ang = math.atan2(out.y, out.x) - math.pi / 2
        hdoor = 2.1
        for u in (i, k):
            self.post(side, u, hdoor + .15, .02)
        bm = slab(k - i + .3, .14, .14, base=False, rng=r)
        ob = mesh_object(self.name("door_lintel", side), bm, material("rough_wood"), (.75, .7, .62), rng=r)
        p = o + along * ((i + k) / 2)
        ob.location = (p.x, p.y, hdoor + .05)
        ob.rotation_euler = (0, 0, ang)
        # над дверью — стена до верха
        kind, tid, t = "planks", r.choice(WALL_KINDS["planks"][1]), .1
        self.piece(side, i - .02, k + .02, hdoor + .1, H + r.uniform(-.1, .05), kind, tid, t, 0, 0, jag=.03, tag="door")
        # занавеска из старой простыни: складки, низ не дотягивает до пола
        w = k - i - .1
        bm = bmesh.new()
        nx, nz = int(w * 10), 8
        verts = [[bm.verts.new((-w / 2 + w * a / nx, .03 * math.sin(a * 1.3) + r.uniform(-.01, .01),
                                .35 + (hdoor - .4) * b / nz)) for b in range(nz + 1)] for a in range(nx + 1)]
        for a in range(nx):
            for b in range(nz):
                bm.faces.new((verts[a][b], verts[a + 1][b], verts[a + 1][b + 1], verts[a][b + 1]))
        bm.normal_update()
        cloth = flat_material("sheet_cloth", (.78, .74, .66), .95)
        ob = mesh_object(self.name("door_curtain", side), bm, cloth, (1, 1, 1), uv=False)
        ob.location = (p.x, p.y, 0)
        ob.rotation_euler = (0, 0, ang)

    # --- крыша ------------------------------------------------------------------

    def roof(self):
        r = self.r
        W, D = self.W, self.D
        along_x = W >= D
        Lr = (W if along_x else D) + .8         # вдоль конька, с выносом
        span = (D if along_x else W) + .8       # поперёк
        rise = self.rise
        half = span / 2
        slope = math.atan2(rise, half)
        slen = math.hypot(half, rise)
        sag = .14
        base_z = H - .1
        x = -.4
        sw = .92
        while x < Lr - .4:
            for sgn in (-1, 1):
                for row in range(2):
                    if r.random() < .035:
                        continue                        # дыра — дальше заплатка брезентом
                    tid = r.choices([t for t, _ in self.roof_tex], [w for _, w in self.roof_tex])[0]
                    ln = slen / 2 + .12
                    bm = slab(sw, ln, .025, cuts=(int(sw / .05), 3, 0), base=False, rng=r)
                    if "asbestos" not in tid:
                        for v in bm.verts:
                            v.co.z += .018 * math.sin(v.co.x * 2 * math.pi / .15)
                    else:
                        for v in bm.verts:
                            v.co.z += .02 * math.sin(v.co.x * 2 * math.pi / .18)
                    ob = mesh_object(self.name("roof_sheet", "n"), bm, material(tid), r.choice(TINTS), rng=r)
                    t = (row + .5) / 2
                    dist = t * half
                    u = x + sw / 2
                    z = base_z + rise * (1 - t) - sag * math.sin(math.pi * min(max(u, 0), Lr - .8) / (Lr - .8)) * (1 - t)
                    off = sgn * dist
                    jit = r.uniform(-.03, .03)
                    if along_x:
                        loc = Vector((u - .4 + .4, -(D / 2) + off, z + row * .015))
                        rot = Matrix.Rotation(math.pi / 2, 4, "Z")
                    else:
                        loc = Vector((W / 2 + off, -(u - .4 + .4), z + row * .015))
                        rot = Matrix.Identity(4)
                    # уклон: лист смотрит вниз-наружу
                    tilt = Matrix.Rotation(sgn * slope, 4, "X")
                    ob.matrix_world = (Matrix.Translation(loc) @ rot @ Matrix.Rotation(math.pi / 2, 4, "Z") @ tilt
                                       @ Matrix.Rotation(r.uniform(-.03, .03), 4, "Z"))
                    if along_x:
                        ob.matrix_world = (Matrix.Translation(loc) @ Matrix.Rotation(-sgn * slope, 4, "X")
                                           @ Matrix.Rotation(jit, 4, "Z"))
                    else:
                        ob.matrix_world = (Matrix.Translation(loc) @ Matrix.Rotation(sgn * slope, 4, "Y")
                                           @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(jit, 4, "Z"))
            x += sw - .08
        # конёк — гнутый лист
        bm = slab(Lr, .35, .05, base=False, rng=r)
        ob = mesh_object(self.name("roof_ridge", "n"), bm, material("rusty_metal_sheet"), (.9, .85, .8), rng=r)
        mid = Vector((W / 2, -D / 2, base_z + rise + .02))
        ob.location = mid
        ob.rotation_euler = (0, 0, 0 if along_x else math.pi / 2)
        # брезент на дыры, покрышки и камни — прижимать листы от ветра
        for j in range(r.randint(1, 2)):
            tw, tl = r.uniform(1.6, 2.6), r.uniform(1.2, 2.0)
            bm = slab(tw, tl, .01, cuts=(6, 6, 0), jitter=.02, base=False, rng=r)
            tarp = flat_material("tarp_" + str(j), r.choice([(.25, .35, .45), (.35, .4, .3), (.55, .45, .3)]), .9)
            ob = mesh_object(self.name("roof_tarp", "n"), bm, tarp, (1, 1, 1), uv=False)
            self._on_roof(ob, r.uniform(.2, .8), r.uniform(.15, .55), r.choice((-1, 1)), along_x, W, D, rise, base_z, half, slope, .05)
        for j in range(r.randint(4, 7)):
            bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.1, major_segments=16, minor_segments=8)
            ob = bpy.context.active_object
            ob.name = self.name("roof_tire", "n")
            ob.data.materials.append(flat_material("rubber", (.06, .06, .06), .95))
            self._on_roof(ob, r.uniform(.05, .95), r.uniform(.3, .8), r.choice((-1, 1)), along_x, W, D, rise, base_z, half, slope, .1)
        for j in range(r.randint(3, 6)):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=r.uniform(.1, .18), subdivisions=1)
            ob = bpy.context.active_object
            ob.name = self.name("roof_stone", "n")
            ob.scale = (1, r.uniform(.7, 1), r.uniform(.5, .8))
            ob.data.materials.append(flat_material("stone", (.2, .17, .14), .95))
            self._on_roof(ob, r.uniform(.05, .95), r.uniform(.4, .9), r.choice((-1, 1)), along_x, W, D, rise, base_z, half, slope, .08)
        # труба печи — для пара из чанов
        bpy.ops.mesh.primitive_cylinder_add(radius=.11, depth=1.3, vertices=12)
        ob = bpy.context.active_object
        ob.name = self.name("roof_pipe", "n")
        ob.data.materials.append(material("rusty_metal_sheet"))
        ob.location = (W - 2.0, -1.3, base_z + .7)
        ob.rotation_euler = (r.uniform(-.06, .06), r.uniform(-.06, .06), 0)

    def _on_roof(self, ob, u, t, sgn, along_x, W, D, rise, base_z, half, slope, lift):
        Lr = W if along_x else D
        z = base_z + rise * (1 - t) + lift
        if along_x:
            ob.location = (u * W, -(D / 2) - sgn * t * half, z)
            ob.rotation_euler = (sgn * slope, 0, self.r.uniform(0, 3))
        else:
            ob.location = (W / 2 + sgn * t * half, -u * D, z)
            ob.rotation_euler = (0, sgn * slope, self.r.uniform(0, 3))

    def floor(self):
        bm = slab(self.W - 1, self.D - 1, .03, cuts=(0, 0, 0), rng=self.r)
        ob = mesh_object("floor", bm, material("old_wooden_floor_02"), (.9, .85, .78), rng=self.r)
        ob.location = (self.W / 2, -self.D / 2, -.02)

    def lean_to(self, side):
        """Навес у стены: столбы и лист внаклон, под ним — дрова/хлам ставит игра."""
        r = self.r
        o, along, out, L = self.side_frame(side)
        a, b = L * .2, L * .75
        depth = 2.0
        for u in (a, b, (a + b) / 2):
            p = o + along * u + out * depth
            bm = slab(.12, .12, 1.85, rng=r)
            ob = mesh_object(self.name("roof_leanpost", side), bm, material("rough_wood"), (.75, .7, .62), rng=r)
            ob.location = (p.x, p.y, 0)
            ob.rotation_euler = (r.uniform(-.05, .05), r.uniform(-.05, .05), 0)
        mid = o + along * ((a + b) / 2) + out * (depth / 2)
        bm = slab(b - a + .3, depth + .4, .025, cuts=(int((b - a) / .05), 2, 0), base=False, rng=r)
        for v in bm.verts:
            v.co.z += .018 * math.sin(v.co.x * 2 * math.pi / .15)
        ob = mesh_object(self.name("roof_lean", side), bm, material("rusty_corrugated_iron"), (.95, .9, .85), rng=r)
        ang = math.atan2(out.y, out.x) - math.pi / 2
        ob.matrix_world = (Matrix.Translation((mid.x, mid.y, 2.05)) @ Matrix.Rotation(ang, 4, "Z")
                           @ Matrix.Rotation(-.2, 4, "X"))


def main():
    a = args()
    d = json.load(open(a.map, encoding="utf-8"))
    roof = next(r for r in d["roofs"] if (r.get("sign") or "") == a.sign)
    walls = set()
    for p in d["props"]:
        if p["n"].startswith(("wall_", "vwall_")):
            for i in range(p["fw"]):
                for j in range(p["fh"]):
                    walls.add((p["x"] + i, p["y"] + j))
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    h = House((roof["x0"], roof["y0"], roof["x1"], roof["y1"]), walls, a.seed or roof.get("seed", 1), a.sign)
    if a.brick_remnants:
        h.wall_kinds["brick"] = (0.35, *WALL_KINDS["brick"][1:])
    if a.walls:
        mix = {k: float(v) for k, v in (q.split("=") for q in a.walls.split(","))}
        s = sum(mix.values())
        h.wall_kinds = {k: (w / s, *WALL_KINDS[k][1:]) for k, w in mix.items()}
    for q in filter(None, a.wall_tex.split(",")):
        k, tx = q.split(":")
        h.wall_kinds[k] = (h.wall_kinds[k][0], tx.split("+"), h.wall_kinds[k][2])
    if a.roofs:
        h.roof_tex = [(k, float(v)) for k, v in (q.split("=") for q in a.roofs.split(","))]
    h.rise = a.rise
    for side in ("n", "w", "s", "e"):
        h.build_side(side)
    h.floor()
    h.roof()
    if a.ceiling:
        # Настил принадлежит крыше: прореха в жести не превращает комнату в улицу.
        deck = mesh_object("roof_deck", slab(h.W - .2, h.D - .2, .06),
                           material("rough_wood"), (.55, .48, .4), rng=h.r)
        deck.location = (h.W / 2, -h.D / 2, H - .22)
    if a.open_door:
        # Снимаем после сборки, чтобы не менять последовательность случайных деталей дома.
        for obj in list(bpy.context.scene.objects):
            if "door_curtain" in obj.name:
                bpy.data.objects.remove(obj, do_unlink=True)
    if a.lean:
        h.lean_to(a.lean)
    for ob in bpy.context.scene.objects:
        ob.select_set(True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    kw = dict(filepath=os.path.abspath(a.out), export_format="GLB", use_selection=True, export_image_format="JPEG",
              export_apply=True)
    try:
        bpy.ops.export_scene.gltf(export_vertex_color="ACTIVE", **kw)
    except TypeError:
        bpy.ops.export_scene.gltf(export_colors=True, **kw)
    json.dump({"x0": h.x0, "y0": h.y0, "x1": h.x1, "y1": h.y1, "sign": a.sign or None},
              open(os.path.splitext(a.out)[0] + ".json", "w"), ensure_ascii=False)
    print("OK", a.out, len(bpy.context.scene.objects), "кусков")


if __name__ == "__main__":
    main()
