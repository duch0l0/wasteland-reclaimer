"""Персонаж для Godot: rig.glb + наши движения (перенос retarget.py) → один glb со всеми клипами.

  blender -b -P tools/godot/bake_actor.py -- --model art_source/3d/fifteen/zina/rig.glb \
      --out godot/actors/fifteen/zina.glb [--style woman] [--clips walk,run,idle,fidget_scratch]

Ходьба и бег — на месте (таз не уезжает): по земле персонажа двигает игра. Длина шага цикла
пишется рядом в <имя>.json (stride, м) — игра подгоняет скорость, чтобы ступни не скользили.
Модель не масштабируется: рост выставляет игра по полю height из data/city_art.
"""
import argparse
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "sprite3d"))
import render as R  # noqa: E402
import style as ST  # noqa: E402

LIB = "art_source/3d/_lib"
DONOR = f"{LIB}/donor/man/idle+walk+run.glb"
SOURCES = {"idle": DONOR, "walk": DONOR, "run": DONOR}
FIDGETS = ("fidget_scratch", "fidget_stretch", "fidget_neck", "fidget_back", "fidget_akimbo")
DEATHS = ("die", "hit", "punch")
DEFAULT = ("idle", "walk", "run") + FIDGETS + DEATHS


def source(name):
    if name in SOURCES:
        return SOURCES[name]
    if name.startswith("fidget"):
        return f"{LIB}/fidgets.glb"
    if name.startswith(("shoot", "stab", "overhead", "throw")):
        return f"{LIB}/attacks.glb"
    return f"{LIB}/deaths.glb"


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--style", default="")
    p.add_argument("--clips", default=",".join(DEFAULT))
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def in_place(arm, act):
    """Убрать поступательный ход таза за цикл: линейный тренд канала локации Hips по кадрам."""
    hips = next((b for b in arm.pose.bones if b.name.split(":")[-1] == "Hips"), None)
    if hips is None:
        return 0.0
    path = f'pose.bones["{hips.name}"].location'
    fcs = [fc for fc in R_fcurves(act) if fc.data_path == path]
    stride = 0.0
    for fc in fcs:
        kp = fc.keyframe_points
        if len(kp) < 2:
            continue
        f0, v0 = kp[0].co
        f1, v1 = kp[-1].co
        k = (v1 - v0) / max(f1 - f0, 1e-6)
        stride += (v1 - v0) ** 2
        for p in kp:
            dv = k * (p.co.x - f0)
            p.co.y -= dv
            p.handle_left.y -= dv
            p.handle_right.y -= dv
        fc.update()
    # канал в системе кости: длину переводим в метры мира масштабом скелета
    return (stride ** .5) * arm.matrix_world.to_scale().x


def R_fcurves(act):
    """fcurves действия: Blender 4.4+ хранит их в слоях/слотах."""
    if hasattr(act, "fcurves") and len(act.fcurves):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out += list(bag.fcurves)
    return out


def main():
    a = args()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    objs, arm, meshes = R.load_model(a.model)
    bpy.context.scene["model_path"] = os.path.abspath(a.model)
    bpy.context.scene.render.fps = 30
    meta = {"stride": {}, "length": {}}
    acts = []
    for name in [c for c in a.clips.split(",") if c]:
        got = R.actions_from(source(name), arm, name, None)
        if not got:
            print("нет клипа", name)
            continue
        act = got[0]
        if a.style and name.split("_")[0] in ST.STYLES.get(a.style, {}).get("only", ("walk", "run", "idle")):
            act = ST.apply(arm, act, a.style, loop=not name.startswith("idle"))
        act.name = name
        if name in ("walk", "run"):
            meta["stride"][name] = round(in_place(arm, act), 3)
        f0, f1 = act.frame_range
        meta["length"][name] = round((f1 - f0) / 30, 3)
        acts.append(act)
    # все движения — дорожками NLA: экспортёр glTF пишет каждую как отдельную анимацию
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = None
    for act in acts:
        act.use_fake_user = True
        tr = ad.nla_tracks.new()
        tr.name = act.name
        st = tr.strips.new(act.name, int(act.frame_range[0]), act)
        if hasattr(st, "action_slot") and act.slots:
            st.action_slot = act.slots[0]
    for o in bpy.data.objects:
        o.select_set(o in objs or o.type in ("MESH", "ARMATURE"))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(a.out), export_format="GLB", use_selection=True,
                              export_animations=True, export_animation_mode="NLA_TRACKS",
                              export_force_sampling=True, export_image_format="WEBP",
                              export_morph=False, export_apply=False)
    m = R.rest_bounds(meshes) if hasattr(R, "rest_bounds") else None
    if m:
        meta["bounds"] = [list(v) for v in m] if isinstance(m, (tuple, list)) else str(m)
    json.dump(meta, open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1, default=str)
    print("OK", a.out, meta)


main()
