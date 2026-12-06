"""Рендер 3D-персонажа в кадры для игры: 8 направлений, клетка 179 px, ступни в (89, 141).

Запуск (внутри Blender):
  blender -b -P tools/sprite3d/render.py -- --model hero.glb --out frames/ --height 130 \
      --clip idle:20:loop --clip walk:32:loop --clip attack_melee:16 [--anim attack_melee=slash.glb]

--clip имя:кадров[:loop]  — что рендерить; действие ищется по имени (или через --map имя=действие)
--anim имя=файл.glb[:клип[@с-по]] — движение из другого GLB, перенесённое на этот скелет (retarget.py);
                   @0.4-1.7 — взять только кусок (секунды): у Tripo в клипе бывает несколько повторов
--height px               — рост фигуры в пикселях (как поле "height" в data/city_art)
--dirs s,se               — только часть направлений (для пробы)
--gore                    — die_head/arm/half без отрубленного, лазер/плазма/огонь (gore3d.py)
--prop pistol.glb         — оружие в правой кисти в боевых клипах (idle_armed — это --clip idle_armed:20:loop
                            --map idle_armed=idle). Ориентация — по направлению кисти, а «верх» оружия —
                            к небу (или вперёд, если рука висит): не зависит от осей костей чужого скелета.
Камера ортографическая, наклон 30° — как у изометрических клеток 2:1. Направления — по углу
на экране, тем же правилом, что CreatureAnimator.face: индекс = round(atan2(dx, dy)·4/π).
"""
import argparse
import math
import json
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retarget import retarget  # noqa: E402

CELL, FOOT = 179, (89, 141)
DIRECTIONS = ("down", "se", "right", "ne", "up", "nw", "left", "sw")
ELEV = math.radians(30)
SAMPLES = 8
SS = 2  # рендер с запасом, потом уменьшение — мягкий край как у рисованных спрайтов


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--height", type=float, default=130)
    p.add_argument("--clip", action="append", default=[])
    p.add_argument("--anim", action="append", default=[])
    p.add_argument("--map", action="append", default=[])
    p.add_argument("--dirs", default=",".join(DIRECTIONS))
    p.add_argument("--forward", default="auto",
                   help="куда смотрит модель в покое (Blender): -Y/+Y/+X/-X или auto — по носкам скелета")
    p.add_argument("--engine", default="auto")
    p.add_argument("--still", action="store_true", help="только позы покоя, без клипов")
    p.add_argument("--fps", type=float, default=0,
                   help="кадров в секунду игры: клип с числом кадров auto — по настоящей длине движения; "
                        "пишется в meta (движок крутит набор с этой частотой)")
    p.add_argument("--style", default="", help="походка по телосложению (style.py): old, woman, child — "
                                                    "переделывает ходьбу, бег и стойку")
    p.add_argument("--gore", action="store_true", help="увечья и особые смерти (gore3d.py)")
    p.add_argument("--prop", help="оружие .glb (рукоять в 0, ствол −Y, верх +Z) — в правую кисть")
    p.add_argument("--prop-clips", default="*_armed,attack*,hit*,dodge,miss",
                   help="в каких клипах оружие в руке (шаблоны через запятую); в смертях — улетает куском")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def import_glb(path):
    """GLB/GLTF, а также FBX (движения Mixamo: «FBX Binary, Without Skin»)."""
    before = set(bpy.data.objects)
    if str(path).lower().endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=os.path.abspath(path), automatic_bone_orientation=False)
    else:
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    return [o for o in bpy.data.objects if o not in before]


def armature_of(objs):
    return next((o for o in objs if o.type == "ARMATURE"), None)


