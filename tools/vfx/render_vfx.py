"""Эффекты боя покадрово из Blender: огонь, дым, пыль, вспышки, плазма, лазер, искры, следы взмахов.

  blender -b -P tools/vfx/render_vfx.py -- [имя …] [--out assets/fx/combat] [--preview]

Каждый эффект — объём или светящаяся геометрия, снятые ортокамерой сбоку (направление эффекта — вправо, +X;
в игре кадр поворачивается по направлению выстрела). Фон прозрачный. Выход: <out>/<имя>/NNN.png;
упаковку в лист и описание делает tools/vfx/pack_vfx.py. --preview — мало сэмплов, половина размера.
"""
import math
import os
import sys

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[ARGS.index("--out") + 1] if "--out" in ARGS else "assets/fx/combat_frames"
PREVIEW = "--preview" in ARGS
NAMES = [a for a in ARGS if not a.startswith("--") and a != OUT]


# ---------------------------------------------------------------- сцена
def reset(w, h, frames, ortho):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ANIM.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24 if PREVIEW else 96
    sc.cycles.use_denoising = True
    sc.cycles.volume_step_rate = 0.5
    sc.cycles.volume_max_steps = 256
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:
        pass
    sc.render.film_transparent = True
    sc.render.resolution_x = w // (2 if PREVIEW else 1)
    sc.render.resolution_y = h // (2 if PREVIEW else 1)
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.frame_start, sc.frame_end = 1, frames
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = ortho
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    co.location = (0, -10, 0)
    co.rotation_euler = (math.pi / 2, 0, 0)
    sc.camera = co
    return sc


def node(nt, kind, loc=(0, 0), **inputs):
    n = nt.nodes.new(kind)
    n.location = loc
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


ANIM = []   # (вход узла, [(кадр, значение), …]) — значения ставятся в render() на каждом кадре, линейно


def keyframes(socket, values):
    ANIM.append((socket, values))


