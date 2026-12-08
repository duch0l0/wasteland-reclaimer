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
import fnmatch
import math
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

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
    p.add_argument("--setup-only", action="store_true", help="только перенести движения в кэш и выйти")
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


CACHE_V = 1        # поднять, если поменялся смысл переноса, а retarget.py/render.py — нет


def _cache_path(path, wanted, clip):
    """Файл кэша переноса: рядом с моделью, ключ — донор, клип и даты модели, донора и кода переноса."""
    model = bpy.context.scene.get("model_path")
    if not model:
        return None
    here = os.path.dirname(os.path.abspath(__file__))
    stamp = [os.path.getmtime(p) for p in (model, path, os.path.join(here, "retarget.py"))]
    import hashlib
    key = hashlib.sha1(repr((CACHE_V, os.path.abspath(path), wanted, clip, stamp)).encode()).hexdigest()[:16]
    return os.path.join(os.path.dirname(os.path.abspath(model)), "_cache", f"{wanted}_{key}.blend")


def actions_from(path, target, wanted, clip=None):
    """Движение из GLB-донора, перенесённое на скелет target (retarget.py); донор удаляется.
    Перенос медленный (Python ставит ключи на каждую кость каждого кадра), поэтому результат кэшируется
    в _cache/ рядом с моделью: другие процессы сборки и повторные сборки берут его оттуда за доли секунды."""
    cache = _cache_path(path, wanted, clip) if target else None
    if cache and os.path.exists(cache):
        with bpy.data.libraries.load(cache) as (src, dst):
            dst.actions = list(src.actions)[:1]     # в файле одно действие
        if dst.actions and dst.actions[0]:
            act = dst.actions[0]
            act.use_fake_user = True
            return [act]
    out = _actions_from(path, target, wanted, clip)
    for act in out:
        act.name = wanted            # донор уже удалён — имя свободно (иначе было бы «idle.001»)
    if cache and out:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        tmp = cache + f".{os.getpid()}.tmp"
        bpy.data.libraries.write(tmp, {out[0]}, fake_user=True)
        os.replace(tmp, cache)       # атомарно: параллельный процесс не прочтёт половину файла
    return out


def _actions_from(path, target, wanted, clip=None):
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


# смерти Mixamo: тело уезжает на полметра и больше (падение с шагом) — вылезало из клетки (07.12);
# таз по земле прибиваем к месту на эту долю (ступни при этом скользят — в падении не видно)
INPLACE = {}
SPEED = {}        # клип → во сколько раз быстрее исходного движения (кусок ^k)
ALIGN = {}        # клип → стойка: развернуть таз клипа как в стойке (align_yaw)
INPLACE_K = .9    # 08.12: при .7 смерть «на спину» (death_back) уезжала за край клетки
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


SETTLE_FROM, SETTLE_TO = .55, .9      # доля клипа смерти: руки и ноги оседают на землю (плавно, к концу — целиком)
LIMBS = (("LeftUpLeg", "LeftLeg"), ("RightUpLeg", "RightLeg"), ("LeftArm", "LeftForeArm"), ("RightArm", "RightForeArm"))
TORSO = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head")