def actions_from(path, target, wanted, clip=None):
    """Движение из GLB-донора, перенесённое на скелет target (retarget.py); донор удаляется."""
    before = set(bpy.data.actions)
    objs = import_glb(path)
    new = [a for a in bpy.data.actions if a not in before]
    donor = armature_of(objs)
    out = []
    want = clip or wanted
    pick = next((x for x in new if x.name == want), None) or \
        next((x for x in new if want.lower() in x.name.lower()), None) or (new[0] if len(new) == 1 else None)
    if new and pick is None:
        raise SystemExit(f"{path}: нет клипа {want!r}, есть: {[x.name for x in new]}")
    if donor and target and pick:
        out.append(retarget(donor, pick, target, wanted))
    elif pick:
        pick.name = wanted
        out.append(pick)
        new.remove(pick)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for a in new:
        bpy.data.actions.remove(a)
    for a in out:
        a.use_fake_user = True
    return out


BLEND = {}   # клип → (клип-стойка, кадров входа, кадров выхода): чужое движение начинается и кончается стойкой


def pose_at(arm, act, fr):
    """Локальная поза всех костей скелета в кадре fr действия act."""
    set_action(arm, act)
    bpy.context.scene.frame_set(int(fr), subframe=fr - int(fr))
    return {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in arm.pose.bones}


def blend_pose(arm, act, fr, f0, f1, spec, mapping):
    """Поза кадра fr со смешиванием: в начале от стойки к движению, в конце обратно (вес — плавная ступень).
    Стойка берётся в первом кадре своего клипа — с него же начинается стойка в игре."""
    target, n_in, n_out = spec
    w = 0.0
    if n_in and fr < f0 + n_in:
        w = 1 - (fr - f0) / n_in
    if n_out and fr > f1 - n_out:
        w = (fr - (f1 - n_out)) / n_out
    w = w * w * (3 - 2 * w)
    if w <= 0:
        return False
    still = find_action(target, mapping)
    b = pose_at(arm, still, still.frame_range[0])
    a = pose_at(arm, act, fr)
    set_action(arm, None)
    for pb in arm.pose.bones:
        (la, qa), (lb, qb) = a[pb.name], b[pb.name]
        pb.rotation_mode = "QUATERNION"
        pb.location = la.lerp(lb, w)
        pb.rotation_quaternion = qa.slerp(qb, w)
    bpy.context.view_layer.update()
    return True


def set_action(arm, act):
    """Действие на скелет; сперва вся поза — в покой. Кости, которых в действии нет, иначе держат прошлый
    клип: у скелета Tripo есть кость Root (поворот вокруг вертикали до 25° в ударе), а перенесённые с
    манекена движения её не ключуют — выстрел, попадания и смерти Мо наследовали поворот удара (05.12)."""
    for pb in arm.pose.bones:
        pb.location, pb.rotation_quaternion, pb.rotation_euler = (0, 0, 0), (1, 0, 0, 0), (0, 0, 0)
        pb.scale = (1, 1, 1)
    ad = arm.animation_data or arm.animation_data_create()
    for t in list(ad.nla_tracks):
        ad.nla_tracks.remove(t)
    ad.action = act
    if hasattr(ad, "action_slot") and act is not None and ad.action_slot is None and act.slots:
        ad.action_slot = act.slots[0]


def find_action(name, mapping):
    want = mapping.get(name, name)
    exact = [a for a in bpy.data.actions if a.name == want]
    if exact:
        return exact[0]
    loose = [a for a in bpy.data.actions if want.lower() in a.name.lower()]
    if not loose:
        raise SystemExit(f"нет действия для клипа {name!r} (искал {want!r}); есть: "
                         + ", ".join(a.name for a in bpy.data.actions))
    return sorted(loose, key=lambda a: len(a.name))[0]


