"""Предмет, вплавленный в модель Tripo (сковородка в руке повара): в мирных клипах — в кисти, в бою — на поясе.

Tripo строит одну сетку на всё; предмет, нарисованный в руке у бедра, получает веса пополам от кисти и бедра
и растягивается, стоит руке двинуться. Здесь его точки выбираются один раз и сохраняются рядом с моделью:

  blender -b -P tools/sprite3d/hand_prop.py -- MODEL.glb --disk X,Z,R [--side Right] [--leg 0.085] [--check out]

  --disk   круг предмета в профиль (вид сбоку, метры модели: X вперёд/назад, Z вверх), радиус R;
  --leg    точки ближе к оси ноги, чем это, — штанина, не предмет;
  --check  снимки front/side с выбранным красным — проверить глазами.
  В hand_prop.json "belt": null — предмет всегда в кисти (клюка, верёвка в руке у Марты: на поясе её
  невыделенные пряди тянулись бы к кисти).
  --stick X,Y,Z [--radius R] — палка (клюка старика): точки у отрезка от кисти до нижнего конца X,Y,Z
           (метры модели); такой предмет всегда в кисти целиком — и в бою (бьют им), на пояс не переезжает.
Пишет <папка модели>/hand_prop.json: номера точек, кости кисти и пояса, подъём на поясе.

render.py сам находит hand_prop.json рядом с моделью: в клипах с оружием и в смертях предмет висит на
поясе (точки целиком на бедре, подняты на lift), в остальных — целиком в кисти. Ничего не тянется.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import intersect_point_line

BELT_CLIPS = ("*_armed", "attack*", "hit*", "dodge", "miss", "die*")


class HandProp:
    """Переключает предмет между кистью и поясом правкой весов и положения точек (одна сетка, без копий)."""

    def __init__(self, path, meshes, arm):
        import fnmatch
        spec = json.load(open(path))
        self.ob = next(o for o in meshes if o.name == spec["mesh"] or len(o.data.vertices) == spec["count"])
        self.idx = spec["verts"]
        self.hand, self.belt = spec["hand"], spec.get("belt")      # belt None — палка: всегда в кисти
        self.lift = Vector(spec.get("lift", (0, 0, 0)))
        self.match = lambda name: any(fnmatch.fnmatch(name, p) for p in BELT_CLIPS)
        vs = self.ob.data.vertices
        self.rest = {i: vs[i].co.copy() for i in self.idx}
        inv = self.ob.matrix_world.to_3x3().inverted()
        self.shift = inv @ self.lift       # подъём в осях сетки
        for g in (self.hand, self.belt):
            if g and g not in self.ob.vertex_groups:
                self.ob.vertex_groups.new(name=g)
        self.mode = None
        self.seam_mask()

    def seam_mask(self):
        """Предмет — часть общей сетки: грани между его точками и соседними (кисть, штанина) при переезде на пояс
        растягиваются «палкой» от кулака до пояса. Соседнее кольцо точек прячем маской, пока предмет на поясе."""
        sel = set(self.idx)
        ring = set()
        for e in self.ob.data.edges:
            a, b = e.vertices
            if (a in sel) != (b in sel):
                ring.add(b if a in sel else a)
        g = self.ob.vertex_groups.new(name="_hp_seam")
        g.add(list(ring), 1.0, "REPLACE")
        self.mask = self.ob.modifiers.new("hp_seam", "MASK")
        self.mask.vertex_group, self.mask.invert_vertex_group = g.name, True
        self.mask.show_render = self.mask.show_viewport = False
        self.ring = len(ring)

    def set(self, clip):
        mode = "belt" if self.belt and self.match(clip) else "hand"
        if mode == self.mode:
            return
        self.mode = mode
        ob, vs = self.ob, self.ob.data.vertices
        for g in ob.vertex_groups:
            g.remove(self.idx)
        ob.vertex_groups[self.belt if mode == "belt" else self.hand].add(self.idx, 1.0, "REPLACE")
        # кольцо прячем всегда: и в руке предмет отходит от штанины — грани между ними тянулись полосой (Мо, 06.12)
        self.mask.show_render = self.mask.show_viewport = True
        for i in self.idx:
            vs[i].co = self.rest[i] + (self.shift if mode == "belt" else Vector())
        ob.data.update()


def select(ob, arm, disk, side="Right", leg=0.085):
    B = lambda n: arm.matrix_world @ arm.data.bones[f"mixamorig:{side}{n}"].head_local
    hip, knee, ank, hand = B("UpLeg"), B("Leg"), B("Foot"), B("Hand")
    out_sign = -1 if hand.y < 0 else 1          # наружу от тела — в сторону кисти

    def legd(p):
        best = 9
        for a, b in ((hip, knee), (knee, ank)):
            _, t = intersect_point_line(p, a, b)
            t = min(1, max(0, t))
            best = min(best, (p - (a + (b - a) * t)).length)
        return best
    cx, cz, r = disk
    hip_side = (hip.y + hand.y) / 2
    sel = []
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        outside = (p.y - hip_side) * out_sign > 0
        in_disk = (p.x - cx) ** 2 + (p.z - cz) ** 2 < r * r and (p.y - hand.y * .6) * out_sign > 0
        handle = abs(p.x - hand.x) < .05 and cz + r * .6 < p.z < hand.z - .075
        if outside and ((in_disk and legd(p) > leg) or (handle and legd(p) > leg + .035)):
            sel.append(v.index)
    return sel, hip, hand


def select_stick(ob, arm, tip, side="Right", radius=.03, leg=.07, top=None):
    """Точки палки: у отрезка от top (по умолчанию — над концом, на высоте кисти: клюка стоит почти
    отвесно, а запястье сбоку от неё) до нижнего конца tip."""
    B = lambda n: arm.matrix_world @ arm.data.bones[f"mixamorig:{side}{n}"].head_local
    hip, knee, ank, hand = B("UpLeg"), B("Leg"), B("Foot"), B("Hand")
    tip = Vector(tip)
    top = Vector(top) if top else Vector((tip.x, tip.y, hand.z + .03))

    def legd(p):
        best = 9
        for a, b in ((hip, knee), (knee, ank)):
            _, t = intersect_point_line(p, a, b)
            t = min(1, max(0, t))
            best = min(best, (p - (a + (b - a) * t)).length)
        return best
    sel = []
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        q, t = intersect_point_line(p, top, tip)
        if -.02 <= t <= 1.05 and (p - q).length < radius and legd(p) > leg:
            sel.append(v.index)
    return sel


def check(ob, sel, out):
    """Снимки модели спереди и сбоку, выбранное — красным."""
    col = ob.data.color_attributes.new("_sel", "FLOAT_COLOR", "POINT")
    ss = set(sel)
    for i in range(len(ob.data.vertices)):
        col.data[i].color = (1, 0, 0, 1) if i in ss else (.8, .8, .8, 1)
    m = bpy.data.materials.new("_sel")
    m.use_nodes = True
    nt = m.node_tree
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "_sel"
    e = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(a.outputs["Color"], e.inputs["Color"])
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    ob.data.materials.clear()
    ob.data.materials.append(m)
    sc = bpy.context.scene
    sc.render.resolution_x = sc.render.resolution_y = 500
    cd = bpy.data.cameras.new("c")
    cd.type, cd.ortho_scale = "ORTHO", 1.1
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    for name, loc, rot in (("front", (3, 0, .5), (math.pi / 2, 0, math.pi / 2)),
                           ("side", (0, -3, .5), (math.pi / 2, 0, 0))):
        cam.location, cam.rotation_euler = loc, rot
        sc.render.filepath = f"{out}_{name}.png"
        bpy.ops.render.render(write_still=True)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--disk")
    ap.add_argument("--stick", help="нижний конец палки X,Y,Z — вместо --disk")
    ap.add_argument("--radius", type=float, default=.03)
    ap.add_argument("--top", help="верхний конец палки X,Y,Z (по умолчанию над нижним, на высоте кисти)")
    ap.add_argument("--side", default="Right")
    ap.add_argument("--leg", type=float, default=.085)
    ap.add_argument("--lift", default="0,-0.012,0.03", help="подъём на поясе, м (x,y,z мира модели)")
    ap.add_argument("--check")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(a.model))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    ob = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    if a.stick:
        sel = select_stick(ob, arm, [float(v) for v in a.stick.split(",")], a.side, a.radius,
                           top=[float(v) for v in a.top.split(",")] if a.top else None)
    else:
        sel, _, _ = select(ob, arm, [float(v) for v in a.disk.split(",")], a.side, a.leg)
    print("выбрано точек:", len(sel))
    spec = {"mesh": ob.name, "count": len(ob.data.vertices), "verts": sel,
            "hand": f"mixamorig:{a.side}Hand", "belt": None if a.stick else f"mixamorig:{a.side}UpLeg",
            "kind": "stick" if a.stick else "item",
            "lift": [float(v) for v in a.lift.split(",")]}
    with open(os.path.join(os.path.dirname(os.path.abspath(a.model)), "hand_prop.json"), "w") as f:
        json.dump(spec, f)
    if a.check:
        check(ob, sel, a.check)


if __name__ == "__main__":
    main()