def settle(arm, t, tall):
    """Смерть: висящие над землёй руки и ноги опускаются на пол, как от тяжести (08.12, автор: «последний кадр —
    будто завис, ноги и руки должны падать на землю, а не быть как у манекена»). Плечо/бедро — пока локоть/колено
    не ляжет, затем предплечье/голень — пока кисть/стопа не ляжет. Над туловищем рука ложится на него, не сквозь.
    Поза снимается с действия (как blend_pose) — следующий кадр сам вернёт действие (set_action в цикле)."""
    w = min(1.0, max(0.0, (t - SETTLE_FROM) / (SETTLE_TO - SETTLE_FROM)))
    w = w * w * (3 - 2 * w)
    if w <= 0:
        return False
    bones = {pb.name.split(":")[-1]: pb for pb in arm.pose.bones}
    if all(n in bones for pair in LIMBS for n in pair):
        pairs = [(bones[u], bones[lo]) for u, lo in LIMBS]
        torso_names = [n for n in TORSO if n in bones]
    else:                     # зверь Tripo (beast_anim): лапы <n>_<сторона>_Limb_<i>, хвост, корпус Root/Spine/Head_0
        import re
        chains = {}
        for nm, pb in bones.items():
            m = re.match(r"(\d+_(?:Left|Right))_Limb_(\d+)$", nm) or re.match(r"(Tail)_(\d+)$", nm)
            if m:
                chains.setdefault(m[1], []).append((int(m[2]), pb))
        pairs = []
        for v in chains.values():
            c = [pb for _, pb in sorted(v, key=lambda x: x[0])]
            while len(c[-1].children) == 1:          # безымянное продолжение (кончик хвоста, пальцы)
                c.append(c[-1].children[0])
            pairs += list(zip(c, c[1:]))              # от корня цепочки к кончику: каждое звено — на землю
        torso_names = sorted((n for n in bones if n == "Root" or n.startswith("Spine_") or n == "Head_0"),
                             key=lambda n: (n != "Root", n == "Head_0", n))   # от корня к голове
        if not pairs or not torso_names:
            return False
    pose = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in arm.pose.bones}
    set_action(arm, None)
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location, pb.rotation_quaternion = pose[pb.name]
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    inv = mw.inverted().to_3x3()
    up = Vector((0, 0, 1))
    torso = [mw @ bones[n].head for n in torso_names]
    floor = min(p.z for p in torso)
    lie = max(.03 * tall, floor - .02 * tall)          # линия руки/ноги на земле — чуть ниже оси туловища
    on_body = floor + .09 * tall                        # над туловищем — лечь на него
    hips, head = torso[0], torso[-1]

    def over_torso(p):
        a, b = hips.xy, head.xy
        ab = b - a
        k = 0 if ab.length < 1e-6 else max(0, min(1, (p.xy - a).dot(ab) / ab.length_squared))
        return (p.xy - (a + ab * k)).length < .12 * tall

    def drop(pb, pivot_w, point_w):
        v = point_w - pivot_w
        if v.length < 1e-6:
            return
        target = on_body if over_torso(point_w) else lie
        if point_w.z <= target:
            return
        alpha = math.asin(max(-1, min(1, v.z / v.length)))
        beta = math.asin(max(-1, min(1, (target - pivot_w.z) / v.length)))
        theta = (alpha - beta) * w
        axis = up.cross(v)
        if theta <= 0 or axis.length < 1e-6:
            return
        axis_a = (inv @ axis.normalized()).normalized()
        h = pb.head.copy()
        rot = Matrix.Translation(h) @ Matrix.Rotation(theta, 4, axis_a) @ Matrix.Translation(-h)
        pb.matrix = rot @ pb.matrix
        bpy.context.view_layer.update()

    for u, lo in pairs:
        drop(u, mw @ u.head, mw @ lo.head)               # бедро/плечо: колено/локоть — на землю
        drop(lo, mw @ lo.head, mw @ lo.tail)             # голень/предплечье: стопа/кисть — на землю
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


def pelvis_yaw(arm, act, fr):
    """Куда развёрнут корпус (угол линии плеч «левое → правое» в системе скелета) в кадре fr действия act.
    По плечам, не по тазу: у мокапа таз довёрнут сильнее плеч (стойка Mixamo −153° таз / −134° плечи против
    −92°/−98° у стойки Рида) — выравнивание по тазу отворачивало Рида от камеры (07.12)."""
    set_action(arm, act)
    bpy.context.scene.frame_set(int(fr))
    leg = {b.name.split(":")[-1]: b for b in arm.pose.bones}
    d = leg["RightArm"].head - leg["LeftArm"].head
    return math.atan2(d.y, d.x)