def setup_scene(engine):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x = sc.render.resolution_y = CELL * SS
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    if engine == "auto":
        engine = next((e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines), "CYCLES")
    sc.render.engine = engine
    if engine.startswith("BLENDER_EEVEE"):
        sc.eevee.taa_render_samples = SAMPLES  # клетка маленькая, сглаживание и так даёт уменьшение ×2
    if engine == "CYCLES":
        sc.cycles.samples = 24
        sc.cycles.device = "CPU"
        sc.cycles.use_denoising = True
    # Свет «двора»: тёплое солнце сверху-слева, мягкий голубоватый заполняющий и рассеянный фон.
    world = sc.world or bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (.62, .58, .52, 1)
    bg.inputs["Strength"].default_value = .55
    key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "SUN"))
    key.data.energy, key.data.color, key.data.angle = 2.2, (1, .93, .80), math.radians(12)
    key.rotation_euler = (math.radians(50), 0, math.radians(-35))
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    fill.data.energy, fill.data.color = .6, (.80, .86, 1)
    fill.rotation_euler = (math.radians(65), 0, math.radians(150))
    for o in (key, fill):
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    d = 20
    cam.location = (0, -d * math.cos(ELEV), d * math.sin(ELEV))
    cam.rotation_euler = (math.pi / 2 - ELEV, 0, 0)
    cam.data.clip_end = 100
    return sc, cam


def rest_bounds(meshes):
    # По вершинам после скелета (bound_box бывает в чужих координатах у скинованной сетки).
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        ev = o.evaluated_get(dg)
        m = ev.to_mesh()
        pts += [ev.matrix_world @ v.co for v in m.vertices]
        ev.to_mesh_clear()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def detect_forward(arm):
    """Перёд модели по скелету покоя: от пятки (Foot) к носку (ToeBase), до ближайшей оси.
    У Tripo и у Mixamo ось бывает разной, руками не угадываем."""
    mw = arm.matrix_world
    v = Vector((0, 0, 0))
    for side in ("Left", "Right"):
        foot = next((b for b in arm.data.bones if b.name.split(":")[-1] == side + "Foot"), None)
        toe = next((b for b in arm.data.bones if b.name.split(":")[-1] == side + "ToeBase"), None)
        if foot and toe:
            v += mw @ toe.head_local - mw @ foot.head_local
    if v.length < 1e-6:
        return "-Y"
    if abs(v.x) > abs(v.y):
        return "+X" if v.x > 0 else "-X"
    return "+Y" if v.y > 0 else "-Y"


def yaw_for(i, forward):
    # Экранный вектор направления i: (sin, cos) с осью y вниз. Камера смотрит вдоль +Y,
    # поэтому мировой X идёт на экране вправо, а мировой −Y — вниз с множителем sin(наклона).
    sx, sy = math.sin(i * math.pi / 4), math.cos(i * math.pi / 4)
    fx, fy = sx, -sy / math.sin(ELEV)
    target = math.atan2(fy, fx)
    rest = {"-Y": -math.pi / 2, "+Y": math.pi / 2, "+X": 0, "-X": math.pi}[forward]
    return target - rest


# Мир игры: клетка 48 px; её ребро на экране — половина ромба 128×64, т.е. диагональ клетки = 128 экранных px.
# Значит, 1 м по земле = 48 · ppm / (128/√2) игровых пикселей.
WORLD_PX_PER_SCREEN = 48 / (128 / math.sqrt(2))
FOOT_BONES = ("LeftFoot", "RightFoot")


def stride_m(arm, act, root, forward, samples=96):
    """Сколько метров проходит тело за цикл шага: опорная (нижняя) ступня едет назад со скоростью ходьбы."""
    feet = [pb for pb in arm.pose.bones if pb.name.split(":")[-1] in FOOT_BONES]
    if len(feet) != 2:
        return None
    set_action(arm, act)
    root.rotation_euler = (0, 0, 0)
    sc = bpy.context.scene
    f0, f1 = act.frame_range
    fwd = {"-Y": Vector((0, -1, 0)), "+Y": Vector((0, 1, 0)), "+X": Vector((1, 0, 0)),
           "-X": Vector((-1, 0, 0))}[forward]
    prev, total = None, 0.0
    for j in range(samples + 1):
        fr = f0 + (f1 - f0) * j / samples
        sc.frame_set(int(fr), subframe=fr - int(fr))
        pos = [arm.matrix_world @ pb.head for pb in feet]
        low = min(range(2), key=lambda k: pos[k].z)
        if prev and prev[0] == low:
            back = -(pos[low] - prev[1]).dot(fwd)
            if back > 0:
                total += back
        prev = (low, pos[low])
    return total or None


