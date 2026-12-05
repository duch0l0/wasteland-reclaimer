"""Тряпичная кукла для смертей (внутри Blender): начало смерти — ключи (deaths.py), с момента «обмяк» —
физика. Тело из капсул на шарнирах падает под тяжестью, руки и голова болтаются, ложится на землю.
Считается на манекене один раз, дальше клип переносится на всех героев (retarget.py).

ragdoll(arm, act, release, settle) — act: запечённый клип; release — кадр, с которого физика;
settle — сколько кадров дать кукле. Кадры release…release+settle в act заменяются результатом.
"""
import bpy
from mathutils import Matrix, Vector

P = "mixamorig:"
# кость: (родитель-капсула, радиус м, масса кг)
BODIES = {
    "Hips": (None, .16, 11), "Spine": ("Hips", .15, 6), "Spine1": ("Spine", .16, 7), "Spine2": ("Spine1", .17, 9),
    "Neck": ("Spine2", .05, 1), "Head": ("Neck", .10, 5),
    "LeftArm": ("Spine2", .05, 2.2), "LeftForeArm": ("LeftArm", .04, 1.4),
    "RightArm": ("Spine2", .05, 2.2), "RightForeArm": ("RightArm", .04, 1.4),
    "LeftUpLeg": ("Hips", .07, 8), "LeftLeg": ("LeftUpLeg", .055, 4),
    "RightUpLeg": ("Hips", .07, 8), "RightLeg": ("RightUpLeg", .055, 4),
}
# Пределы суставов от стойки (кадр 0: стоит, руки висят).
# шарнир-петля: (ось сгиба в осях тела, в какую сторону гнётся +1/-1, на сколько градусов)
# (знак — по осям шарнира Bullet; проверено: с обратным знаком кукла «взрывается»)
HINGE = {"LeftLeg": ((1, 0, 0), -1, 145), "RightLeg": ((1, 0, 0), -1, 145),
         "LeftForeArm": ((1, 0, 0), 1, 140), "RightForeArm": ((1, 0, 0), 1, 140)}
# шаровые: симметричные пределы (сгиб, сгиб, кручение)
BALL = {"Spine": (25, 20, 15), "Spine1": (20, 15, 12), "Spine2": (15, 12, 10), "Neck": (35, 30, 30),
        "Head": (30, 30, 35), "LeftArm": (95, 95, 45), "RightArm": (95, 95, 45),
        "LeftUpLeg": (80, 45, 25), "RightUpLeg": (80, 45, 25)}


def _world(arm, name):
    pb = arm.pose.bones[P + name]
    return arm.matrix_world @ pb.matrix, arm.matrix_world @ pb.head, arm.matrix_world @ pb.tail


# по умолчанию физике — только руки и голова: туловище и ноги падают по ключам (предсказуемо ложатся),
# а конечности болтаются, бьются о землю и раскидываются сами
LIMBS = {"Neck", "Head", "LeftArm", "LeftForeArm", "RightArm", "RightForeArm"}