def align_yaw(arm, act, stance):
    """Повернуть клип вокруг вертикали так, чтобы в первом кадре таз смотрел как в стойке. Стойки мокапа Mixamo
    повёрнуты на 30–40° по плечам (07.12): попадание и смерть начинались разворотом Рида к камере. Атаки не трогаем —
    там важен ствол, а не таз. Перекладываются только ключи таза (поворот и смещение вокруг его вертикали)."""
    if not all(n in {b.name.split(":")[-1] for b in arm.data.bones} for n in ("LeftArm", "RightArm", "Hips")):
        return
    f0, f1 = (int(round(v)) for v in act.frame_range)
    turn = pelvis_yaw(arm, stance, stance.frame_range[0]) - pelvis_yaw(arm, act, f0)
    turn = (turn + math.pi) % (2 * math.pi) - math.pi
    if abs(turn) < math.radians(3):
        return
    print("разворот клипа", act.name, round(math.degrees(turn)), "°")
    hips = next(b for b in arm.pose.bones if b.name.split(":")[-1] == "Hips")
    piv = hips.bone.head_local.copy()
    piv.z = 0
    rz = Matrix.Translation(piv) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation(-piv)
    set_action(arm, act)
    sc = bpy.context.scene
    poses = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        poses.append((f, rz @ hips.matrix.copy()))
    for f, m in poses:
        sc.frame_set(f)
        hips.matrix = m
        bpy.context.view_layer.update()
        hips.keyframe_insert("rotation_quaternion", frame=f)
        hips.keyframe_insert("location", frame=f)
    set_action(arm, None)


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
    sc.render.image_settings.compression = 0   # промежуточные кадры: pack.py всё равно пережимает в WebP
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
    if v.length < 1e-6:                  # не человек (Tripo: зверь, насекомое): от корня к голове
        root = next((b for b in arm.data.bones if b.name.split(":")[-1] == "Root"), None)
        head = next((b for b in arm.data.bones if b.name.split(":")[-1] == "Head_0"), None)
        if root and head:
            v = mw @ head.head_local - mw @ root.head_local
            v.z = 0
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


def feet_shift(arm, root, f0):
    """Насколько ступни в первом кадре клипа уехали по земле от ступней в покое (в системе root).
    Движения из общей библиотеки (сделаны на манекене) ставят таз чужого роста иначе, чем своя стойка
    героя: 07.12 Рид весь выстрел стоял на 9 px левее стойки и «прыгал» в начале и в конце. Вычитаем —
    клип начинается там же, где стоит стойка; шаг назад внутри клипа (отдача дробовика) сохраняется."""
    feet = [b for b in arm.data.bones if b.name.split(":")[-1] in FOOT_BONES]
    if len(feet) != 2:
        return Vector((0, 0, 0))
    root.rotation_euler = (0, 0, 0)
    sc = bpy.context.scene
    sc.frame_set(int(f0), subframe=f0 - int(f0))
    rest = sum((arm.matrix_world @ b.head_local for b in feet), Vector()) / 2
    now = sum((arm.matrix_world @ arm.pose.bones[b.name].head for b in feet), Vector()) / 2
    d = now - rest
    d.z = 0
    if d.length > .005:
        print("ступни клипа уехали на", [round(v, 3) for v in d], "м — выравниваю")
    return d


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
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]   # модель: рукоять в 0, ствол −Y
        self.tip = None
        if pts:
            ymin = min(q.y for q in pts)
            end = [q for q in pts if q.y < ymin + .02] or pts
            self.tip = sum(end, Vector()) / len(end)       # дуло: середина самого дальнего по стволу торца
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
        side = os.path.splitext(path)[0] + ".json"           # weapon_fit.py TILT: наклон рукояти по клипам
        conf = json.load(open(side)) if os.path.exists(side) else {}
        self.tilts, self.lefts = conf.get("tilt", {}), conf.get("left", {})
        self.tilt = 0.0
        self.ik = None
        if self.lefts:      # вторая рука: обратная кинематика плечо—предплечье, запястье тянется к точке на оружии
            fore = next((pb for pb in arm.pose.bones if pb.name.split(":")[-1] == "LeftForeArm"), None)
            if fore:
                self.grip2 = bpy.data.objects.new("LeftGrip", None)
                bpy.context.scene.collection.objects.link(self.grip2)
                self.grip2.parent = self.ob
                self.ik = fore.constraints.new("IK")
                self.ik.target, self.ik.chain_count, self.ik.influence = self.grip2, 2, 0.0
        self.shown = False
        self.show(False)

    def clip(self, name):
        """Наклон и вторая рука — по маскам клипа (weapon_fit.py TILT, LEFT)."""
        pick = lambda d: next((v for p, v in d.items() if fnmatch.fnmatch(name, p)), None)
        self.tilt = math.radians(pick(self.tilts) or 0)
        if self.ik:
            pt = pick(self.lefts) if self.shown else None
            self.ik.influence = 1.0 if pt else 0.0
            if pt:
                self.grip2.location = Vector(pt)

    def show(self, on):
        self.shown = on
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
        if self.tilt:                           # +Z модели к −Y (вдоль предплечья): рукоять наклонена вперёд
            rot = rot @ Matrix.Rotation(self.tilt, 3, "X")
        self.ob.matrix_world = Matrix.LocRotScale(grip, rot, Vector((self.k,) * 3))

    def muzzle(self, yaw, sc, cam):
        """Где дуло на кадре (px итогового кадра CELL), при повороте root на yaw. root — в начале координат."""
        from bpy_extras.object_utils import world_to_camera_view
        from mathutils import Matrix
        if self.tip is None:
            return None
        # оружие — в системе root: matrix_world между сторонами не пересчитывается (update нельзя — теряет subframe),
        # у root и оружия он «старый» одинаково, поэтому их отношение верно; поворот стороны — свой (08.12: у «right»
        # дуло совпадало с «se», вспышка висела в воздухе)
        local = self.root.matrix_world.inverted() @ self.ob.matrix_world
        rot = Matrix.Rotation(yaw, 4, "Z") @ local
        p = rot @ self.tip
        u = world_to_camera_view(sc, cam, p)
        # третье число — куда смотрит ствол на экране (градусы, 0 — вправо, по часовой): вспышка по стволу,
        # а не по линии на цель (07.12: у автомата огонь шёл вкось от ствола). Ствол модели — по −Y (рукоять → дуло)
        back = world_to_camera_view(sc, cam, rot @ (self.tip + Vector((0, .15, 0))))
        ang = math.degrees(math.atan2(-(u.y - back.y), u.x - back.x))
        return [round(u.x * CELL, 1), round((1 - u.y) * CELL, 1), round(ang, 1)]