def drift(arm, root, f0, f1, samples=24):
    """Средний сдвиг таза по земле за цикл шага (в системе root). У бега Tripo таз уезжает вперёд на
    полметра — Мо вылезал за клетку; вычитаем, и тело стоит над точкой ступней, как в покое (05.12)."""
    hips = next((b for b in arm.data.bones if b.name.split(":")[-1] == "Hips"), None)
    if hips is None:
        return Vector((0, 0, 0))
    root.rotation_euler = (0, 0, 0)
    sc = bpy.context.scene
    rest = arm.matrix_world @ hips.head_local
    acc = Vector((0, 0, 0))
    for j in range(samples):
        fr = f0 + (f1 - f0) * j / samples
        sc.frame_set(int(fr), subframe=fr - int(fr))
        acc += arm.matrix_world @ arm.pose.bones[hips.name].head - rest
    acc /= samples
    acc.z = 0
    print("сдвиг таза", [round(v, 3) for v in acc], "м")
    return acc


def load_model(path):
    objs = import_glb(path)
    arm = armature_of(objs)
    # Импортёр glTF кладёт в сцену «форму кости» (шар) — служебная, в кадр и в замер не идёт.
    shapes = {pb.custom_shape for pb in arm.pose.bones if pb.custom_shape} if arm else set()
    for o in list(objs):
        # служебные фигуры (шар, кубик у Черепана 06.12): простая сетка без скелета — не персонаж
        if o in shapes or (o.type == "MESH" and arm and not o.modifiers and len(o.data.vertices) < 200
                           and not any(m.type == "ARMATURE" for m in o.modifiers)):
            bpy.data.objects.remove(o, do_unlink=True)
            objs.remove(o)
    meshes = [o for o in objs if o.type == "MESH"]
    hp = os.path.join(os.path.dirname(os.path.abspath(path)), "hand_prop.json")
    held = json.load(open(hp)) if os.path.exists(hp) else {}
    if arm:
        for m in meshes:
            mine = held.get("mesh") == m.name
            unglue_hands(m, set(held["verts"]) if mine else set())
            fist_keys(m, arm)
    return objs, arm, meshes


# кисть сжата, если движение — удар кулаком (у скелета Tripo нет пальцев — 06.12); пощёчина и толчок — ладонью
FIST_MOVES = ("punch", "box")


def fist_keys(ob, arm):
    """Ключ формы "fist": пальцы (дальняя половина кисти по оси кости Hand) стягиваются к костяшкам —
    раскрытая ладонь становится кулаком. Скелет Tripo без пальцев, а бить ладонью — пощёчина (автор, 06.12)."""
    groups = {g.index: g.name.split(":")[-1] for g in ob.vertex_groups}
    to_mesh = ob.matrix_world.inverted() @ arm.matrix_world
    moves = {}
    for side in ("Left", "Right"):
        gi = next((i for i, n in groups.items() if n == side + "Hand"), None)
        bone = next((b for b in arm.data.bones if b.name.split(":")[-1] == side + "Hand"), None)
        if gi is None or bone is None:
            continue
        wrist = to_mesh @ bone.head_local
        axis = ((to_mesh @ bone.tail_local) - wrist).normalized()
        verts = [v for v in ob.data.vertices
                 if sum(g.weight for g in v.groups if g.group == gi) > .5]
        if not verts:
            continue
        proj = {v.index: (v.co - wrist).dot(axis) for v in verts}
        reach = max(proj.values())
        knuckle = wrist + axis * reach * .5
        for v in verts:
            if proj[v.index] > reach * .42:
                k = (proj[v.index] - reach * .42) / (reach * .58)          # кончики — сильнее
                moves[v.index] = knuckle + (v.co - knuckle) * (1 - .7 * min(1, k + .3))
    if not moves:
        return
    if not ob.data.shape_keys:
        ob.shape_key_add(name="Basis", from_mix=False)
    key = ob.shape_key_add(name="fist", from_mix=False)
    for i, co in moves.items():
        key.data[i].co = co
    key.value = 0
    print("fist:", len(moves), "точек")


