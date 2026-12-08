"""Земля изометрической карты — 3D-рендер в Blender под камерой персонажей (30°, ромб клетки 128×64).

Из плана data/ground/<map>.json и самой карты считаются маски (тропы от дверей, мокрое у воды, песок у стен,
камушки, трава, трещины), по ним смешиваются CC0-текстуры art_source/3d/_lib/ground (Poly Haven), сверху —
трава и камушки настоящей геометрией (дают тени). Свет — как у спрайтов персонажей (tools/sprite3d/render.py).

  blender -b -P tools/iso3d/ground.py -- fifteen_yard [--ss 2] [--samples 32] [--gpu]
Выход: art_source/iso3d/<map>/ground.png (×ss) и cells.json (центры клеток на картинке ×1).
Дальше: python3 tools/iso3d/slice_ground.py <map> — нарезка на тайлы пола.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "art_source/3d/_lib/ground"
ELEV = math.radians(30)
PPM = 128 / math.sqrt(2)      # пикселей на метр по горизонтали экрана: диагональ клетки = 128 px
M = 10                        # земля за краем карты, клеток (кайма движка, rim_tiles)
R = 40                        # пикселей маски на метр
TILE_M = 2.6                  # повтор текстуры, м
TINT = {                      # оттенок слоя под гамму (множитель цвета текстуры)
    "base": (1.18, 1.05, .86), "cracked": (.80, .68, .57), "sand": (1.12, 1.0, .82),
    "rocks": (1.0, .92, .80), "path": (1.32, 1.2, 1.0), "damp": (1.5, 1.32, 1.12),
}
LAYERS = {                    # слой: текстура
    "base": "dry_ground_01", "cracked": "mud_cracked_dry_03", "sand": "dense_sand",
    "rocks": "dry_ground_rocks", "path": "dense_sand", "damp": "brown_mud",
}


# ---------- маски ----------

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


class Field:
    def __init__(self, w, h, seed=7):
        self.w, self.h = w, h
        n = int((w + 2 * M) * R), int((h + 2 * M) * R)
        self.nx, self.ny = n
        xs = -M + (np.arange(n[0]) + .5) / R
        ys = -M + (np.arange(n[1]) + .5) / R
        self.u, self.v = np.meshgrid(xs, ys)          # строка 0 — v маленькое (верх карты)
        self.rng = np.random.default_rng(seed)

    def noise(self, scale):
        gx, gy = int((self.w + 2 * M) / scale) + 3, int((self.h + 2 * M) / scale) + 3
        g = self.rng.random((gy, gx))
        x, y = (self.u + M) / scale, (self.v + M) / scale
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x - i, y - j
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a, b, c, d = g[j, i], g[j, i + 1], g[j + 1, i], g[j + 1, i + 1]
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

    def fbm(self, scale, oct=3):
        s, amp, tot = 0, 1, 0
        for k in range(oct):
            s = s + self.noise(scale / 2 ** k) * amp
            tot += amp
            amp *= .5
        return s / tot

    def seg_dist(self, a, b):
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy or 1e-9
        t = np.clip(((self.u - ax) * dx + (self.v - ay) * dy) / L, 0, 1)
        return np.hypot(self.u - ax - t * dx, self.v - ay - t * dy)

    def circle(self, at, r, stretch=(1, 1)):
        return np.hypot((self.u - at[0]) / stretch[0], (self.v - at[1]) / stretch[1]) / r

    def rect_dist(self, x0, y0, x1, y1):
        dx = np.maximum(np.maximum(x0 - self.u, 0), self.u - x1)
        dy = np.maximum(np.maximum(y0 - self.v, 0), self.v - y1)
        inside = (self.u > x0) & (self.u < x1) & (self.v > y0) & (self.v < y1)
        return np.hypot(dx, dy), inside


def masks(plan, mp):
    F = Field(mp["w"], mp["h"])
    n_big, n_mid, n_fine = F.fbm(4.0), F.fbm(1.2), F.fbm(.45)
    path = np.zeros_like(F.u)
    path_edge = np.zeros_like(F.u)
    for p in plan["paths"]:
        half = p["w"] / 2
        d = np.full_like(F.u, 1e9)
        for a, b in zip(p["pts"], p["pts"][1:]):
            d = np.minimum(d, F.seg_dist(a, b))
        d = d + (n_mid - .5) * .9 * half + (n_fine - .5) * .45
        path = np.maximum(path, (1 - smooth(half * .3, half * 1.25, d)) * (.75 + .25 * n_fine))
        path_edge = np.maximum(path_edge, smooth(half * .7, half * 1.0, d) * (1 - smooth(half * 1.0, half * 1.5, d)))
    # дома из карты: крыши дают пятно здания
    drift = np.zeros_like(F.u)
    ao = np.zeros_like(F.u)
    under = np.zeros_like(F.u, dtype=bool)
    wall_band = np.zeros_like(F.u)
    for r in mp.get("roofs", []):
        d, inside = F.rect_dist(r["x0"], r["y0"], r["x1"] + 1, r["y1"] + 1)
        under |= inside
        dd = d + (n_fine - .5) * .35
        drift = np.maximum(drift, (1 - smooth(.05, .95, dd)) * ~inside)
        ao = np.maximum(ao, (1 - smooth(0, .5, d)) * ~inside)
        wall_band = np.maximum(wall_band, smooth(.1, .3, d) * (1 - smooth(.6, 1.3, dd)) * ~inside)
    edge = np.minimum.reduce([F.u, F.v, mp["w"] - F.u, mp["h"] - F.v])
    wild = 1 - smooth(0, 3.5, edge)                       # к краю карты — запущеннее
    damp = np.zeros_like(F.u)
    for b in plan.get("damp", []):
        c = F.circle(b["at"], b["r"], b.get("stretch", (1, 1)))
        damp = np.maximum(damp, (1 - smooth(.2, 1.0, c + (n_fine - .5) * .6)) * .85)
    grass = np.zeros_like(F.u)
    for g in plan.get("grass", []):
        if "rect" in g:
            x0, y0, x1, y1 = g["rect"]
            d, inside = F.rect_dist(x0, y0, x1, y1)
            m = np.where(inside, 1.0, 1 - smooth(0, .6, d))
        else:
            m = 1 - smooth(.4, 1.0, F.circle(g["at"], g["r"]))
        grass = np.maximum(grass, m)
    grass = np.maximum(grass, wild * smooth(.55, .7, n_mid))
    grass = grass * smooth(.35, .6, n_mid + grass * .3) * (1 - path) * (1 - damp) * ~under
    cracked = np.zeros_like(F.u)
    for c in plan.get("cracked", []):
        cracked = np.maximum(cracked, (1 - smooth(.45, 1.0, F.circle(c["at"], c["r"]) + (n_mid - .5) * .7)) * .8)
    cracked = np.maximum(cracked, smooth(.7, .8, n_big) * .6)
    cracked = cracked * (1 - path) * (1 - damp) * (1 - drift)
    sand = np.maximum.reduce([drift * .95, wild * smooth(.4, .6, n_mid), smooth(.66, .8, n_big * .6 + n_fine * .4) * .8])
    sand = sand * (1 - path * .85) * (1 - damp)
    rocks = np.maximum.reduce([wall_band * smooth(.35, .55, n_fine), path_edge * smooth(.5, .7, n_fine) * .9,
                               smooth(.72, .82, n_mid) * .7]) * (1 - damp)
    return F, dict(cracked=cracked, sand=sand, rocks=rocks, path=path, damp=damp, grass=grass, ao=ao)


def to_image(name, chans, F):
    img = bpy.data.images.new(name, F.nx, F.ny, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    z = np.zeros_like(chans[0])
    rgba = np.stack([*(list(chans) + [z] * (4 - len(chans)))], axis=-1)[::-1]   # Blender: строка 0 внизу
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.pack()
    return img


# ---------- материал ----------

def tex_set(nt, mapping, name, x):
    d = TEX / name
    out = {}
    for key, cs in (("diff", "sRGB"), ("rough", "Non-Color"), ("nor", "Non-Color"), ("disp", "Non-Color")):
        f = next(iter(sorted(d.glob(key + ".*"))), None)
        n = nt.nodes.new("ShaderNodeTexImage")
        n.location = (x, {"diff": 600, "rough": 300, "nor": 0, "disp": -300}[key])
        n.image = bpy.data.images.load(str(f))
        n.image.colorspace_settings.name = cs
        nt.links.new(mapping.outputs[0], n.inputs[0])
        out[key] = n.outputs[0]
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(out["nor"], nm.inputs["Color"])
    out["nor"] = nm.outputs[0]
    return out


def math_node(nt, op, *ins):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate(ins):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def mix(nt, kind, f, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = kind
    i = {"FLOAT": (0, 2, 3), "VECTOR": (0, 4, 5), "RGBA": (0, 6, 7)}[kind]
    nt.links.new(f, n.inputs[i[0]])
    nt.links.new(a, n.inputs[i[1]])
    nt.links.new(b, n.inputs[i[2]])
    return n.outputs[{"FLOAT": 0, "VECTOR": 1, "RGBA": 2}[kind]]


def ground_material(mask_a, mask_b):
    mat = bpy.data.materials.new("Ground")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / TILE_M,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    sets = {k: tex_set(nt, mp, v, -1600 + i * 250) for i, (k, v) in enumerate(LAYERS.items())}
    ms = []
    for img in (mask_a, mask_b):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        n.interpolation = "Cubic"
        nt.links.new(tc.outputs["UV"], n.inputs[0])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(n.outputs[0], sep.inputs[0])
        ms.append(sep)
    chan = {"cracked": ms[0].outputs[0], "sand": ms[0].outputs[1], "rocks": ms[0].outputs[2],
            "path": ms[1].outputs[0], "damp": ms[1].outputs[1], "ao": ms[1].outputs[2]}
    for k, s in sets.items():
        t = nt.nodes.new("ShaderNodeMix")
        t.data_type, t.blend_type = "RGBA", "MULTIPLY"
        t.inputs[0].default_value = 1
        nt.links.new(s["diff"], t.inputs[6])
        t.inputs[7].default_value = (*TINT[k], 1)
        s["diff"] = t.outputs[2]
    col, rough, nor, h = sets["base"]["diff"], sets["base"]["rough"], sets["base"]["nor"], sets["base"]["disp"]
    for k in ("cracked", "sand", "rocks", "path", "damp"):
        s = sets[k]
        # смешение по высоте: край слоя идёт по рельефу текстуры, а не мягким пятном
        hd = math_node(nt, "SUBTRACT", s["disp"], h)
        f = math_node(nt, "MULTIPLY_ADD", hd, .7, chan[k])
        f = math_node(nt, "SUBTRACT", f, .5)
        f = math_node(nt, "MULTIPLY_ADD", f, 5.0, .5)
        f = math_node(nt, "MINIMUM", math_node(nt, "MAXIMUM", f, 0.0), 1.0)
        col, rough = mix(nt, "RGBA", f, col, s["diff"]), mix(nt, "FLOAT", f, rough, s["rough"])
        nor, h = mix(nt, "VECTOR", f, nor, s["nor"]), mix(nt, "FLOAT", f, h, s["disp"])
        if k == "damp":   # мокрое — темнее и чуть блестит
            dark = nt.nodes.new("ShaderNodeMix")
            dark.data_type, dark.blend_type = "RGBA", "MULTIPLY"
            nt.links.new(f, dark.inputs[0])
            nt.links.new(col, dark.inputs[6])
            dark.inputs[7].default_value = (.74, .68, .62, 1)
            col = dark.outputs[2]
            rough = mix(nt, "FLOAT", f, rough, math_node(nt, "MULTIPLY", rough, .45))
    # тень прижима у стен
    aom = math_node(nt, "MULTIPLY_ADD", chan["ao"], -.5, 1.0)
    shade = nt.nodes.new("ShaderNodeMix")
    shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
    shade.inputs[0].default_value = 1
    nt.links.new(col, shade.inputs[6])
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(aom, comb.inputs[i])
    nt.links.new(comb.outputs[0], shade.inputs[7])
    col = shade.outputs[2]
    # гамма Fallout 2: выцветшая охра
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value = .82
    nt.links.new(col, hs.inputs["Color"])
    warm = nt.nodes.new("ShaderNodeMix")
    warm.data_type, warm.blend_type = "RGBA", "MULTIPLY"
    warm.inputs[0].default_value = 1
    nt.links.new(hs.outputs[0], warm.inputs[6])
    warm.inputs[7].default_value = (1.0, .9, .74, 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .55
    bump.inputs["Distance"].default_value = .03
    nt.links.new(h, bump.inputs["Height"])
    nt.links.new(nor, bump.inputs["Normal"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(warm.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Specular IOR Level"].default_value = .3
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def simple_material(name, c0, c1, scale, rough=.85, sss=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c0, 1)
    ramp.color_ramp.elements[1].color = (*c1, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], noise.inputs[0])
    nt.links.new(noise.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if sss:
        bsdf.inputs["Subsurface Weight"].default_value = sss
    return mat


# ---------- геометрия: трава и камушки ----------

def sample(F, mask, density, rng, under=None):
    area = (F.nx / R) * (F.ny / R)
    n = int(area * density)
    x = rng.uniform(-M, F.w + M, n)
    y = rng.uniform(-M, F.h + M, n)
    i = np.clip(((x + M) * R).astype(int), 0, F.nx - 1)
    j = np.clip(((y + M) * R).astype(int), 0, F.ny - 1)
    keep = rng.random(n) < mask[j, i]
    return x[keep], y[keep]


def grass_mesh(xs, ys, rng):
    bm = bmesh.new()
    for x, y in zip(xs, ys):
        size = rng.uniform(.6, 1.3)
        for _ in range(rng.integers(14, 26)):
            a = rng.uniform(0, 2 * math.pi)
            lean = rng.uniform(.25, .8)
            hgt = rng.uniform(.06, .2) * size
            w = rng.uniform(.018, .034)
            ox, oy = x + rng.normal(0, .035), y + rng.normal(0, .035)
            dx, dy = math.cos(a), math.sin(a)
            px, py = -dy * w, dx * w
            p0 = (ox - px, -(oy - py), 0)
            p1 = (ox + px, -(oy + py), 0)
            mx, my, mz = ox + dx * lean * hgt * .4, oy + dy * lean * hgt * .4, hgt * .55
            p2 = (mx + px * .6, -(my + py * .6), mz)
            p3 = (mx - px * .6, -(my - py * .6), mz)
            tip = (ox + dx * lean * hgt, -(oy + dy * lean * hgt), hgt)
            vs = [bm.verts.new(p) for p in (p0, p1, p2, p3, tip)]
            bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
            bm.faces.new((vs[3], vs[2], vs[4]))
    me = bpy.data.meshes.new("Grass")
    bm.to_mesh(me)
    bm.free()
    return me


def pebble_mesh(xs, ys, rng):
    bm = bmesh.new()
    for x, y in zip(xs, ys):
        s = rng.uniform(.025, .085)
        r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
        a = rng.uniform(0, 2 * math.pi)
        sx, sy, sz = s * rng.uniform(.8, 1.4), s * rng.uniform(.7, 1.1), s * rng.uniform(.35, .7)
        for v in r["verts"]:
            vx, vy, vz = v.co.x * sx, v.co.y * sy, v.co.z * sz
            v.co = Vector((x + vx * math.cos(a) - vy * math.sin(a), -(y + vx * math.sin(a) + vy * math.cos(a)),
                           vz * (1 if vz > 0 else .3)))
    me = bpy.data.meshes.new("Pebbles")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


# ---------- сцена ----------

def setup(a, mp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = next((e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines), "CYCLES")
    ee = sc.eevee
    ee.taa_render_samples = a.samples
    for attr, val in (("use_raytracing", True), ("use_shadows", True), ("shadow_ray_count", 2),
                      ("shadow_step_count", 8), ("use_gtao", True), ("fast_gi_method", "GLOBAL_ILLUMINATION")):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except Exception:
                pass
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    w, h = mp["w"], mp["h"]
    rx, ry = ((w + h + 4 * M) * 64 + 128) * a.ss, ((w + h + 4 * M) * 32 + 160) * a.ss
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    world = bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (.62, .58, .52, 1)
    bg.inputs["Strength"].default_value = .55
    turn = math.radians(45)   # камера персонажей смотрит вдоль +Y, наша — повёрнута на 45°: свет вместе с ней
    for name, en, col, rot, ang in (("Key", 2.2, (1, .93, .80), (50, 0, -35), 12), ("Fill", .6, (.80, .86, 1), (65, 0, 150), 30)):
        l = bpy.data.lights.new(name, "SUN")
        l.energy, l.color, l.angle = en, col, math.radians(ang)
        o = bpy.data.objects.new(name, l)
        o.rotation_euler = (math.radians(rot[0]), 0, math.radians(rot[2]) + turn)
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = rx / (PPM * a.ss)
    c = Vector((w / 2, -h / 2, 0))
    d = 40
    cam.location = c + Vector((math.cos(ELEV) / math.sqrt(2), -math.cos(ELEV) / math.sqrt(2), math.sin(ELEV))) * d
    cam.rotation_euler = (math.pi / 2 - ELEV, 0, turn)
    cam.data.clip_end = 200
    cam.data.shift_y = -16 * a.ss / rx * 0   # запас сверху и снизу поровну
    return sc, cam


def shadow_casters(sc, mp, height):
    """Тени домов на землю: коробки по пятну каждой крыши карты. Камере не видны — сам дом
    рисуется поверх нарисованными слоями, — но солнце от них тень отбрасывает."""
    for i, r in enumerate(mp.get("roofs", [])):
        me = bpy.data.meshes.new(f"Caster{i}")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"Caster{i}", me)
        sx, sy = r["x1"] + 1 - r["x0"], r["y1"] + 1 - r["y0"]
        o.scale = (sx, sy, height)
        o.location = (r["x0"] + sx / 2, -(r["y0"] + sy / 2), height / 2)
        o.visible_camera = False
        for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
            setattr(o, attr, False)                     # не отражается и не светит отражённым — только тень
        sc.collection.objects.link(o)
    return len(mp.get("roofs", []))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("map")
    ap.add_argument("--ss", type=int, default=2)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--house-h", type=float, default=3.0, help="высота коробки-тени дома, м (стены 2.4 + скат)")
    ap.add_argument("--no-shadows", action="store_true", help="без теней домов")
    a = ap.parse_args(argv)
    plan = json.loads((ROOT / "data/ground" / f"{a.map}.json").read_text())
    mp = json.loads((ROOT / "data/maps" / f"{plan['map']}.json").read_text())
    out = ROOT / "art_source/iso3d" / a.map
    out.mkdir(parents=True, exist_ok=True)
    sc, cam = setup(a, mp)
    F, mk = masks(plan, mp)
    ma = to_image("MaskA", [mk["cracked"], mk["sand"], mk["rocks"]], F)
    mb = to_image("MaskB", [mk["path"], mk["damp"], mk["ao"]], F)
    # плоскость земли с UV на всю маску
    W, H = F.nx / R, F.ny / R
    me = bpy.data.meshes.new("Ground")
    bm = bmesh.new()
    corners = [(-M, -M, 0, 1), (W - M, -M, 1, 1), (W - M, H - M, 1, 0), (-M, H - M, 0, 0)]
    vs = [bm.verts.new((u, -v, 0)) for u, v, _, _ in corners]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, (_, _, s, t) in zip(f.loops, corners):
        loop[uv].uv = (s, t)
    bm.to_mesh(me)
    bm.free()
    g = bpy.data.objects.new("Ground", me)
    me.materials.append(ground_material(ma, mb))
    sc.collection.objects.link(g)
    rng = np.random.default_rng(11)
    gx, gy = sample(F, mk["grass"] * smooth(.3, .7, F.fbm(.6)), 7, rng)
    gr = bpy.data.objects.new("Grass", grass_mesh(gx, gy, rng))
    gr.data.materials.append(simple_material("Grass", (.42, .33, .17), (.62, .52, .30), 3.0, .9, .1))
    sc.collection.objects.link(gr)
    px, py = sample(F, mk["rocks"] * .8 + mk["path"] * .04, 12, rng)
    pb = bpy.data.objects.new("Pebbles", pebble_mesh(px, py, rng))
    pb.data.materials.append(simple_material("Pebble", (.36, .30, .24), (.62, .55, .45), 6.0, .8))
    sc.collection.objects.link(pb)
    houses = 0 if a.no_shadows else shadow_casters(sc, mp, a.house_h)
    print("трава", len(gx), "камушков", len(px), "теней домов", houses)
    sc.render.filepath = str(out / "ground.png")
    bpy.ops.render.render(write_still=True)
    cells = {}
    rx, ry = sc.render.resolution_x / a.ss, sc.render.resolution_y / a.ss
    for y in range(-M, mp["h"] + M):
        for x in range(-M, mp["w"] + M):
            p = world_to_camera_view(sc, cam, Vector((x + .5, -(y + .5), 0)))
            cells[f"{x},{y}"] = [p.x * rx, (1 - p.y) * ry]
    (out / "cells.json").write_text(json.dumps({"ss": a.ss, "w": mp["w"], "h": mp["h"], "margin": M, "cells": cells}))
    print("готово", out / "ground.png", int(rx), "x", int(ry))


main()