def _lerp(values, f):
    for (f0, v0), (f1, v1) in zip(values, values[1:]):
        if f0 <= f <= f1:
            k = (f - f0) / (f1 - f0)
            if isinstance(v0, (tuple, list)):
                return tuple(a + (b - a) * k for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * k
    return values[-1][1]


def volume_box(name, size, loc=(0, 0, 0)):
    """Куб под объём; масштаб применён, так что координаты объекта — в метрах сцены."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    ob.data.materials.append(mat)
    return ob, nt


class G:
    """Короткая запись графа узлов: g.m("MULTIPLY", a, b), g.rng(v, a, b, c, d), g.sep(vec)…"""

    def __init__(self, nt):
        self.nt = nt

    def link(self, sock, inp):
        if isinstance(sock, (int, float)):
            inp.default_value = sock
        else:
            self.nt.links.new(sock, inp)

    def m(self, op, a, b=0.0, c=None, clamp=False):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        self.link(a, n.inputs[0])
        self.link(b, n.inputs[1])
        if c is not None:
            self.link(c, n.inputs[2])
        return n.outputs[0]

    def rng(self, v, a, b, c=0.0, d=1.0, smooth=False):
        n = self.nt.nodes.new("ShaderNodeMapRange")
        if smooth:
            n.interpolation_type = "SMOOTHSTEP"
        self.link(v, n.inputs["Value"])
        for k, x in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            self.link(x, n.inputs[k])
        return n.outputs["Result"]

    def sep(self, vec):
        n = self.nt.nodes.new("ShaderNodeSeparateXYZ")
        self.link(vec, n.inputs[0])
        return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]

    def comb(self, x, y, z):
        n = self.nt.nodes.new("ShaderNodeCombineXYZ")
        for s, i in zip((x, y, z), range(3)):
            self.link(s, n.inputs[i])
        return n.outputs[0]

    def length(self, vec):
        n = self.nt.nodes.new("ShaderNodeVectorMath")
        n.operation = "LENGTH"
        self.link(vec, n.inputs[0])
        return n.outputs["Value"]

    def noise(self, vec, scale, detail=8.0, rough=0.6, distort=0.0, w=None):
        n = self.nt.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        self.link(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = distort
        if w is not None:
            keyframes(n.inputs["W"], w)
        return n.outputs["Fac"]

    def flow(self, vec, moves):
        """Координата, по которой течёт шум: moves — [(кадр, (dx,dy,dz)), …], смещение узора за время."""
        n = self.nt.nodes.new("ShaderNodeMapping")
        self.link(vec, n.inputs["Vector"])
        keyframes(n.inputs["Location"], [(f, tuple(-v for v in d)) for f, d in moves])
        return n.outputs["Vector"]

    def ramp(self, v, stops):
        n = self.nt.nodes.new("ShaderNodeValToRGB")
        cr = n.color_ramp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, col) in zip(cr.elements, stops):
            e.position = p
            e.color = (*col, 1.0)
        self.link(v, n.inputs["Fac"])
        return n.outputs["Color"]


FIRE = [(0.0, (0.0, 0.0, 0.0)), (0.18, (0.35, 0.03, 0.0)), (0.4, (1.0, 0.22, 0.02)),
        (0.62, (1.0, 0.55, 0.08)), (0.82, (1.0, 0.85, 0.35)), (1.0, (1.0, 0.97, 0.8))]
PLASMA = [(0.0, (0.0, 0.0, 0.0)), (0.25, (0.02, 0.25, 0.04)), (0.55, (0.15, 0.9, 0.2)),
          (0.8, (0.6, 1.0, 0.55)), (1.0, (0.95, 1.0, 0.9))]


def fire_volume(nt, shape, moves, n_frames, scale=2.4, dens=30.0, emit=14.0, smoke=0.5, palette=FIRE,
                heat_pow=1.6, smoke_col=(0.06, 0.05, 0.045)):
    """Огонь: shape(g, co) → (маска 0..1, «жар формы» 0..1). Шум течёт по moves и клубится (4D W).
    Плотность — маска × шум; жар — жар формы × шум → цвет по палитре и сила свечения;
    где плотность есть, а жара мало — дым (тёмный, непрозрачный, smoke — доля)."""
    g = G(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    fco = g.flow(co, moves)
    w = [(1, 0.0), (n_frames + 1, 1.2)]
    big = g.noise(fco, scale, detail=6.0, rough=0.55, distort=0.8, w=w)
    fine = g.noise(fco, scale * 3.5, detail=4.0, rough=0.6, w=w)
    n = g.m("MULTIPLY_ADD", fine, 0.35, g.m("MULTIPLY", big, 0.75))      # 0..~1, середина ~0.55
    mask, hot = shape(g, co)
    # плотность: шум, «подрезанный» маской (на краях — только сгустки)
    d = g.rng(g.m("ADD", n, g.m("MULTIPLY", mask, 0.55)), 0.75, 1.15, 0.0, 1.0, smooth=True)
    d = g.m("MULTIPLY", d, mask)
    g.link(g.m("MULTIPLY", d, dens), vol.inputs["Density"])
    heat = g.m("MULTIPLY", g.m("POWER", hot, heat_pow), g.rng(n, 0.3, 0.85, 0.2, 1.25), clamp=True)
    heat = g.m("MULTIPLY", heat, g.rng(d, 0.0, 0.35, 0.0, 1.0))
    g.link(g.ramp(heat, palette), vol.inputs["Emission Color"])
    g.link(g.m("MULTIPLY", g.m("POWER", heat, 1.3), emit), vol.inputs["Emission Strength"])
    vol.inputs["Color"].default_value = (*smoke_col, 1.0)
    vol.inputs["Absorption Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    if not smoke:
        # без дыма холодные места прозрачны: плотность × жар
        g.link(g.m("MULTIPLY", g.m("MULTIPLY", d, g.rng(heat, 0.05, 0.4)), dens), vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return g


def jet_shape(x0, x1, r0, r1, rise):
    """Струя вдоль X от x0 к x1: радиус r0 → r1, к концу поднимается на rise; жар — у оси и в начале."""
    def make(g, co):
        x, y, z = g.sep(co)
        t = g.rng(x, x0, x1)
        r = g.rng(t, 0.0, 1.0, r0, r1)
        zc = g.m("SUBTRACT", z, g.m("MULTIPLY", g.m("POWER", t, 2.0), rise))
        rr = g.m("DIVIDE", g.length(g.comb(0.0, y, zc)), r)
        body = g.rng(rr, 1.0, 0.45, smooth=True)
        start = g.rng(t, 0.0, 0.06, smooth=True)
        end = g.rng(t, 1.0, 0.72, smooth=True)
        mask = g.m("MULTIPLY", g.m("MULTIPLY", body, start), end)
        hot = g.m("MULTIPLY", g.rng(rr, 0.9, 0.0), g.rng(t, 1.0, 0.25, 0.25, 1.0))
        return mask, hot
    return make


def flame_shape(r, h):
    """Пламя на земле (основание z=0): широкое внизу, сужается к вершине h; жар — внизу и в середине."""
    def make(g, co):
        x, y, z = g.sep(co)
        t = g.rng(z, -0.05, h)
        rad = g.m("MULTIPLY", r, g.m("POWER", g.rng(t, 0.0, 1.0, 1.0, 0.0), 0.7))
        rad = g.m("MAXIMUM", rad, 0.02)
        rr = g.m("DIVIDE", g.length(g.comb(x, y, 0.0)), rad)
        body = g.rng(rr, 1.0, 0.35, smooth=True)
        base = g.rng(z, -0.05, 0.12, smooth=True)
        mask = g.m("MULTIPLY", body, base)
        hot = g.m("MULTIPLY", g.rng(rr, 1.0, 0.0), g.rng(t, 0.9, 0.1, 0.2, 1.0))
        return mask, hot
    return make


def render(name):
    sc = bpy.context.scene
    path = os.path.join(OUT, name)
    os.makedirs(path, exist_ok=True)
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        for sock, vals in ANIM:
            sock.default_value = _lerp(vals, f)
        sc.render.filepath = os.path.join(path, f"{f - 1:03d}.png")
        bpy.ops.render.render(write_still=True)
    print("VFX", name, sc.frame_end, "кадров")


# ---------------------------------------------------------------- эффекты
def flame_jet():
    """Струя огнемёта: ствол слева (x=-2), цель справа (x=2); течёт, расширяется, к концу поднимается; цикл."""
    n = 24
    reset(384, 160, n, 4.4)
    volume_box("jet", (4.4, 1.8, 1.9), (0, 0, 0.1))
    fire_volume(bpy.data.materials["jet"].node_tree,
                jet_shape(-2.0, 2.0, 0.07, 0.62, 0.35), [(1, (0, 0, 0)), (n + 1, (4.5, 0, 0.6))], n,
                scale=1.6, dens=40.0, emit=16.0)
    render("flame_jet")


def fire_burst():
    """Пламя на цели: языки вверх; цикл."""
    n = 24
    reset(192, 224, n, 2.6)
    cam = bpy.context.scene.camera
    cam.location.z = 0.95
    volume_box("burst", (1.6, 1.6, 2.4), (0, 0, 1.15))
    fire_volume(bpy.data.materials["burst"].node_tree, flame_shape(0.62, 2.1),
                [(1, (0, 0, 0)), (n + 1, (0, 0, 3.0))], n, scale=2.2, dens=40.0, emit=16.0)
    render("fire_burst")


EFFECTS = {"flame_jet": flame_jet, "fire_burst": fire_burst}

if __name__ == "__main__":
    for nm in NAMES or list(EFFECTS):
        EFFECTS[nm]()