def main():
    import time
    T0 = time.time()
    a = args()
    sc, cam = setup_scene(a.engine)
    print(f"TIMING s_scene {time.time() - T0:.1f}", flush=True)
    objs, arm, meshes = load_model(a.model)
    sc["model_path"] = os.path.abspath(a.model)
    print(f"TIMING s_model {time.time() - T0:.1f}", flush=True)
    if a.forward == "auto":
        a.forward = detect_forward(arm) if arm else "-Y"     # без скелета (турель, роботы) — перёд Tripo, −Y
        print("перёд модели:", a.forward)
    origin = {}                                # клип игры → имя исходного движения (кулак: FIST_MOVES)
    for spec in a.anim:
        name, path = spec.split("=", 1)
        path, _, clip = path.partition(":")   # донор.glb[:клип] — если в файле несколько движений
        origin[name] = clip.split("@")[0] or name
        clip, _, span = clip.partition("@")    # клип@0.4-1.7 — только этот кусок (секунды от начала)
        span, _, target = span.partition(">")   # …~0.25,0.6>idle_armed — вход из стойки и возврат в неё
        span, _, blend = span.partition("~")
        span, _, spd = span.partition("^")      # 0-1.0^1.4 — сыграть кусок в 1.4 раза быстрее (меньше кадров)
        if spd:
            SPEED[name] = float(spd)
        t_a = time.time()
        if path == "proc":                     # звери, насекомые, роботы: движение строится по ролям костей Tripo
            import beast_anim
            acts = [beast_anim.make(arm, clip or name)]
            acts[0].name = name
            print(f"TIMING s_anim {name} proc {time.time() - t_a:.1f}", flush=True)
            continue
        acts = actions_from(path, arm, name, clip or None)
        if path.lower().endswith(".fbx") and name.startswith("die"):
            INPLACE[name] = INPLACE_K
        if path.lower().endswith(".fbx") and name.startswith(("die", "hit")) and target:
            ALIGN[name] = target
        print(f"TIMING s_anim {name} {os.path.basename(path)} {time.time() - t_a:.1f}", flush=True)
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
    for name, stance in ALIGN.items():          # после всех: стойка с оружием грузится позже попаданий
        if arm and stance in {x.name for x in bpy.data.actions}:
            align_yaw(arm, find_action(name, {}), find_action(stance, {}))
    if a.setup_only:
        print(f"TIMING setup_only {time.time() - T0:.1f}", flush=True)
        return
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
    print(f"TIMING s_before_gore {time.time() - T0:.1f}", flush=True)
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
    print(f"TIMING setup {time.time() - T0:.1f}", flush=True)
    pose_t = rend_t = 0.0
    for name, count, loop, clip_fps in clips:
        t_clip = time.time()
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
            elif name != "still":                 # стойка, удары, выстрелы, смерти — от той же точки ступней
                arm.location = arm_home - feet_shift(arm, root, f0)
                set_action(arm, act)
        fps = clip_fps or a.fps or 18
        if count == "auto":       # по настоящей длине: петля — без повтора первого кадра, разовое — с последним
            sec = (f1 - f0) / sc.render.fps / SPEED.get(name, 1.0)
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
            prop.clip(name)
        # поза, кровь и раны — один раз на кадр, потом снимаем её со всех сторон: поворачивается только root.
        # Оружие ставится при неповёрнутом root и висит на нём (Prop.attach). view_layer.update() между
        # сторонами нельзя: он пересчитывает действие по целому кадру и теряет subframe — поза съезжает.
        pin = None
        if arm and name in INPLACE:            # сдвиг таза по земле в каждом кадре → вычесть долю
            hips = next(b for b in arm.data.bones if b.name.split(":")[-1] == "Hips")
            root.rotation_euler = (0, 0, 0)
            pin, h0 = [], None
            for j in range(count):
                t = j / count if loop else (j / max(1, count - 1))
                fr = f0 + (f1 - f0) * t
                sc.frame_set(int(fr), subframe=fr - int(fr))
                if name in BLEND:
                    blend_pose(arm, act, fr, f0, f1, BLEND[name], mapping)
                    set_action(arm, act)
                h = arm.matrix_world @ arm.pose.bones[hips.name].head
                h0 = h.copy() if h0 is None else h0
                d = (h - h0) * INPLACE[name]
                d.z = 0
                pin.append(d)
            base_loc = arm.location.copy()
        folders = {d: os.path.join(a.out, name, d) for d in dirs}
        for folder in folders.values():
            os.makedirs(folder, exist_ok=True)
        for j in range(count):
            t = j / count if loop else (j / max(1, count - 1))
            root.rotation_euler = (0, 0, 0)
            if pin:
                arm.location = base_loc - pin[j]
            if (name in BLEND or name.startswith("die")) and arm:
                set_action(arm, act)          # смешивание кадра и оседание снимают действие — вернуть
            sc.frame_set(int(f0), subframe=0)
            fr = f0 + (f1 - f0) * t
            sc.frame_set(int(fr), subframe=fr - int(fr))
            if name in BLEND and arm:
                blend_pose(arm, act, fr, f0, f1, BLEND[name], mapping)
            if arm and name.startswith("die") and not loop:
                settle(arm, t, tall)
            if fx:
                fx(t)
            if armed:
                prop.place()                  # root ещё не повёрнут: мир = система root, оружие висит на root
            t_r = time.time()
            for d in dirs:
                root.rotation_euler = (0, 0, yaw_for(DIRECTIONS.index(d), a.forward))
                if armed and name.startswith("attack"):      # дуло по кадрам — вспышка выстрела в игре
                    mz = prop.muzzle(yaw_for(DIRECTIONS.index(d), a.forward), sc, cam)
                    if mz:
                        meta.setdefault("muzzle", {}).setdefault(name, {}).setdefault(d, []).append(mz)
                sc.render.filepath = os.path.join(folders[d], f"{j:03d}.png")
                bpy.ops.render.render(write_still=True)
            rend_t += time.time() - t_r
        print("clip", name, count, "x", len(dirs))
        print(f"TIMING clip {name} {count}x{len(dirs)} {time.time() - t_clip:.1f}", flush=True)
    import json
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "meta.json"), "w") as f:
        json.dump(meta, f)
    print(f"TIMING total {time.time() - T0:.1f} render {rend_t:.1f}", flush=True)
    print("engine", sc.render.engine, "ppm", round(ppm, 1), "tall_m", round(tall, 3))


if __name__ == "__main__":
    main()
