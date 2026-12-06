"""Проверка купленных моделей: не обрезана ли голова (06.12 у Tripo 6 из 53 rig.glb — сетка по шею/по глаза).

  ~/opt/blender-5.3.0-linux-x64/blender -b -P tools/sprite3d/headcheck.py

Мера — доля роста над костью Head: у целых 0.14–0.30, у обрезанных 0.06–0.11. Печатает «ОБРЕЗАНА» ниже 0.12.
Сломанный скелет (кость Head ниже шеи, Черепан) так не ловится — смотреть глазами (portraits.py, лист).
"""
import glob
import os

import bpy

for f in sorted(glob.glob("art_source/3d/*/*/rig.glb")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(f))
    arm=next((o for o in bpy.data.objects if o.type=="ARMATURE"),None)
    ms=[o for o in bpy.data.objects if o.type=="MESH" and o.modifiers]
    dg=bpy.context.evaluated_depsgraph_get(); zs=[]
    for o in ms:
        ev=o.evaluated_get(dg); m=ev.to_mesh(); zs+= [(ev.matrix_world@v.co).z for v in m.vertices]; ev.to_mesh_clear()
    lo,hi=min(zs),max(zs)
    hb=next((b for b in arm.data.bones if b.name.split(":")[-1]=="Head"),None)
    hz=(arm.matrix_world@hb.head_local).z
    r = (hi - hz) / (hi - lo)
    print("%-28s %.3f%s" % (f.split("3d/")[1][:-8], r, "  ОБРЕЗАНА" if r < 0.12 else ""))