def set_fist(meshes, on):
    for m in meshes:
        kb = m.data.shape_keys.key_blocks.get("fist") if m.data.shape_keys else None
        if kb:
            kb.value = 1.0 if on else 0.0


HAND_BONES = ("ForeArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Pinky")
BODY_BONES = ("Hips", "Spine", "UpLeg", "Leg", "Foot")


def unglue_hands(ob, prop=frozenset()):
    """Кисть, нарисованная прижатой к телу (рука на сумке, у бедра), у Tripo срастается с ним: точки делят вес
    между кистью и тазом/бедром, и при замахе кусок сумки тянется за рукой (пощёчина Марты, 06.12).
    Такую точку отдаём целиком стороне с бо́льшим весом; перемычку между сторонами прячем маской.
    Плечо и локоть (Arm, Shoulder) не трогаем — там смешение весов правильное."""
    groups = {g.index: g.name.split(":")[-1] for g in ob.vertex_groups}
    hand = {i for i, n in groups.items() if n.replace("Left", "").replace("Right", "").startswith(HAND_BONES)}
    body = {i for i, n in groups.items() if n.replace("Left", "").replace("Right", "").startswith(BODY_BONES)
            and not n.replace("Left", "").replace("Right", "").startswith(HAND_BONES)}
    if not hand or not body:
        return 0
    side = {}
    for v in ob.data.vertices:
        wh = sum(g.weight for g in v.groups if g.group in hand)
        wb = sum(g.weight for g in v.groups if g.group in body)
        if wh > .02 and wb > .02:
            # к кисти — точки предмета в руке (hand_prop.json) и явная кисть; спорная ткань остаётся на теле:
            # иначе лоскут фартука Мо волочился за сковородкой (06.12)
            to_hand = v.index in prop or wh >= max(wb, .75 * (wh + wb)) if prop else wh >= wb
            drop = body if to_hand else hand
            for g in v.groups:
                if g.group in drop:
                    ob.vertex_groups[g.group].remove([v.index])
            side[v.index] = "h" if to_hand else "b"
        elif wh > .5:
            side[v.index] = "h"
        elif wb > .5:
            side[v.index] = "b"
    seam = set()
    for e in ob.data.edges:
        a, b = e.vertices
        if side.get(a) and side.get(b) and side[a] != side[b]:
            seam.add(a if side[a] == "h" else b)   # прячем край со стороны руки: на одежде дыр не будет
    if seam:
        g = ob.vertex_groups.new(name="_unglue")
        g.add(list(seam), 1.0, "REPLACE")
        m = ob.modifiers.new("unglue", "MASK")
        m.vertex_group, m.invert_vertex_group = g.name, True
        # маска — сразу после скелета: gore3d.snap_half учитывает чужие маски по исходным номерам точек
    print("unglue:", sum(1 for k in side.values()), "точек, шов", len(seam))
    return len(seam)


class Prop:
    """Оружие в правой кисти: ставится каждый кадр по кисти (не через родителя — оси кости у каждого свои)."""
    HUMAN_M = 1.75

    def __init__(self, path, arm, root, tall, clips):
        import fnmatch
        self.match = lambda name: any(fnmatch.fnmatch(name, p) for p in clips.split(",") if p)
        objs = import_glb(path)
        meshes = [o for o in objs if o.type == "MESH"]
        self.ob = bpy.data.objects.new("Prop", None)
        bpy.context.scene.collection.objects.link(self.ob)
        self.ob.parent = root                 # поворот направления крутит и оружие (place — при root без поворота)
        for o in objs:
            if o.parent is None:
                o.parent = self.ob
        self.meshes = meshes
        self.arm, self.root = arm, root
        self.k = tall / self.HUMAN_M          # модель героя может быть не в метрах (Tripo нормирует рост)
        self.hand = next(pb for pb in arm.pose.bones if pb.name.split(":")[-1] == "RightHand")
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.show(False)

    def show(self, on):
        for o in self.meshes:
            o.hide_render = not on

    def place(self):
        from mathutils import Matrix
        m = self.arm.matrix_world @ self.hand.matrix
        grip = m @ Vector((0, self.hand.length * .45, 0))
        barrel = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        up = Vector((0, 0, 1)) - barrel * barrel.z
        if up.length < .35:                    # рука висит — верх оружия вперёд героя
            up = self.root.matrix_world.to_3x3() @ Vector((0, -1, 0))
            up -= barrel * barrel.dot(up)
        up.normalize()
        y = -barrel                             # у модели ствол в −Y
        x = y.cross(up).normalized()
        rot = Matrix((x, y, up)).transposed()
        self.ob.matrix_world = Matrix.LocRotScale(grip, rot, Vector((self.k,) * 3))