def ragdoll(arm, act, release, settle, fps, dynamic=LIMBS):
    """dynamic — какие капсулы отпускать в физику (None — всё тело: взрыв)."""
    sc = bpy.context.scene
    sc.render.fps = fps
    ad = arm.animation_data
    ad.action = act
    if hasattr(ad, "action_slot") and act.slots:
        ad.action_slot = act.slots[0]
    sc.frame_set(0)                      # строим в стойке: от неё считаются пределы суставов
    if sc.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    rbw = sc.rigidbody_world
    rbw.substeps_per_frame, rbw.solver_iterations = 30, 30
    rbw.point_cache.frame_start, rbw.point_cache.frame_end = 0, release + settle
    made = []
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    ground = bpy.context.object
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    ground.rigid_body.friction, ground.rigid_body.restitution = .9, .05
    ground.rigid_body.collision_collections = [True] * 20
    made.append(ground)
    bodies, offset = {}, {}
    for i, (name, (_, r, mass)) in enumerate(BODIES.items()):
        mat, head, tail = _world(arm, name)
        length = max((tail - head).length, r * 1.2)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=length)
        ob = bpy.context.object
        ob.name = "_rb_" + name
        ob.rotation_mode = "QUATERNION"
        axis = (tail - head).normalized()
        rot = Vector((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
        ob.matrix_world = Matrix.Translation((head + tail) / 2) @ rot
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        rb = ob.rigid_body
        rb.collision_shape, rb.mass, rb.friction = "CAPSULE", mass, .8
        rb.linear_damping, rb.angular_damping, rb.restitution = .2, .5, .02
        cc = [False] * 20                       # сам с собой не сталкивается: у каждой капсулы свой слой,
        cc[i % 19 + 1] = True                   # земля — во всех
        rb.collision_collections = cc
        ob.hide_render = True
        bodies[name] = ob
        offset[name] = ob.matrix_world.inverted() @ mat     # капсула → кость
        made.append(ob)
    bpy.context.view_layer.update()
    for name, (parent, _, _) in BODIES.items():
        if not parent:
            continue
        _, head, _ = _world(arm, name)
        e = bpy.data.objects.new("_rbc_" + name, None)
        sc.collection.objects.link(e)
        crot = bodies[name].matrix_world.to_quaternion()
        e.matrix_world = Matrix.Translation(head) @ crot.to_matrix().to_4x4()
        bpy.context.view_layer.objects.active = e
        bpy.ops.rigidbody.constraint_add(type="GENERIC")
        c = e.rigid_body_constraint
        c.object1, c.object2 = bodies[parent], bodies[name]
        c.disable_collisions = True
        c.use_limit_lin_x = c.use_limit_lin_y = c.use_limit_lin_z = True
        for ax in "xyz":                         # по умолчанию сдвиг разрешён ±1 м — сустав должен держать
            setattr(c, f"limit_lin_{ax}_lower", 0.0)
            setattr(c, f"limit_lin_{ax}_upper", 0.0)
        c.use_limit_ang_x = c.use_limit_ang_y = c.use_limit_ang_z = True
        lim = [(-.17, .17)] * 3
        if name in HINGE:
            ax, sign, deg = HINGE[name]
            loc = crot.inverted() @ Vector(ax)          # ось сгиба в осях шарнира
            k = max(range(3), key=lambda j: abs(loc[j]))
            span = sorted((0.0, sign * (1 if loc[k] > 0 else -1) * deg * 3.14159 / 180))
            lim[k] = (span[0] - .05, span[1])
        else:
            lim = [(-v * 3.14159 / 180, v * 3.14159 / 180) for v in BALL.get(name, (25, 25, 15))]
        (c.limit_ang_x_lower, c.limit_ang_x_upper), (c.limit_ang_y_lower, c.limit_ang_y_upper), \
            (c.limit_ang_z_lower, c.limit_ang_z_upper) = lim
        made.append(e)
    # до «обмяк» кукла повторяет ключи (анимированная), дальше — сама; не отпущенные — по ключам до конца
    free = set(BODIES) if dynamic is None else set(dynamic)
    keyed = {}
    for f in range(0, release + settle + 1):
        sc.frame_set(f)
        keyed[f] = ({pb.name: pb.rotation_quaternion.copy() for pb in arm.pose.bones},
                    arm.pose.bones[P + "Hips"].location.copy())
        for n, ob in bodies.items():
            if f > release and n in free:
                continue
            ob.rigid_body.kinematic = True
            ob.matrix_world = _world(arm, n)[0] @ offset[n].inverted()
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_quaternion", frame=f)
            ob.keyframe_insert("rigid_body.kinematic", frame=f)
    for n in free:
        bodies[n].rigid_body.kinematic = False
        bodies[n].keyframe_insert("rigid_body.kinematic", frame=release + 1)
    bpy.ops.ptcache.bake_all(bake=True)
    # кости — по капсулам; остальные (кисти, стопы, плечи) держат локальный поворот кадра release.
    # Клип на это время снят: иначе Blender пересчитывает его при каждом обновлении и затирает кости.
    ad.action = None
    inv = arm.matrix_world.inverted()
    order = [b.name for b in arm.data.bones]        # родители раньше детей (порядок создания)
    rots, locs = {}, {}
    for f in range(release + 1, release + settle + 1):
        sc.frame_set(f)
        mats = {n: ob.matrix_world.copy() for n, ob in bodies.items()}
        kr, kl = keyed[f]
        for pb in arm.pose.bones:              # всё — по ключам, отпущенное — по капсулам
            pb.rotation_quaternion = kr[pb.name]
        arm.pose.bones[P + "Hips"].location = kl
        bpy.context.view_layer.update()
        for full in order:
            short = full.split(":")[-1]
            pb = arm.pose.bones[full]
            if short in free:
                m = inv @ mats[short] @ offset[short]
                pb.matrix = m if short == "Hips" else Matrix.LocRotScale(pb.matrix.translation, m.to_quaternion(), None)
                bpy.context.view_layer.update()
        rots[f] = {pb.name: pb.rotation_quaternion.copy() for pb in arm.pose.bones}
        locs[f] = arm.pose.bones[P + "Hips"].location.copy()
    ad.action = act
    if hasattr(ad, "action_slot") and act.slots:
        ad.action_slot = act.slots[0]
    for f in rots:
        for pb in arm.pose.bones:
            pb.rotation_quaternion = rots[f][pb.name]
            pb.keyframe_insert("rotation_quaternion", frame=f)
        arm.pose.bones[P + "Hips"].location = locs[f]
        arm.pose.bones[P + "Hips"].keyframe_insert("location", frame=f)
    ad.action = None
    bpy.ops.ptcache.free_bake_all()
    for ob in made:
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.rigidbody.world_remove()
    return act
