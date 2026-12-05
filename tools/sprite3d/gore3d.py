"""Увечья и особые смерти при рендере (внутри Blender) — для любого героя со скелетом Mixamo.

Ничего не рисуем руками под каждого героя:
- отрубленное прячем маской по весам костей (голова, правая рука, всё выше пояса);
- изнанка сетки шейдером окрашена «мясом» — срез сам выглядит раной, культю лепить не надо;
- лазер: накал → обугливание → осыпается сверху вниз в кучку пепла;
- плазма: зелёное свечение → тело оседает в лужу;
- огонь: копоть по ходу клипа.
Клипы движения к этим смертям — tools/sprite3d/deaths.py.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

# какие кости (с потомками) пропадают в клипе
# вырван бок туловища (дробовик сбоку): +1 — левый бок героя (+X модели), −1 — правый; голова, руки, ноги целы
SIDE_CUTS = {"die_side_l": 1, "die_side_r": -1}
TORSO = {"Hips", "Spine", "Spine1", "Spine2"}
WOUND = "_wound"     # атрибут вершин: где изнанка — мясо
CUT_AT = .12          # бок срезается от этой доли полуширины туловища наружу
# по ходу клипа: (доля клипа 0…1, кости) — очередь: на второй пуле отлетает левое предплечье
TIMED_CUTS = {"die_riddled": [(.13, ("LeftForeArm",))]}
CUTS = {"die_head": ("Head",), "die_arm": ("RightArm",), "die_half": ("Spine1",), "die_half_burst": ("Spine1",),
        "die_explosion": ("Head", "RightArm", "LeftArm", "RightUpLeg")}   # = куски, что летят (pieces)
FLESH = (.32, .03, .03)
# «пополам»: верхняя половина не картинкой поверх (движок), а в 3D прямо в клипе — тяжело заваливается
# назад от стрелка и ложится на землю; в разрыве в клочья (…_burst) её нет — она разлетается кусками
HALF_FALL = {"die_half"}
HALF_SEC = 1.3          # длина клипа die_half, с (deaths.py)
# рисованные раны (Tripo по картинкам art_source/3d/_lib/gore_src): обрубок — на сустав срезом к утрате
LIB = Path(__file__).resolve().parents[2] / "art_source" / "3d" / "_lib" / "gore"
STUMP_PIECE = {"Head": "arm", "Spine1": "waist"}          # остальное (руки, ноги) — обрубок руки
_PIECES = {}
FLAT_PIECES = {"side"}       # плоская рана: лицо — по нормалям
FLAT_RIM = 1.25             # кайма плоской раны, доля радиуса красного
KEEP_DEPTH = .45             # сколько кожи оставить за срезом обрубка, доля радиуса среза


def lib_piece(kind):
    """Модель раны и её срез, найденный по краске текстуры: (объекты, центр, нормаль, радиус) в осях модели.
    Срез — где краска красная (мясо), а не цвета кожи; нормаль — средняя по этим точкам."""
    if kind in _PIECES:
        return _PIECES[kind]
    path = LIB / f"{kind}.glb"
    if not path.exists():
        _PIECES[kind] = None
        return None
    import numpy as np
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objs = [o for o in bpy.data.objects if o not in before]
    ob = next(o for o in objs if o.type == "MESH")
    for o in objs:                       # пустышки импорта — прочь; сетку — в мировые оси без родителя
        if o is not ob:
            bpy.data.objects.remove(o, do_unlink=True)
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    me = ob.data
    for m in me.materials:               # притушить: яркий жир и мясо рисунка читаются как пицца
        if m and m.use_nodes:
            dull(m)
    img = next(n.image for m in me.materials if m and m.use_nodes for n in m.node_tree.nodes
               if n.type == "TEX_IMAGE" and n.image)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    uv = me.uv_layers.active.data
    red = np.zeros(len(me.vertices))
    for loop in me.loops:
        u, v = uv[loop.index].uv
        r, g, b, _ = px[min(h - 1, max(0, int(v * h))), min(w - 1, max(0, int(u * w)))]
        red[loop.vertex_index] = max(red[loop.vertex_index], float(r - g))
    idx = [i for i, x in enumerate(red) if x > .3]
    c = sum((me.vertices[i].co for i in idx), Vector()) / max(1, len(idx))
    # лицо среза: у обрубка — от середины модели к красному (нормали сбивают мазки крови по коже);
    # у плоской раны (бок) — средняя нормаль красного
    mid = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
    if kind in FLAT_PIECES or (c - mid).length < 1e-4:
        n = sum((me.vertices[i].normal for i in idx), Vector()).normalized()
    else:
        n = (c - mid).normalized()
    d = sorted(((me.vertices[i].co - c) - n * (me.vertices[i].co - c).dot(n)).length for i in idx)
    rad = d[len(d) * 7 // 10] if d else .3
    # от обрубка — только срез и короткий край кожи: длинная труба вылезает сквозь плечо и бока
    # у плоской раны — только сама рана с узкой каймой кожи: широкий ободок торчит за силуэтом
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)

    def away(v):
        d = v.co - c
        if kind in FLAT_PIECES:
            return (d - n * d.dot(n)).length > FLAT_RIM * rad
        return d.dot(n) < -KEEP_DEPTH * rad
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if away(v)], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    ob.hide_render = True
    print("рана", kind, "точек среза", len(idx), "радиус", round(rad, 3))
    _PIECES[kind] = (ob, c, n, rad)
    return _PIECES[kind]


def dull(m, sat=.95, val=.48):
    """Цвет текстуры раны: насыщенность и яркость ниже (Hue/Saturation/Value между картинкой и BSDF)."""
    nt = m.node_tree
    tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not tex or not bsdf or any(n.type == "HUE_SAT" for n in nt.nodes):
        return
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = sat, val
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = .55


def place_piece(kind, arm, bone_name, at, axis, r, name):
    """Копия раны kind: срез в точке at, лицом по axis, радиус среза r; едет с костью bone_name."""
    lp = lib_piece(kind)
    if not lp:
        return None
    src, c, n, rad = lp
    ob = src.copy()
    ob.data = src.data
    ob.name = name
    bpy.context.scene.collection.objects.link(ob)
    k = r / rad
    rot = n.rotation_difference(axis).to_matrix().to_4x4()
    m = Matrix.Translation(at) @ rot @ Matrix.Diagonal((k, k, k, 1)) @ Matrix.Translation(-c)
    ob.parent = arm
    ob.parent_type = "BONE"
    ob.parent_bone = bone_name
    ob.matrix_world = m
    ob.hide_render = True
    return ob
FX = {
    # имя: (свечение RGB, цвет обугливания, чем кончается: pile/puddle/None)
    "die_laser": ((1.0, .35, .08), (.05, .045, .04), "pile"),
    "die_plasma": ((.35, 1.0, .25), (.12, .35, .08), "puddle"),
    "die_fire": ((1.0, .45, .1), (.06, .05, .045), None),
}


def facing(arm):
    """Перёд скелета в покое (мир, по земле): от пяток к носкам."""
    mw = arm.matrix_world
    v = Vector((0, 0, 0))
    for side in ("Left", "Right"):
        foot = next((b for b in arm.data.bones if short(b.name) == side + "Foot"), None)
        toe = next((b for b in arm.data.bones if short(b.name) == side + "ToeBase"), None)
        if foot and toe:
            v += mw @ toe.head_local - mw @ foot.head_local
    v.z = 0
    return v.normalized() if v.length > 1e-6 else Vector((0, -1, 0))


def short(name):
    return name.split(":")[-1]


def descendants(arm, roots):
    out = set()
    for b in arm.data.bones:
        x = b
        while x:
            if short(x.name) in roots:
                out.add(b.name)
                break
            x = x.parent
    return out


def bone_of(v, names):
    """Кость с наибольшим весом у вершины; служебные группы (_cut_…, _stow) не в счёт — у них вес 1,
    и они перебивали настоящую кость (голова не попадала под срез «пополам»)."""
    best = max((g for g in v.groups if not names.get(g.group, "_").startswith("_")),
               key=lambda g: g.weight, default=None)
    return names.get(best.group) if best else None


def meat_color(nt, socket):
    """Цвет мяса как на рисованных ранах: волокна мышц (полосы), пятна темнее, сгустки почти чёрные.
    Ровная красная заливка читается как пластик."""
    fib = node(nt, "ShaderNodeTexWave", Scale=26.0, Distortion=7.0, Detail=4.0)
    noise = node(nt, "ShaderNodeTexNoise", Scale=9.0, Detail=5.0)
    clot = node(nt, "ShaderNodeTexVoronoi", Scale=14.0)
    mix = nt.nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = .45
    nt.links.new(fib.outputs["Fac"], mix.inputs[0])
    nt.links.new(noise.outputs["Fac"], mix.inputs[2])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .25, (.10, .012, .01, 1)
    e[1].position, e[1].color = .85, (.50, .11, .09, 1)
    mid = e.new(.55)
    mid.color = (.30, .045, .04, 1)
    nt.links.new(mix.outputs[0], ramp.inputs[0])
    dark = nt.nodes.new("ShaderNodeMix")
    dark.data_type = "RGBA"
    dark.inputs["B"].default_value = (.035, .004, .004, 1)
    th = nt.nodes.new("ShaderNodeMath")
    th.operation, th.inputs[1].default_value = "LESS_THAN", .12
    nt.links.new(clot.outputs["Distance"], th.inputs[0])
    nt.links.new(th.outputs[0], dark.inputs["Factor"])
    nt.links.new(ramp.outputs[0], dark.inputs["A"])
    nt.links.new(dark.outputs["Result"], socket)


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


class Gore:
    def __init__(self, meshes, arm, root):
        self.meshes, self.arm, self.root = meshes, arm, root
        self.values = []          # (узел, что за величина)
        self.flesh_inside()
        self.masks = {}
        for clip, roots in CUTS.items():
            self.masks[clip] = self.mask_group(clip, descendants(arm, roots))
        self.props = {}
        self.halves = {}
        self.flames, self.flame_vals = self.flame_cards()
        self.stumps = {clip: [o for r in roots for o in self.stump(r)] for clip, roots in CUTS.items()}
        for clip, side in SIDE_CUTS.items():
            self.masks[clip], self.stumps[clip] = self.side_cut(clip, side)
        self.timed = {clip: [(t, self.mask_group(f"{clip}_{i}", descendants(arm, roots)),
                              [o for r in roots for o in self.stump(r)]) for i, (t, roots) in enumerate(cuts)]
                      for clip, cuts in TIMED_CUTS.items()}
        # где изнанка — мясо: у краёв срезов этого клипа (иначе изнанка ткани: лямки, подол)
        self.wounds = {}
        for clip in list(self.masks) + list(self.timed):
            names = ["_cut_" + clip] + [f"_cut_{clip}_{i}" for i in range(len(TIMED_CUTS.get(clip, [])))]
            self.wounds[clip] = self.wound_near(names)

    # --- материалы: изнанка = мясо, плюс ручки для эффектов
    def flesh_inside(self):
        done = set()
        for ob in self.meshes:
            for slot in ob.material_slots:
                m = slot.material
                if not m or m in done:
                    continue
                done.add(m)
                m.use_nodes = True
                if hasattr(m, "surface_render_method"):
                    m.surface_render_method = "DITHERED"
                nt = m.node_tree
                out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
                link = next((l for l in nt.links if l.to_socket == out.inputs["Surface"]), None)
                if not link:
                    continue
                src = link.from_socket
                nt.links.remove(link)
                geo = nt.nodes.new("ShaderNodeNewGeometry")
                flesh = node(nt, "ShaderNodeBsdfPrincipled", **{"Base Color": (*FLESH, 1), "Roughness": .55})
                meat_color(nt, flesh.inputs["Base Color"])
                inside = nt.nodes.new("ShaderNodeMixShader")
                attr = nt.nodes.new("ShaderNodeAttribute")
                attr.attribute_type, attr.attribute_name = "GEOMETRY", WOUND
                near = nt.nodes.new("ShaderNodeMath")
                near.operation = "MULTIPLY"
                nt.links.new(geo.outputs["Backfacing"], near.inputs[0])
                nt.links.new(attr.outputs["Fac"], near.inputs[1])
                nt.links.new(near.outputs[0], inside.inputs[0])
                nt.links.new(src, inside.inputs[1])
                nt.links.new(flesh.outputs[0], inside.inputs[2])
                char = node(nt, "ShaderNodeBsdfPrincipled", **{"Base Color": (.05, .045, .04, 1), "Roughness": .9})
                char_mix = nt.nodes.new("ShaderNodeMixShader")
                char_mix.inputs[0].default_value = 0
                nt.links.new(inside.outputs[0], char_mix.inputs[1])
                nt.links.new(char.outputs[0], char_mix.inputs[2])
                glow = node(nt, "ShaderNodeEmission", Strength=1.4)
                glow_mix = nt.nodes.new("ShaderNodeMixShader")
                glow_mix.inputs[0].default_value = 0
                nt.links.new(char_mix.outputs[0], glow_mix.inputs[1])
                nt.links.new(glow.outputs[0], glow_mix.inputs[2])
                # осыпание: прозрачно всё, что выше порога (с рваным краем от шума)
                sep = nt.nodes.new("ShaderNodeSeparateXYZ")
                nt.links.new(geo.outputs["Position"], sep.inputs[0])
                noise = node(nt, "ShaderNodeTexNoise", Scale=18.0)
                k = nt.nodes.new("ShaderNodeMath")
                k.operation, k.inputs[1].default_value = "MULTIPLY", .12
                nt.links.new(noise.outputs["Fac"], k.inputs[0])
                h = nt.nodes.new("ShaderNodeMath")
                h.operation = "ADD"
                nt.links.new(sep.outputs["Z"], h.inputs[0])
                nt.links.new(k.outputs[0], h.inputs[1])
                cut = nt.nodes.new("ShaderNodeMath")
                cut.operation, cut.inputs[1].default_value = "GREATER_THAN", 99.0
                nt.links.new(h.outputs[0], cut.inputs[0])
                clear = nt.nodes.new("ShaderNodeBsdfTransparent")
                fade = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(cut.outputs[0], fade.inputs[0])
                nt.links.new(glow_mix.outputs[0], fade.inputs[1])
                nt.links.new(clear.outputs[0], fade.inputs[2])
                nt.links.new(fade.outputs[0], out.inputs["Surface"])
                self.values.append({"char": char_mix.inputs[0], "char_rgb": char.inputs["Base Color"],
                                    "glow": glow_mix.inputs[0], "glow_rgb": glow.inputs["Color"],
                                    "cut": cut.inputs[1]})

    def mask_group(self, clip, bones):
        mods = []
        for ob in self.meshes:
            names = {g.index: g.name for g in ob.vertex_groups}
            vg = ob.vertex_groups.new(name="_cut_" + clip)
            for v in ob.data.vertices:
                if bone_of(v, names) in bones:
                    vg.add([v.index], 1.0, "REPLACE")
            mod = ob.modifiers.new("_cut_" + clip, "MASK")
            mod.vertex_group, mod.invert_vertex_group = vg.name, True
            mod.show_render = mod.show_viewport = False
            mods.append(mod)
        return mods

    def wound_near(self, groups, reach=.25, soft=.12):
        """Сила «мяса на изнанке» по вершинам: 1 ближе reach м к отсечённому (вершины групп groups),
        к reach+soft сходит на нет. {объект: [float]}."""
        out = {}
        for ob in self.meshes:
            idx = {ob.vertex_groups[g].index for g in groups if g in ob.vertex_groups}
            mw = ob.matrix_world
            pts = [mw @ v.co for v in ob.data.vertices]
            gone = [i for i, v in enumerate(ob.data.vertices) if any(g.group in idx and g.weight > .5
                                                                      for g in v.groups)]
            if not gone:
                out[ob] = None
                continue
            kd = KDTree(len(gone))
            for k, i in enumerate(gone):
                kd.insert(pts[i], k)
            kd.balance()
            vals = []
            for p in pts:
                d = kd.find(p)[2]
                vals.append(max(0.0, min(1.0, 1 - (d - reach) / soft)))
            out[ob] = vals
        return out

    def set_wound(self, per_ob):
        for ob in self.meshes:
            a = ob.data.attributes.get(WOUND) or ob.data.attributes.new(WOUND, "FLOAT", "POINT")
            vals = (per_ob or {}).get(ob)
            a.data.foreach_set("value", vals if vals else [0.0] * len(ob.data.vertices))
            ob.data.update()

    def half_fall(self, clip):
        """fx(t) для «пополам»: при первом кадре снимаем верхнюю половину в позе этого кадра отдельной
        сеткой (под Pivot — поворот направления её крутит сам) и дальше роняем её: кувырок назад вокруг
        поперечной оси через срез, отъезд от стрелка, падение до земли (нижняя точка не ниже пола)."""
        def fx(t):
            if clip not in self.halves:
                self.halves[clip] = self.snap_half(clip)
            o = self.halves[clip]
            for x in (o, *o.children):
                x.hide_render = False
            pivot, fwd, right, sign, pts = self._fall[o.name]
            sec = t * HALF_SEC
            k = min(1.0, sec / .62)
            theta = sign * math.radians(98) * k * k                # ускоряется, как падающее
            back = .42 * k
            m = (Matrix.Translation(pivot - fwd * back) @ Matrix.Rotation(theta, 4, right)
                 @ Matrix.Translation(-pivot))
            low = min((m @ q).z for q in pts)
            drop = 4.9 * sec * sec
            m = Matrix.Translation((0, 0, -min(low, drop) if low > 0 else -low)) @ m
            o.matrix_basis = m
        return fx

    def snap_half(self, clip):
        arm, root = self.arm, self.root
        bones = descendants(arm, CUTS[clip])
        for mods in self.masks.values():
            for m in mods:
                m.show_render = m.show_viewport = False
        # остальные маски (шов вплавленного предмета, hand_prop.seam_mask) тоже выключить на время снимка:
        # иначе сетка после модификаторов короче исходной, номера вершин сдвигаются и удалялись не те —
        # верх «пополам» выходил решетом (05.12). Скрытое ими выкидываем сами, по исходным номерам.
        hidden, other = {}, []
        for ob in self.meshes:
            hidden[ob] = set()
            for m in ob.modifiers:
                if m.type == "MASK" and m.show_render and m.vertex_group in ob.vertex_groups:
                    gi = ob.vertex_groups[m.vertex_group].index
                    inside = {v.index for v in ob.data.vertices if any(g.group == gi and g.weight > 0 for g in v.groups)}
                    hidden[ob] |= inside if m.invert_vertex_group else {v.index for v in ob.data.vertices} - inside
                    m.show_render = m.show_viewport = False
                    other.append(m)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        inv = root.matrix_world.inverted()
        import bmesh
        bm_all = bmesh.new()
        for ob in self.meshes:
            names = {g.index: g.name for g in ob.vertex_groups}
            keep = {v.index for v in ob.data.vertices if bone_of(v, names) in bones} - hidden[ob]
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
            me.transform(inv @ ob.matrix_world)
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
            bm.to_mesh(me)
            bm.free()
            bm_all = me                      # у моделей Tripo сетка одна
        for m in other:
            m.show_render = m.show_viewport = True
        for c, mods in self.masks.items():
            for m in mods:
                m.show_render = m.show_viewport = c == clip
        me = bm_all
        o = bpy.data.objects.new("_half_" + clip, me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Identity(4)
        mw = arm.matrix_world
        pb = next(b for b in arm.pose.bones if short(b.name) == CUTS[clip][0])
        pivot = inv @ (mw @ pb.head)
        fwd = inv.to_3x3() @ facing(arm)
        fwd.z = 0
        fwd.normalize()
        right = fwd.cross(Vector((0, 0, 1))).normalized()
        top = Matrix.Rotation(.3, 3, right) @ Vector((0, 0, 1))
        sign = 1 if top.dot(fwd) < 0 else -1                    # верх уходит назад, от стрелка спереди
        # мясо на изнанке у среза и рисованный срез туловища снизу
        att = me.attributes.get(WOUND) or me.attributes.new(WOUND, "FLOAT", "POINT")
        for i, v in enumerate(me.vertices):
            att.data[i].value = max(0.0, min(1.0, 1 - (v.co.z - pivot.z) / .25))
        # радиус сечения — до края по направлению «вбок» и «вперёд» (медиана расстояний до оси тела)
        near = sorted((v.co - pivot).xy.length for v in me.vertices if abs(v.co.z - pivot.z) < .06)
        r = near[len(near) * 2 // 5] if near else .15
        lp = lib_piece(STUMP_PIECE.get(CUTS[clip][0], "arm"))
        if lp:
            src, c, n, rad = lp
            cap = src.copy()
            cap.name = "_half_cap_" + clip
            bpy.context.scene.collection.objects.link(cap)
            k = r * .78 / rad                 # по краю видна кожа туловища: иначе срез — блин сам по себе
            cap.parent = o
            cap.matrix_parent_inverse = Matrix.Identity(4)
            cap.matrix_basis = (Matrix.Translation(pivot) @ n.rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4()
                                @ Matrix.Diagonal((k, k, k, 1)) @ Matrix.Translation(-c))
            cap.hide_render = False
        vs = list(me.vertices)
        pts = [v.co.copy() for v in vs[::max(1, len(vs) // 400)]]
        o_fall = (pivot, fwd, right, sign, pts)
        self._fall = getattr(self, "_fall", {})
        self._fall[o.name] = o_fall
        return o

    def keep_only(self, bones_roots):
        """Для кусков: видно только эти кости (с потомками). Возвращает модификаторы — снять потом."""
        bones = descendants(self.arm, bones_roots)
        name = "_piece_" + "_".join(bones_roots)
        mods = self.mask_group(name, bones)
        for m in mods:
            m.invert_vertex_group = False
            m.show_render = m.show_viewport = True
        # мясо на изнанке у края отрыва: «отсечённое» для куска — всё, кроме него самого
        rest = {}
        for ob in self.meshes:
            g = ob.vertex_groups["_cut_" + name]
            keep = {v.index for v in ob.data.vertices if any(x.group == g.index for x in v.groups)}
            other = ob.vertex_groups.get("_rest_" + name) or ob.vertex_groups.new(name="_rest_" + name)
            other.add([i for i in range(len(ob.data.vertices)) if i not in keep], 1.0, "REPLACE")
        self.set_wound(self.wound_near(["_rest_" + name]))
        return mods

    # --- культя: рваный комок мяса и обломок кости на месте среза, едут с соседней костью
    def stump(self, root):
        arm = self.arm
        bone = next((b for b in arm.data.bones if short(b.name) == root), None)
        if bone is None or bone.parent is None:
            return []
        mw = arm.matrix_world
        pb = arm.pose.bones[bone.name]
        joint = mw @ pb.head
        axis = ((mw @ pb.tail) - joint).normalized()
        # толщина тела в месте среза: вершины в тонком слое поперёк кости
        dg = bpy.context.evaluated_depsgraph_get()
        lo, hi = Vector((9e9,) * 3), Vector((-9e9,) * 3)
        dists = []
        # толщина — только по точкам самой конечности/шеи у сустава (кость и её родитель), иначе в срез
        # шеи попадают плечи, и обрубок раздувается на всю грудь
        own = {bone.name, bone.parent.name}
        for ob in self.meshes:
            names = {g.index: g.name for g in ob.vertex_groups}
            ev = ob.evaluated_get(dg)
            m = ev.to_mesh()
            for v in m.vertices:
                w = ev.matrix_world @ v.co
                lo = Vector(map(min, lo, w))
                hi = Vector(map(max, hi, w))
                d = w - joint
                along = d.dot(axis)
                src = ob.data.vertices[v.index] if v.index < len(ob.data.vertices) else None
                if src is None or bone_of(src, names) not in own:
                    continue
                if abs(along) < .04 * (hi.z - lo.z + 1e-6) + .01:
                    dists.append((d - axis * along).length)
            ev.to_mesh_clear()
        tall = max(hi.z - lo.z, .5)
        dists.sort()
        r = dists[len(dists) // 2] if dists else .06 * tall
        r = min(max(r, .02 * tall), .14 * tall)
        piece = place_piece(STUMP_PIECE.get(root, "arm"), arm, bone.parent.name, joint, axis, r * .95,
                            f"_stump_{root}")
        if piece:
            return [piece]
        rnd = random.Random(sum(map(ord, root)))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
        meat = bpy.context.object
        for v in meat.data.vertices:                 # рваный край: бугры и провалы
            v.co *= 1 + rnd.uniform(-.28, .22)
            v.co.z *= .38
        meat.data.materials.append(self.mat("stump_meat", FLESH, .3))
        bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.22, depth=1.0, location=(0, 0, .35))
        knob = bpy.context.object
        for v in knob.data.vertices:                 # обломок: косой скол на конце
            if v.co.z > .8:
                v.co.z += rnd.uniform(-.25, .1) + v.co.x * .6
        knob.data.materials.append(self.mat("stump_bone", (.85, .79, .64), .55))
        rot = Vector((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
        out = []
        for ob in (meat, knob):
            ob.parent = arm
            ob.parent_type = "BONE"
            ob.parent_bone = bone.parent.name
            ob.matrix_world = Matrix.Translation(joint) @ rot @ Matrix.Diagonal((r, r, r, 1))
            ob.hide_render = True
            out.append(ob)
        return out

    def side_cut(self, clip, side):
        """Дыра в боку: вершины туловища (по весам) на одной стороне, между тазом и подмышкой."""
        arm = self.arm
        mw = arm.matrix_world
        bones = {b.name for b in arm.data.bones if short(b.name) in TORSO}
        hips = next(b for b in arm.data.bones if short(b.name) == "Hips")
        sh = next((b for b in arm.data.bones if short(b.name) in ("LeftArm", "RightArm")), None)
        z_lo = (mw @ hips.head_local).z
        z_hi = (mw @ sh.head_local).z if sh else z_lo + .4
        z_lo, z_hi = z_lo + .1 * (z_hi - z_lo), z_hi - .2 * (z_hi - z_lo)   # не задеть пах и плечо
        # свои оси тела: x — поперёк (как у манекена: правый бок −x), y — назад, z — вверх; начало под тазом.
        # У моделей Tripo перёд бывает по +X, у Mixamo по −Y — по миру считать нельзя
        fwd = facing(arm)
        right = fwd.cross(Vector((0, 0, 1)))
        o = mw @ hips.head_local
        basis = Matrix((-right, -fwd, Vector((0, 0, 1)))).transposed().to_4x4()
        basis.translation = (o.x, o.y, 0)
        to_body = basis.inverted()
        dg = bpy.context.evaluated_depsgraph_get()
        half = deep = 0.0
        picked = {}
        for ob in self.meshes:
            names = {g.index: g.name for g in ob.vertex_groups}
            ev = ob.evaluated_get(dg)
            torso = []
            for v in ob.data.vertices:
                if bone_of(v, names) in bones:
                    w = to_body @ (ev.matrix_world @ v.co)
                    if z_lo < w.z < z_hi:
                        torso.append((v.index, w))
                        half, deep = max(half, abs(w.x)), max(deep, abs(w.y))
            picked[ob] = torso
        mods = []
        for ob in self.meshes:
            vg = ob.vertex_groups.new(name="_cut_" + clip)
            idx = [i for i, w in picked[ob] if w.x * side > CUT_AT * half]
            if idx:
                vg.add(idx, 1.0, "REPLACE")
            mod = ob.modifiers.new("_cut_" + clip, "MASK")
            mod.vertex_group, mod.invert_vertex_group = vg.name, True
            mod.show_render = mod.show_viewport = False
            mods.append(mod)
        # рана: тонкий рваный срез по плоскости разреза (сквозь дыру виден фон — силуэт теряет бок)
        # и два коротких обломка рёбер; едут с Spine1
        spine = next(b for b in arm.data.bones if short(b.name) == "Spine1")
        x_cut = side * half * CUT_AT
        zc, zh = (z_lo + z_hi) / 2, (z_hi - z_lo) / 2
        rnd = random.Random(5 + side)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
        meat = bpy.context.object
        for v in meat.data.vertices:
            v.co *= 1 + rnd.uniform(-.18, .12)
            v.co.x *= .18
        meat.data.materials.append(self.wound_mat())
        bpy.ops.object.shade_smooth()
        objs = [meat]
        # сечение по плоскости среза: где на ней тело спереди-назад (у толстяка пуз вперёд — не симметрично)
        near = [w for ws in picked.values() for _, w in ws if abs(w.x - x_cut) < .08 * half + .01]
        y0, y1 = (min(w.y for w in near), max(w.y for w in near)) if near else (-deep * .7, deep * .7)
        yc, depth = (y0 + y1) / 2, (y1 - y0) / 2 * .8        # чуть меньше сечения: срез внутри силуэта
        out_dir = (basis.to_3x3() @ Vector((side, 0, 0))).normalized()
        wound = place_piece("side", arm, spine.name, basis @ Vector((x_cut, yc, zc)), out_dir,
                            min(depth, zh * .9), "_side_" + clip)
        if wound:
            bpy.data.objects.remove(meat, do_unlink=True)
            return mods, [wound]
        mats = [Matrix.Translation((x_cut, yc, zc)) @ Matrix.Diagonal((half * .5, depth, zh * .9, 1))]
        for k in range(2):                          # рёбра: короче и тоньше, торчат чуть наружу и вверх
            bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=.5, radius2=.15, depth=1.0)
            rib = bpy.context.object
            rib.data.materials.append(self.mat("stump_bone", (.78, .7, .55), .55))
            objs.append(rib)
            z = zc + (k - .5) * zh * .7
            tilt = Matrix.Rotation(side * 1.5708, 4, "Y") @ Matrix.Rotation(side * rnd.uniform(-.5, -.2), 4, "X")
            ln = half * rnd.uniform(.28, .38)
            mats.append(Matrix.Translation((x_cut + side * ln * .45, yc + rnd.uniform(-.4, .4) * depth, z))
                        @ tilt @ Matrix.Diagonal((half * .07, half * .07, ln, 1)))
        for ob, m in zip(objs, mats):
            ob.parent = arm
            ob.parent_type = "BONE"
            ob.parent_bone = spine.name
            ob.matrix_world = basis @ m
            ob.hide_render = True
        return mods, objs

    def wound_mat(self):
        """Мясо раны: тёмное, неровное, матовое (ровный красный глянец читается как пластик)."""
        m = bpy.data.materials.get("wound_meat")
        if m:
            return m
        m = bpy.data.materials.new("wound_meat")
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = .6
        noise = node(nt, "ShaderNodeTexNoise", Scale=40.0, Detail=6.0)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (.12, .012, .01, 1)
        ramp.color_ramp.elements[1].color = (.36, .06, .045, 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
        return m

    def mat(self, name, rgb, rough):
        m = bpy.data.materials.get(name)
        if m:
            return m
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        return m

    # --- остаток: кучка пепла или лужа
    def prop(self, kind, rgb):
        if kind in self.props:
            return self.props[kind]
        if kind == "pile":
            bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=.32, depth=.14, location=(0, 0, .07))
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.55, depth=.012, location=(0, 0, .006))
        ob = bpy.context.object
        ob.name = "_" + kind
        m = bpy.data.materials.new(ob.name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = .95 if kind == "pile" else .15
        if kind == "puddle":
            bsdf.inputs["Emission Color"].default_value = (.25, .9, .2, 1)
            bsdf.inputs["Emission Strength"].default_value = .6
        ob.data.materials.append(m)
        ob.parent = self.root
        self.props[kind] = ob
        return ob

    # Огонь (die_fire): плоские карточки к камере на костях; шум течёт вверх, жёлтый → оранжевый → красный,
    # к концу пламя стихает и переходит в дым. Размеры — в долях роста (Tripo нормирует рост).
    FLAME_BONES = (("Hips", .9, 1.0), ("Spine1", 1.0, 1.15), ("Spine2", .9, 1.0), ("Head", .6, .8),
                   ("LeftArm", .55, .7), ("RightArm", .55, .7), ("LeftForeArm", .45, .6),
                   ("RightForeArm", .45, .6), ("LeftUpLeg", .55, .7), ("RightUpLeg", .55, .7),
                   ("LeftLeg", .4, .5), ("RightLeg", .4, .5))

    def flame_material(self):
        m = bpy.data.materials.new("_flame")
        m.use_nodes = True
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        N.clear()
        out = N.new("ShaderNodeOutputMaterial")
        uv = N.new("ShaderNodeTexCoord")
        info = N.new("ShaderNodeObjectInfo")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(uv.outputs["UV"], sep.inputs[0])
        time = N.new("ShaderNodeValue"); time.name = "time"
        power = N.new("ShaderNodeValue"); power.name = "power"
        smoke = N.new("ShaderNodeValue"); smoke.name = "smoke"
        # шум бежит вверх: v - время; у каждой карточки свой (random в W)
        vy = N.new("ShaderNodeMath"); vy.operation = "SUBTRACT"
        L.new(sep.outputs["Y"], vy.inputs[0]); L.new(time.outputs[0], vy.inputs[1])
        comb = N.new("ShaderNodeCombineXYZ")
        sx = N.new("ShaderNodeMath"); sx.operation = "MULTIPLY"; sx.inputs[1].default_value = .7
        L.new(sep.outputs["X"], sx.inputs[0])
        L.new(sx.outputs[0], comb.inputs["X"]); L.new(vy.outputs[0], comb.inputs["Y"])
        w = N.new("ShaderNodeMath"); w.operation = "MULTIPLY_ADD"
        w.inputs[1].default_value = 20
        L.new(info.outputs["Random"], w.inputs[0]); L.new(time.outputs[0], w.inputs[2])
        noise = N.new("ShaderNodeTexNoise"); noise.noise_dimensions = "4D"
        noise.inputs["Scale"].default_value = 3.2
        noise.inputs["Detail"].default_value = 5
        noise.inputs["Roughness"].default_value = .6
        L.new(comb.outputs[0], noise.inputs["Vector"]); L.new(w.outputs[0], noise.inputs["W"])
        # язык пламени: внизу и по центру гуще, вверх и к краям тает
        cx = N.new("ShaderNodeMath"); cx.operation = "SUBTRACT"; cx.inputs[1].default_value = .5
        L.new(sep.outputs["X"], cx.inputs[0])
        ax = N.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; L.new(cx.outputs[0], ax.inputs[0])
        side = N.new("ShaderNodeMath"); side.operation = "MULTIPLY_ADD"
        side.inputs[1].default_value = -2.0; side.inputs[2].default_value = 1.0
        L.new(ax.outputs[0], side.inputs[0])
        up = N.new("ShaderNodeMath"); up.operation = "SUBTRACT"; up.inputs[0].default_value = 1.0
        L.new(sep.outputs["Y"], up.inputs[1])
        shape0 = N.new("ShaderNodeMath"); shape0.operation = "MULTIPLY"
        L.new(side.outputs[0], shape0.inputs[0]); L.new(up.outputs[0], shape0.inputs[1])
        low = N.new("ShaderNodeMath"); low.operation = "MULTIPLY"; low.use_clamp = True   # мягкий низ карточки
        low.inputs[1].default_value = 7.0
        L.new(sep.outputs["Y"], low.inputs[0])
        shape = N.new("ShaderNodeMath"); shape.operation = "MULTIPLY"
        L.new(shape0.outputs[0], shape.inputs[0]); L.new(low.outputs[0], shape.inputs[1])
        heat = N.new("ShaderNodeMath"); heat.operation = "MULTIPLY_ADD"
        heat.inputs[2].default_value = -.14
        L.new(noise.outputs["Fac"], heat.inputs[0]); L.new(shape.outputs[0], heat.inputs[1])
        hp = N.new("ShaderNodeMath"); hp.operation = "MULTIPLY"; hp.use_clamp = True
        L.new(heat.outputs[0], hp.inputs[0]); L.new(power.outputs[0], hp.inputs[1])
        ramp = N.new("ShaderNodeValToRGB")
        el = ramp.color_ramp.elements
        el[0].position, el[0].color = 0.0, (.25, .02, 0, 1)
        el[1].position, el[1].color = .55, (1.0, .85, .35, 1)
        mid = el.new(.22); mid.color = (1.0, .32, .03, 1)
        L.new(hp.outputs[0], ramp.inputs[0])
        em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 3.0
        L.new(ramp.outputs[0], em.inputs["Color"])
        # дым: серый, тот же шум, сильнее к концу (smoke), вместо пламени
        smk = N.new("ShaderNodeBsdfDiffuse"); smk.inputs["Color"].default_value = (.08, .075, .07, 1)
        mixc = N.new("ShaderNodeMixShader")
        L.new(smoke.outputs[0], mixc.inputs[0]); L.new(em.outputs[0], mixc.inputs[1]); L.new(smk.outputs[0], mixc.inputs[2])
        a_f = N.new("ShaderNodeMath"); a_f.operation = "MULTIPLY"; a_f.use_clamp = True
        a_f.inputs[1].default_value = 2.8
        L.new(hp.outputs[0], a_f.inputs[0])
        a_s = N.new("ShaderNodeMath"); a_s.operation = "MULTIPLY"; a_s.use_clamp = True
        L.new(heat.outputs[0], a_s.inputs[0]); L.new(smoke.outputs[0], a_s.inputs[1])
        alpha = N.new("ShaderNodeMath"); alpha.operation = "MAXIMUM"
        L.new(a_f.outputs[0], alpha.inputs[0]); L.new(a_s.outputs[0], alpha.inputs[1])
        clear = N.new("ShaderNodeBsdfTransparent")
        mix = N.new("ShaderNodeMixShader")
        L.new(alpha.outputs[0], mix.inputs[0]); L.new(clear.outputs[0], mix.inputs[1]); L.new(mixc.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
        return m, {"time": time.outputs[0], "power": power.outputs[0], "smoke": smoke.outputs[0]}

    def flame_cards(self):
        arm = self.arm
        cam = bpy.context.scene.camera
        if cam is None:
            return [], None
        mat, vals = self.flame_material()
        hs = self.height_rest() / 1.75
        toward = (cam.matrix_world.to_quaternion() @ Vector((0, 0, 1))).normalized()   # от сцены к камере
        cards = []
        for bone_name, w, h in self.FLAME_BONES:
            pb = next((b for b in arm.pose.bones if short(b.name) == bone_name), None)
            if pb is None:
                continue
            for k in range(2):                       # два языка на кость — гуще и не повторяется
                bpy.ops.mesh.primitive_plane_add(size=1)
                ob = bpy.context.object
                ob.name = f"_flame_{bone_name}_{k}"
                me = ob.data                           # низ карточки — у кости, пламя растёт вверх
                for v in me.vertices:
                    v.co.x *= w * .8 * hs
                    v.co.y = (v.co.y + .5) * h * 1.0 * hs
                me.materials.append(mat)
                # не дочерний кости, а «за ней следом» + постоянный сдвиг к камере на толщину тела: камера
                # неподвижна (крутится root), а карточка внутри тела им загораживалась — огня не было видно
                follow = ob.constraints.new("COPY_LOCATION")
                follow.target, follow.subtarget, follow.head_tail = arm, pb.name, .5
                follow.use_offset = True
                ob.location = toward * .32 * hs + Vector(((k - .5) * .1 * hs, 0, -.06 * hs))
                c = ob.constraints.new("TRACK_TO")      # всегда лицом к камере, «верх» — вверх по миру
                c.target, c.track_axis, c.up_axis = cam, "TRACK_Z", "UP_Y"
                ob.hide_render = True
                cards.append(ob)
        return cards, vals

    def height_rest(self):
        vs = [ob.matrix_world @ v.co for ob in self.meshes for v in ob.data.vertices]
        return max(v.z for v in vs) - min(v.z for v in vs)

    def begin(self, clip, height):
        """Включить увечье/эффект клипа. Возвращает fx(t) (t 0…1 по клипу) или None."""
        self.set_wound(self.wounds.get(clip))
        for c, mods in self.masks.items():
            for mod in mods:
                mod.show_render = mod.show_viewport = c == clip
        for p in self.props.values():
            p.hide_render = True
        for o in self.flames:
            o.hide_render = clip != "die_fire"
        for c, objs in self.stumps.items():
            for o in objs:
                o.hide_render = c != clip
        for v in self.values:
            v["char"].default_value = v["glow"].default_value = 0
            v["cut"].default_value = 99.0
        self.root.scale = (1, 1, 1)
        timed = self.timed.get(clip, [])
        for c, cuts in self.timed.items():
            for _, mods, stumps in cuts:
                for m in mods:
                    m.show_render = m.show_viewport = False
                for o in stumps:
                    o.hide_render = True

        def cut(t):
            for at, mods, stumps in timed:
                for m in mods:
                    m.show_render = m.show_viewport = t >= at
                for o in stumps:
                    o.hide_render = t < at
        for o in self.halves.values():
            for x in (o, *o.children):
                x.hide_render = True
        if clip in HALF_FALL:
            return self.half_fall(clip)
        if clip not in FX:
            return cut if timed else None
        glow_rgb, char_rgb, rest = FX[clip]
        for v in self.values:
            v["glow_rgb"].default_value = (*glow_rgb, 1)
            v["char_rgb"].default_value = (*char_rgb, 1)
        left = self.prop(rest, (.16, .15, .14) if rest == "pile" else char_rgb) if rest else None

        def ramp(t, a, b):
            return max(0.0, min(1.0, (t - a) / (b - a)))

        def fx(t):
            cut(t)
            if clip == "die_fire":
                char, glow = ramp(t, .05, .9) * .85, .12 * ramp(t, 0, .1) * (1 - ramp(t, .6, 1))
                if self.flame_vals:
                    self.flame_vals["time"].default_value = t * 2.6
                    self.flame_vals["power"].default_value = ramp(t, 0, .12) * (1 - .85 * ramp(t, .7, 1))
                    self.flame_vals["smoke"].default_value = ramp(t, .6, 1) * .8
            else:
                glow = .5 * ramp(t, 0, .15) * (1 - ramp(t, .45, .8))
                char = ramp(t, .2, .55)
            for v in self.values:
                v["char"].default_value, v["glow"].default_value = char, glow
            if clip == "die_laser":
                # осыпается сверху вниз; мир — ступни в 0, рост height м
                z = height * (1.15 - 1.3 * ramp(t, .45, 1.0))
                for v in self.values:
                    v["cut"].default_value = z
            if clip == "die_plasma":
                k = ramp(t, .3, .95)
                self.root.scale = (1 + .35 * k, 1 + .35 * k, max(.03, 1 - .97 * k))
            if left:
                g = ramp(t, .5, 1.0) if clip == "die_laser" else ramp(t, .35, 1.0)
                left.hide_render = g <= 0
                if clip == "die_plasma":
                    # лужа задана в метрах человека 1.75 м, а Tripo нормирует рост (Мо ≈ 1 ед.): без поправки
                    # она вдвое шире и вылезала за клетку квадратом; root.scale (растекание) её тоже раздувает
                    g *= height / 1.75 / self.root.scale.x
                left.scale = (max(.01, g),) * 2 + ((max(.01, g),) if clip == "die_laser" else (1,))
        return fx