def main():
    a = args()
    sc, cam = setup_scene(a.engine)
    objs, arm, meshes = load_model(a.model)
    if a.forward == "auto":
        a.forward = detect_forward(arm)
        print("перёд модели:", a.forward)
    origin = {}                                # клип игры → имя исходного движения (кулак: FIST_MOVES)
    for spec in a.anim:
        name, path = spec.split("=", 1)
        path, _, clip = path.partition(":")   # донор.glb[:клип] — если в файле несколько движений
        origin[name] = clip.split("@")[0] or name
        clip, _, span = clip.partition("@")    # клип@0.4-1.7 — только этот кусок (секунды от начала)
        span, _, target = span.partition(">")   # …~0.25,0.6>idle_armed — вход из стойки и возврат в неё
        span, _, blend = span.partition("~")
        acts = actions_from(path, arm, name, clip or None)
        import style
        only = style.STYLES.get(a.style, {}).get("only", ("walk", "run", "idle"))
        if a.style and acts and arm and name.split("_")[0] in only:
            acts = [style.apply(arm, acts[0], a.style, loop=not name.startswith("idle"))]   # стойку не растягивать: у неё кусок @0-3.5 в секундах
        if (span or target) and acts:          # клип@~0.2,0>стойка — весь клип, только вход из стойки
            b_in, b_out = (float(v) for v in blend.split(",")) if blend else (0, 0)
            act = acts[0]
            if span:
                a0, a1 = (float(v) for v in span.split("-"))
                f0 = act.frame_range[0]
                act.use_frame_range = True
                act.frame_start, act.frame_end = f0 + a0 * sc.render.fps, f0 + (a1 + b_out) * sc.render.fps
            if target:
                BLEND[name] = (target, b_in * sc.render.fps, b_out * sc.render.fps)
    mapping = dict(m.split("=", 1) for m in a.map)
    # Пивот: всё под общий пустой объект, ступни в начало координат по позе покоя.
    root = bpy.data.objects.new("Pivot", None)
    sc.collection.objects.link(root)
    tops = [o for o in objs if o.parent is None]
    if arm:
        set_action(arm, None)
        for pb in arm.pose.bones:
            pb.location, pb.rotation_quaternion, pb.rotation_euler = (0, 0, 0), (1, 0, 0, 0), (0, 0, 0)
            pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    lo, hi = rest_bounds(meshes)
    for o in tops:
        o.parent = root
        o.location -= Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    tall = hi.z - lo.z
    ppm = a.height / (tall * math.cos(ELEV))  # пикселей на метр по вертикали экрана
    cam.data.ortho_scale = CELL / ppm
    cam.data.shift_x = (CELL / 2 - FOOT[0] - .5) / CELL * -1
    cam.data.shift_y = (FOOT[1] + .5 - CELL / 2) / CELL
    clips = []
    for spec in a.clip:
        parts = spec.split(":")
        count, _, fps = parts[1].partition("@")      # auto@12 — свой темп у клипа (дыхание реже, смерть чаще)
        clips.append((parts[0], count, len(parts) > 2 and parts[2] == "loop", float(fps) if fps else None))
    if a.still or not clips:
        clips = [("still", 1, False, None)]
    dirs = [d for d in a.dirs.split(",") if d]
    gore = None
    if a.gore and arm:
        from gore3d import Gore
        gore = Gore(meshes, arm, root)
    prop = Prop(a.prop, arm, root, tall, a.prop_clips) if a.prop and arm else None
    hp_path = os.path.join(os.path.dirname(os.path.abspath(a.model)), "hand_prop.json")
    hand_prop = None
    if arm and os.path.exists(hp_path):      # вплавленный в руку предмет: в бою — на поясе (hand_prop.py)
        from hand_prop import HandProp
        hand_prop = HandProp(hp_path, meshes, arm)
    meta = {"ppm": ppm, "stride": {}}
    if a.fps:
        meta["fps"] = {}           # частота кадров по клипам: движок крутит каждый со своей
    if prop:
        meta["weapon"] = prop.name
    arm_home = arm.location.copy() if arm else None
    for name, count, loop, clip_fps in clips:
        if loop and name in ("walk", "run") and arm:
            m = stride_m(arm, find_action(name, mapping), root, a.forward)
            if m:
                meta["stride"][name] = round(m * ppm * WORLD_PX_PER_SCREEN, 1)
                print("stride", name, round(m, 3), "m ->", meta["stride"][name], "world px/cycle")
        if name != "still" and arm:
            act = find_action(name, mapping)
            set_action(arm, act)
            f0, f1 = act.frame_range
        else:
            f0 = f1 = 0
        if arm is not None:
            arm.location = arm_home
            if loop and name.split("_")[0] in ("walk", "run"):
                arm.location = arm_home - drift(arm, root, f0, f1)
                set_action(arm, act)
        fps = clip_fps or a.fps or 18
        if count == "auto":       # по настоящей длине: петля — без повтора первого кадра, разовое — с последним
            sec = (f1 - f0) / sc.render.fps
            count = max(2, round(sec * fps) + (0 if loop else 1))
        count = int(count)
        if a.fps:
            meta["fps"][name] = fps
        if hand_prop:
            hand_prop.set(name)
        if arm:
            src = origin.get(name, name)
            set_fist(meshes, any(src.startswith(m) for m in FIST_MOVES))
        fx = gore.begin(name, tall) if gore else None
        armed = bool(prop and prop.match(name))
        if prop:
            prop.show(armed)
        # поза, кровь и раны — один раз на кадр, потом снимаем её со всех сторон: поворачивается только root.
        # Оружие ставится при неповёрнутом root и висит на нём (Prop.attach). view_layer.update() между
        # сторонами нельзя: он пересчитывает действие по целому кадру и теряет subframe — поза съезжает.
        folders = {d: os.path.join(a.out, name, d) for d in dirs}
        for folder in folders.values():
            os.makedirs(folder, exist_ok=True)
        for j in range(count):
            t = j / count if loop else (j / max(1, count - 1))
            root.rotation_euler = (0, 0, 0)
            if name in BLEND and arm:
                set_action(arm, act)          # смешивание кадра снимает действие — вернуть
            sc.frame_set(int(f0), subframe=0)
            fr = f0 + (f1 - f0) * t
            sc.frame_set(int(fr), subframe=fr - int(fr))
            if name in BLEND and arm:
                blend_pose(arm, act, fr, f0, f1, BLEND[name], mapping)
            if fx:
                fx(t)
            if armed:
                prop.place()                  # root ещё не повёрнут: мир = система root, оружие висит на root
            for d in dirs:
                root.rotation_euler = (0, 0, yaw_for(DIRECTIONS.index(d), a.forward))
                sc.render.filepath = os.path.join(folders[d], f"{j:03d}.png")
                bpy.ops.render.render(write_still=True)
        print("clip", name, count, "x", len(dirs))
    import json
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "meta.json"), "w") as f:
        json.dump(meta, f)
    print("engine", sc.render.engine, "ppm", round(ppm, 1), "tall_m", round(tall, 3))


if __name__ == "__main__":
    main()
