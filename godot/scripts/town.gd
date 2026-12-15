extends Node3D
## Город из карты игры (godot/data/maps/<id>.json, tools/godot/export_map.py): клетка = 1 м.
## Оси: x карты → +X, y карты → +Z. Зритель — с юго-востока (ближние стены — южная и восточная).

@export var map_id := "town"
@export var city := "fifteen"

const ActorScript := preload("res://scripts/actor.gd")
const WALL_H := 2.4
const GROUND := {   # код клетки → цвет
	"s": Color("a3845a"), "t": Color("8a6f50"), "c": Color("6e5c48"), "g": Color("7a7444"),
	"d": Color("7e6448"), "a": Color("46423d"), "q": Color("847866"), "h": Color("5f5242"), "v": Color("4d5a5c"),
}
const GROUND_TINT := {   # поправка цвета текстур под гамму: выцветшая охра пустоши
	"s": Color(1.08, 0.98, 0.84), "t": Color(0.95, 0.85, 0.72), "a": Color(0.9, 0.88, 0.85),
	"c": Color(0.95, 0.9, 0.82), "g": Color(0.92, 0.95, 0.7), "d": Color(1.02, 0.94, 0.82),
	"q": Color(1.05, 0.98, 0.9), "h": Color(0.9, 0.8, 0.68), "v": Color(0.8, 0.85, 0.85),
}
const STYLE := {   # mode: 0 кирпич, 1 доски, 2 бетон, 3 профнастил (surface.gdshader)
	"brick": {"wall": Color("8e5038"), "roof": Color("6b6660"), "t": 0.45, "m": 0, "rm": 3},
	"planks": {"wall": Color("7d6247"), "roof": Color("6f675c"), "t": 0.3, "m": 1, "rm": 3},
	"concrete": {"wall": Color("948c80"), "roof": Color("6e6a62"), "t": 0.45, "m": 2, "rm": 2},
	"metal": {"wall": Color("7a7266"), "roof": Color("6a5f55"), "t": 0.25, "m": 3, "rm": 3},
}
const SHUTTERS := [Color("4f7a78"), Color("8a3b2e"), Color("b08a3e"), Color("44607e"), Color("6b7a4a")]
const SurfaceShader := preload("res://scripts/surface.gdshader")
var grit_tex: NoiseTexture2D

var data: Dictionary
var W := 0
var H := 0
var astar := AStarGrid2D.new()
var blocked := {}
var houses := []          # {rect, roof, near:[], far:[], cut}
var player: Node3D
var cam: Camera3D
var cam_target := Vector3.ZERO
var zoom := 16.0
var hud: Label
var mats := {}
var flags := {}           # для замеров: --noshadow --nossao --noprops --noactors
var pnt := {}             # нарисованный режим (--painted=res://painted/<имя>): фон картинкой, каркас невидим
var pnt_bg: ShaderMaterial
var pnt_occ: ShaderMaterial
var pnt_solid: ShaderMaterial
var pnt_halo: ShaderMaterial
var big: Array[Dictionary] = []       # крупные перекрытия: сетка треугольников для проверки «закрыт ли герой»
var pnt_prop: ShaderMaterial   # предмет: прячет героя только там, где на картине нарисовано препятствие
var pnt_fade := 0.0
# мозаика: кадры одной камеры и масштаба лежат на общем полотне, камера — окно на нём (painted_pipeline.md)
var pic_size := Vector2(1600, 900)   # полотно, px
var pic_k := 75.0                    # px полотна на метр
var pic_c := Vector3.ZERO            # точка мира, которая проецируется в середину полотна
var pic_cover: Image                 # 1/16 полотна: 1 — нарисовано, 0 — пусто
var pic_obj: Image                   # 1/16 полотна: 1 — есть маска предметов; без неё предметы ставит каркас
var pnt_signs := []                  # дома сцены: номер в маске (G) = индекс
var pnt_fades := PackedFloat32Array()
var cam_table := PackedVector2Array()  # герой (сетка CAM_G px) → центр кадра камеры
var cam_table_for := Vector2.ZERO
var cam_tables := {}                  # посчитанные масштабы: вид → таблица
var cam_job := -1                     # фоновый расчёт таблицы для нового масштаба
var cam_free := Vector2.INF      # --crowd: камера стоит над куском, а не за героем
var cam_px := Vector2.INF            # центр кадра сейчас, px полотна
var obj_on := false           # у локации есть маска предметов с картины (sheet.obj)
var blk_aabbs: Array[AABB] = []   # всё, что мешает ходить: за этим пол может быть закрыт картинкой законно
var obj_cells := {}           # клетки, занятые по картине (на --showgrid — жёлтые)
const Sheet := preload("res://scripts/sheet.gd")
var sheet: Sheet              # полотно кусками: сюда вклеиваются «открытые» заплатки
var pnt_imgs := {}            # слои полотна целиком — только пока собирается мозаика
var leaves: Array[Node3D] = []  # закрытые створки из dress ("shot")
var conts := []               # контейнеры сцены ("containers" в painted/<имя>.json)
var cont_hover = null         # контейнер под курсором
var cont_go = null            # к какому контейнеру идёт герой
var cont_cell := Vector2i.ZERO
var doors := []               # двери сцены ("doors" в painted/<имя>.json): закрытая перекрывает проём
var door_then = null          # куда герой идёт после того, как откроет дверь: [клетка, бегом]
var inventory := {}           # предмет → сколько (окно инвентаря — позже)
var ui_layer: CanvasLayer
var loot_box: Control
var tip: Label
var msg := ""
var msg_t := 0.0
var sfx: AudioStreamPlayer


func arg(name: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with(name + "="):
			return a.substr(name.length() + 1)
	return ""


# переходы между сценами («to» у люка: {scene, start}): живут дольше сцены
static var trip := {}         # куда пришли: {scene, start: [x, z] м}
static var world := {}        # сцена → id контейнера или двери → {loot, opened, searched}
static var bag := {}          # рюкзак
var dry_trip := {}
var story: Node            # разговоры, терминалы, замки люков (story.gd)
var toast: Label
var exits: Node3D          # цветные выходы на земле (exits.gd)


func scene_path() -> String:
	return "res://painted/" + str(trip.scene) if not trip.is_empty() else arg("--painted")


func _travel(to: Dictionary) -> void:
	if flags.has("--opentest"):      # щелчковый тест остаётся на сцене
		dry_trip = to
		return
	var st := {}
	for c in conts + doors:
		st[c.id] = {"loot": c.get("loot", {}), "opened": c.get("opened", false), "searched": c.get("searched", false)}
	world[scene_path().get_file()] = st
	bag = inventory
	set_process_unhandled_input(false)
	cont_go = null
	var fade := ColorRect.new()
	fade.color = Color(0, 0, 0, 0)
	fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui_layer.add_child(fade)
	var tw := create_tween()
	tw.tween_property(fade, "color:a", 1.0, 0.35)
	await tw.finished
	trip = to
	if not is_inside_tree():
		return
	print("ПЕРЕХОД → ", to.scene)
	get_tree().reload_current_scene()


func _ready() -> void:
	var pp := scene_path()
	if pp != "":
		pnt = JSON.parse_string(FileAccess.get_file_as_string(pp + ".json"))
		pnt.dir = pp.get_base_dir() + "/"
		map_id = pnt.get("map", map_id)       # подвалы — свои карты
	if arg("--map") != "":
		map_id = arg("--map")
	data = JSON.parse_string(FileAccess.get_file_as_string("res://data/maps/%s.json" % map_id))
	for a in OS.get_cmdline_user_args():
		flags[a] = true
	W = int(data.w)
	H = int(data.h)
	_env()
	_ground()
	_houses()
	var n0 := get_child_count()
	_props()
	for i in range(n0, get_child_count()):
		get_child(i).set_meta("prop", true)    # предметы: в режиме props3d рисуются 3D поверх картинки
	_grid()
	_actors()
	_camera()
	if flags.has("--cutall") or (data.get("indoor", false) and not data.get("rooms", false)):        # снимок каркаса «без крыш»; комнаты режутся по одной
		for h in houses:
			_cut(h, true)
	if flags.has("--tallwalls"):      # снимок «стены в полный рост, крыш нет» — для картины высоких стен (school_paint.py)
		for h in houses:
			if h.has("roof"):
				h.roof.visible = false
	if arg("--cut") != "":           # --cut=ВЫВЕСКА — вскрыть только дом сцены, соседи под крышами
		for h in houses:
			if arg("--cut").split("|").has(str(h.sign)):
				_cut(h, true)
	if flags.has("--bare"):          # снимок «без стен»: что видно в ореоле за стеной
		for h in houses:
			_cut(h, true)
			if h.get("glb", false):
				for s2 in h.far + h.near:
					s2.set_instance_shader_parameter("cut_y", 0.06)
	if arg("--maskshot") != "":
		_mask_mode(arg("--maskshot"))
	if not pnt.is_empty():
		_painted_setup()
	hud = Label.new()
	hud.position = Vector2(10, 10)
	hud.add_theme_color_override("font_color", Color.WHITE)
	hud.add_theme_color_override("font_outline_color", Color.BLACK)
	hud.add_theme_constant_override("outline_size", 4)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot="):
			_shot(a.substr(7))
		if a == "--facing":
			_facing_report()
	var ui := CanvasLayer.new()
	ui.add_child(hud)
	add_child(ui)
	ui_layer = ui


# --- мир -------------------------------------------------------------------

func _env() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_color = Color("fff0d6")
	sun.light_energy = 1.0
	sun.shadow_enabled = not flags.has("--noshadow")
	sun.directional_shadow_max_distance = 60
	add_child(sun)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("2a2520")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("c9b79a")
	env.ambient_light_energy = 0.4
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.85
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.85
	env.adjustment_contrast = 1.05
	env.ssao_enabled = not flags.has("--nossao")
	env.ssao_radius = 0.8
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	if data.get("indoor", false):           # подвал: вокруг чернота, свет от своих ламп [x, высота, z, сила]
		env.background_color = Color.BLACK
		sun.light_energy = 0.45
		env.ambient_light_energy = 0.55
		for q in data.get("lamps", []):
			var l := OmniLight3D.new()
			l.position = Vector3(q[0], q[1], q[2])
			l.omni_range = 6.0
			l.light_energy = float(q[3]) if pnt.is_empty() else 0.0
			l.light_color = Color("ffc27a")
			l.shadow_enabled = true
			add_child(l)


func mat(c: Color, rough := 0.9) -> StandardMaterial3D:
	var k := c.to_html() + str(rough)
	if mats.has(k):
		return mats[k]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	mats[k] = m
	return m


func _ground() -> void:
	if data.get("indoor", false):
		return
	# земля: текстуры Poly Haven по коду клетки (godot/data/ground_tex.json), слои массива текстур
	var codes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/ground_tex.json"))
	var order := codes.keys()
	var layers: Array[Image] = []
	for k in order:
		var im: Image = (load("res://assets/ground/%s.jpg" % codes[k]) as Texture2D).get_image()
		if im.is_compressed():
			im.decompress()
		im.convert(Image.FORMAT_RGB8)
		im.resize(1024, 1024)
		im.generate_mipmaps()
		layers.append(im)
	var arr := Texture2DArray.new()
	arr.create_from_images(layers)
	var img := Image.create(W, H, false, Image.FORMAT_R8)
	var ground: Array = data.ground
	for y in H:
		var row: String = ground[y]
		for x in W:
			var i := order.find(row[x])
			img.set_pixel(x, y, Color8(max(i, 0), 0, 0))
	var tex := ImageTexture.create_from_image(img)
	var tint := PackedColorArray()
	for k in order:
		tint.append(GROUND_TINT.get(k, Color.WHITE))
	var sh := Shader.new()
	sh.code = """
shader_type spatial;
uniform sampler2D cells : filter_nearest;
uniform sampler2DArray layers : filter_linear_mipmap_anisotropic, repeat_enable, source_color;
uniform sampler2D grit : repeat_enable, filter_linear_mipmap;
uniform vec3 tints[16];
uniform vec2 size;
varying vec2 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz; }
// выборка без повтора (приём И. Килеса): медленный шум выбирает один из 8 случайных
// сдвигов текстуры, соседние варианты плавно сливаются — одинаковые заплатки не идут строем
vec3 notile(vec2 uv, float i, float k) {
	vec2 dx = dFdx(uv), dy = dFdy(uv);
	float l = k * 8.0;
	float ia = floor(l);
	float f = fract(l);
	vec2 oa = sin(vec2(3.0, 7.0) * ia);
	vec2 ob = sin(vec2(3.0, 7.0) * (ia + 1.0));
	vec3 ca = textureGrad(layers, vec3(uv + oa, i), dx, dy).rgb;
	vec3 cb = textureGrad(layers, vec3(uv + ob, i), dx, dy).rgb;
	float s = dot(ca - cb, vec3(1.0));
	return mix(ca, cb, smoothstep(0.2, 0.8, f - 0.1 * s));
}
vec3 layer(vec2 cell_uv) {
	float i = floor(texture(cells, cell_uv).r * 255.0 + 0.5);
	int ii = int(i);
	// текстура на 3 м, вторая выборка крупнее и под углом; обе без повтора
	float k = texture(grit, wpos * 0.045).r;
	vec3 a = notile(wpos / 3.0, i, k);
	vec2 r = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * wpos / 7.0;
	vec3 b = notile(r, i, fract(k * 3.7));
	return mix(a, b, 0.35) * tints[ii];
}
void fragment() {
	// грунты переходят друг в друга на метр-полтора, крошка крупнее — раньше. Резкий рваный край давал
	// «камуфляж», который нейросеть послушно перерисовывала (замечание автора 14.12 про мультяшность)
	float n = texture(grit, wpos * 0.13).r;
	float n2 = texture(grit, wpos * 0.13 + 7.3).r;
	vec2 q = wpos + (vec2(n, n2) - 0.5) * 1.6;
	vec2 c0 = floor(q) + 0.5;
	vec3 sum = vec3(0.0);
	float wsum = 0.0;
	for (int y = -2; y <= 2; y++) {
		for (int x = -2; x <= 2; x++) {
			vec2 cc = c0 + vec2(float(x), float(y));
			float d = length(q - cc);
			float w = max(0.0, 1.0 - d / 2.0);
			if (w > 0.0) {
				vec3 t = layer(clamp(cc, vec2(0.5), size - 0.5) / size);
				w = w * w * w * (0.35 + dot(t, vec3(0.8)));
				sum += t * w;
				wsum += w;
			}
		}
	}
	vec3 c = sum / wsum;
	// выцветшая охра: текстуры Poly Haven сочнее нашей гаммы
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	c = mix(vec3(l), c, 0.62);
	float macro = texture(grit, wpos * 0.02).r;
	c *= 0.85 + 0.3 * macro;
	ALBEDO = c;
	ROUGHNESS = 0.95;
}
"""
	var noise := NoiseTexture2D.new()
	noise.width = 512
	noise.height = 512
	noise.seamless = true
	var fn := FastNoiseLite.new()
	fn.frequency = 0.02
	noise.noise = fn
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("cells", tex)
	m.set_shader_parameter("layers", arr)
	m.set_shader_parameter("grit", noise)
	m.set_shader_parameter("size", Vector2(W, H))
	var tv := PackedVector3Array()
	for c in tint:
		tv.append(Vector3(c.r, c.g, c.b))
	while tv.size() < 16:
		tv.append(Vector3.ONE)
	m.set_shader_parameter("tints", tv)
	var pm := PlaneMesh.new()
	pm.size = Vector2(W, H)
	var mi := MeshInstance3D.new()
	mi.mesh = pm
	mi.material_override = m
	mi.position = Vector3(W / 2.0, 0, H / 2.0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.set_meta("ground", true)
	add_child(mi)


func surf(c: Color, mode: int, wear := 0.5) -> ShaderMaterial:
	var k := "s%s%d%.2f" % [c.to_html(), mode, wear]
	if mats.has(k):
		return mats[k]
	if grit_tex == null:
		grit_tex = NoiseTexture2D.new()
		grit_tex.width = 256
		grit_tex.height = 256
		grit_tex.seamless = true
		var fn := FastNoiseLite.new()
		fn.frequency = 0.03
		fn.fractal_octaves = 4
		grit_tex.noise = fn
	var m := ShaderMaterial.new()
	m.shader = SurfaceShader
	m.set_shader_parameter("tint", c)
	m.set_shader_parameter("mode", mode)
	m.set_shader_parameter("wear", wear)
	m.set_shader_parameter("grit", grit_tex)
	mats[k] = m
	return m


func box(size: Vector3, at: Vector3, c: Color, parent: Node = self) -> MeshInstance3D:
	var bm := BoxMesh.new()
	bm.size = size
	var mi := MeshInstance3D.new()
	mi.mesh = bm
	mi.material_override = mat(c)
	mi.position = at
	parent.add_child(mi)
	return mi


func cyl(r: float, h: float, at: Vector3, c: Color, parent: Node = self) -> MeshInstance3D:
	var cm := CylinderMesh.new()
	cm.top_radius = r
	cm.bottom_radius = r
	cm.height = h
	cm.radial_segments = 12
	var mi := MeshInstance3D.new()
	mi.mesh = cm
	mi.material_override = mat(c)
	mi.position = at + Vector3(0, h / 2, 0)
	parent.add_child(mi)
	return mi


# --- дома ------------------------------------------------------------------

func _is_wall(n: String) -> bool:
	return n.begins_with("wall_") or n.begins_with("vwall_")


func _houses() -> void:
	var wall_cells := {}
	for p in data.props:
		if _is_wall(p.n):
			for i in int(p.fw):
				for j in int(p.fh):
					wall_cells[Vector2i(int(p.x) + i, int(p.y) + j)] = p.n
	var built := _built_houses()
	for r in data.roofs:
		var x0 := int(r.x0); var x1 := int(r.x1); var y0 := int(r.y0); var y1 := int(r.y1)
		var st: Dictionary = STYLE.get(r.style, STYLE.planks)
		var house := {"rect": Rect2i(x0, y0, x1 - x0 + 1, y1 - y0 + 1), "near": [], "far": [], "near_win": [], "cut": false, "sign": str(r.get("sign", ""))}
		if built.has(str(r.get("sign"))):
			_glb_house(house, built[str(r.get("sign"))], Vector3(x0, 0, y0))
			houses.append(house)
			continue
		var root := Node3D.new()
		add_child(root)
		# стороны: север и запад — дальние, юг и восток — ближние
		for side in [["n", true], ["s", false], ["w", true], ["e", false]]:
			var cells := []
			if side[0] in ["n", "s"]:
				var yy := y0 if side[0] == "n" else y1
				for x in range(x0, x1 + 1):
					cells.append(wall_cells.has(Vector2i(x, yy)))
			else:
				var xx := x0 if side[0] == "w" else x1
				for y in range(y0, y1 + 1):
					cells.append(wall_cells.has(Vector2i(xx, y)))
			var i := 0
			while i < cells.size():
				if not cells[i]:
					i += 1
					continue
				var k := i
				while k < cells.size() and cells[k]:
					k += 1
				var seg := Node3D.new()
				root.add_child(seg)
				var t: float = st.t
				var size: Vector3
				var at: Vector3
				if side[0] in ["n", "s"]:
					var z := (y0 if side[0] == "n" else y1) + 0.5
					size = Vector3(k - i, 1, t)
					at = Vector3(x0 + (i + k) / 2.0, 0.5, z)
				else:
					var x := (x0 if side[0] == "w" else x1) + 0.5
					size = Vector3(t, 1, k - i)
					at = Vector3(x, 0.5, y0 + (i + k) / 2.0)
				box(size, at, st.wall, seg).material_override = surf(st.wall, st.m)
				# цоколь: бетон по низу — дом стоит на земле, а не воткнут в неё
				box(size + Vector3(0.06, -0.88, 0.06), at + Vector3(0, -0.44, 0), Color("6a625a"), seg).material_override = surf(Color("6a625a"), 2)
				seg.scale.y = WALL_H
				_windows(house, root, side[0], i, k, x0, y0, x1, y1, t, int(r.seed))
				if side[1]:
					house.far.append(seg)
				else:
					house.near.append(seg)
				i = k
		# пол: доски в деревянных и кирпичных домах, бетон — в остальных
		var fl := box(Vector3(x1 - x0 + 1, 0.04, y1 - y0 + 1), Vector3((x0 + x1 + 1) / 2.0, 0.02, (y0 + y1 + 1) / 2.0), Color("6b5440"), root)
		fl.material_override = surf(Color("6b5440") if r.style in ["planks", "brick"] else Color("77726a"), 1 if r.style in ["planks", "brick"] else 2, 0.6)
		# крыша: плита с выносом и конёк для дерева/кирпича
		var roof := Node3D.new()
		root.add_child(roof)
		var cx := (x0 + x1 + 1) / 2.0
		var cz := (y0 + y1 + 1) / 2.0
		var rw := x1 - x0 + 1.6
		var rd := y1 - y0 + 1.6
		box(Vector3(rw, 0.25, rd), Vector3(cx, WALL_H + 0.12, cz), st.roof, roof).material_override = surf(st.roof, st.rm, 0.8)
		var rng := RandomNumberGenerator.new()
		rng.seed = int(r.seed)
		if r.style in ["planks", "brick"]:
			var pr := PrismMesh.new()
			pr.size = Vector3(rd, 1.4, rw)
			var mi := MeshInstance3D.new()
			mi.mesh = pr
			mi.material_override = surf(Color(st.roof).darkened(0.1), st.rm, 0.9)
			if r.style == "brick":
				box(Vector3(0.6, 1.6, 0.6), Vector3(x0 + 2.5, WALL_H + 1.0, cz - 1.0), st.wall, roof).material_override = surf(st.wall, 0)
			mi.position = Vector3(cx, WALL_H + 0.25 + 0.7, cz)
			mi.rotation_degrees.y = 90
			roof.add_child(mi)
		else:
			box(Vector3(rw - 0.2, 0.18, 0.18), Vector3(cx, WALL_H + 0.34, y0 + 0.4), Color(st.roof).darkened(0.2), roof)
			# бочки на плоских крышах — запас воды, как во всём городе
			for b in rng.randi_range(1, 3):
				var bx := rng.randf_range(x0 + 1.5, x1 - 0.5)
				var bz := rng.randf_range(y0 + 1.5, y1 - 0.5)
				cyl(0.4, 1.0, Vector3(bx, WALL_H + 0.25, bz), Color("6d4a32"), roof).material_override = surf(Color("6d4a32"), 3, 0.9)
		if r.get("sign"):
			var lab := Label3D.new()
			lab.text = r.sign
			lab.font_size = 96
			lab.pixel_size = 0.006
			lab.modulate = Color("e8d9b0")
			lab.outline_modulate = Color("2a1d12")
			lab.position = Vector3(cx, WALL_H - 0.3, y1 + 0.5 + float(st.t) / 2 + 0.03)
			lab.font_size = 64
			roof.add_child(lab)
		house.roof = roof
		house.root = root
		houses.append(house)


func _windows(house: Dictionary, root: Node3D, side: String, i: int, k: int, x0: int, y0: int, x1: int, y1: int, t: float, seed: int) -> void:
	# окна через ~3 м, не у краёв участка стены; ставни крашеные, наружу
	var L := k - i
	if L < 3 or data.get("indoor", false):
		return
	var n := int((L - 1) / 3.0)
	var out: Vector3 = {"n": Vector3(0, 0, -1), "s": Vector3(0, 0, 1), "w": Vector3(-1, 0, 0), "e": Vector3(1, 0, 0)}[side]
	var along := Vector3(1, 0, 0) if side in ["n", "s"] else Vector3(0, 0, 1)
	var base := Vector3(x0, 0, y0 + 0.5) if side == "n" else (Vector3(x0, 0, y1 + 0.5) if side == "s" else (Vector3(x0 + 0.5, 0, y0) if side == "w" else Vector3(x1 + 0.5, 0, y0)))
	var sh: Color = SHUTTERS[abs(seed) % SHUTTERS.size()]
	for j in n:
		var u := i + (j + 1) * L / float(n + 1)
		var c := base + along * u + Vector3(0, 1.28, 0)
		var win := Node3D.new()
		root.add_child(win)
		var sz := along * 0.9 + Vector3(0, 0.76, 0) + (Vector3(1, 0, 1) - along) * (t + 0.04)
		box(sz, c, Color("1d1a17"), win)
		var fr := box(sz + along * 0.12 + Vector3(0, 0.12, 0) - (Vector3(1, 0, 1) - along) * 0.02, c, Color("b9ab92"), win)
		fr.material_override = surf(Color("b9ab92"), 1)
		fr.scale = Vector3.ONE
		box(sz * 0.98, c, Color("1d1a17"), win).material_override = mat(Color("231f1b"), 0.3)
		for sgn in [-1, 1]:
			var s2 := box(along * 0.45 + Vector3(0, 0.82, 0) + (Vector3(1, 0, 1) - along) * 0.05,
				c + along * sgn * 0.72 + out * (t / 2 + 0.05), sh, win)
			s2.material_override = surf(sh, 1, 0.7)
		if side in ["s", "e"]:
			house.near_win.append(win)


const HouseShader := preload("res://scripts/house_cut.gdshader")
var house_mats := {}


func _built_houses() -> Dictionary:
	# дома из tools/godot/shanty.py: godot/houses/<карта>/<имя>.glb + .json с вывеской
	var out := {}
	var dir := "res://houses/%s/" % map_id
	if not DirAccess.dir_exists_absolute(dir):
		return out
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".json"):
			var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + f))
			out[str(j.get("sign"))] = dir + f.get_basename() + ".glb"
	return out


func _house_mat(src: Material) -> ShaderMaterial:
	if house_mats.has(src):
		return house_mats[src]
	var m := ShaderMaterial.new()
	m.shader = HouseShader
	if src is BaseMaterial3D:
		var b: BaseMaterial3D = src
		m.set_shader_parameter("albedo_color", b.albedo_color)
		if b.albedo_texture:
			m.set_shader_parameter("albedo_tex", b.albedo_texture)
			m.set_shader_parameter("has_albedo", true)
		if b.roughness_texture:
			m.set_shader_parameter("orm_tex", b.roughness_texture)
			m.set_shader_parameter("has_orm", true)
		m.set_shader_parameter("roughness", b.roughness)
		if b.normal_enabled and b.normal_texture:
			m.set_shader_parameter("normal_tex", b.normal_texture)
			m.set_shader_parameter("has_normal", true)
	house_mats[src] = m
	return m


func _glb_house(house: Dictionary, path: String, at: Vector3) -> void:
	var inst: Node3D = load(path).instantiate()
	inst.position = at
	add_child(inst)
	house.glb = true
	house.roof_parts = []
	house.far = []
	house.near = []
	_walk_house(inst, house)
	house.roof = inst   # совместимость: видимость крыши — по частям


func _walk_house(n: Node, house: Dictionary) -> void:
	if n is MeshInstance3D:
		var mi: MeshInstance3D = n
		for i in mi.mesh.get_surface_count():
			var src := mi.get_active_material(i)
			mi.set_surface_override_material(i, _house_mat(src))
		var nm := String(mi.name)
		var p := mi.get_parent()
		if p and not (p is MeshInstance3D) and p.name != "" and nm.begins_with("Mesh"):
			nm = String(p.name)
		if nm.begins_with("roof"):
			# Внутри сначала проверяем сплошной настил, затем мелкие треугольники жести.
			if nm.begins_with("roof_deck"):
				house.roof_parts.push_front(mi)
				var deck: AABB = mi.global_transform * mi.get_aabb()
				house.ceiling = Rect2(deck.position.x, deck.position.z, deck.size.x, deck.size.z)
			else:
				house.roof_parts.append(mi)
		elif nm.begins_with("far"):
			house.far.append(mi)
		elif nm.begins_with("near"):
			house.near.append(mi)
	for c in n.get_children():
		_walk_house(c, house)


func _under_roof(h: Dictionary, p: Vector3) -> bool:
	# «внутри» — клетка под крышей этого дома, со всех сторон (хотя бы с 3 из 4)
	# огороженная стенами/вещами раньше, чем кончится крыша: дверь даёт одну щель,
	# а свес крыши снаружи — три. Считается один раз (по треугольникам 3D-крыши и сетке ходьбы)
	if data.get("indoor", false):
		return h.rect.has_point(map_cell(p)) if data.get("rooms", false) else true
	if not h.get("glb", false):
		return h.rect.grow(-1).has_point(map_cell(p))
	if not h.has("inside"):
		h.inside = _inside_cells(h)
	return h.inside.has(cell_of(p))


func _inside_cells(h: Dictionary) -> Dictionary:
	# каждый треугольник крыши отмечает клетки под собой; «под крышей» — накрыты и клетка, и точки в 0.35 м вокруг
	var t0 := Time.get_ticks_msec()
	var offs := [Vector2.ZERO, Vector2(0.35, 0), Vector2(-0.35, 0), Vector2(0, 0.35), Vector2(0, -0.35)]
	var bits := {}
	for mi in h.roof_parts:
		var xf: Transform3D = mi.global_transform
		var fs: PackedVector3Array = mi.mesh.get_faces()
		for i in range(0, fs.size(), 3):
			var p := PackedVector2Array()
			for k in 3:
				var w: Vector3 = xf * fs[i + k]
				p.append(Vector2(w.x, w.z))
			var lo := p[0].min(p[1]).min(p[2])
			var hi := p[0].max(p[1]).max(p[2])
			for o in offs.size():
				var m0: Vector2 = ((lo - offs[o]) / CELL - Vector2(0.5, 0.5)).ceil()
				var m1: Vector2 = ((hi - offs[o]) / CELL - Vector2(0.5, 0.5)).floor()
				for x in range(int(m0.x), int(m1.x) + 1):
					for z in range(int(m0.y), int(m1.y) + 1):
						var c := Vector2i(x, z)
						var was: int = bits.get(c, 0)
						if was & (1 << o):
							continue
						if Geometry2D.point_is_inside_triangle((Vector2(c) + Vector2(0.5, 0.5)) * CELL + offs[o], p[0], p[1], p[2]):
							bits[c] = was | (1 << o)
	var under := {}
	for c in bits:
		if bits[c] == 31:
			under[c] = true
	var res := {}
	for c in under:
		if not walkable(c):
			continue
		# У наружной стены ящики могут замкнуть свес с трёх сторон.
		# Учитываем их в лучах, но герой должен стоять под самим настилом.
		if h.has("ceiling") and not h.ceiling.grow(-0.35).has_point((Vector2(c) + Vector2(0.5, 0.5)) * CELL):
			continue
		var closed := 0
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var k: Vector2i = c + d
			while under.has(k) and walkable(k):
				k += d
			if under.has(k):   # упёрлись в стену/вещь, а не в край крыши
				closed += 1
		if closed >= 3:
			res[c] = true
	# порог и дверной проём — ещё улица: срезаем 0.75 м от свободных уличных клеток
	# (у стен срезать нечего — стена занята, отступ съедает только проёмы)
	for it in int(ceil(0.75 / CELL)):
		var cut := []
		for c in res:
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1)]:
				var k: Vector2i = c + d
				if walkable(k) and not res.has(k):
					cut.append(c)
					break
		for c in cut:
			res.erase(c)
	# дыра в крыше посреди комнаты — тоже «внутри»: пятно свободных клеток, не выходящее за стены дома
	var box := Rect2(h.rect)
	var seen := {}
	for x in range(int(box.position.x / CELL), int(box.end.x / CELL)):
		for z in range(int(box.position.y / CELL), int(box.end.y / CELL)):
			var c0 := Vector2i(x, z)
			if seen.has(c0) or res.has(c0) or not walkable(c0):
				continue
			var spot: Array[Vector2i] = [c0]
			var street := false
			seen[c0] = true
			var i := 0
			while i < spot.size():
				for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var k: Vector2i = spot[i] + d
					if seen.has(k) or res.has(k) or not walkable(k):
						continue
					if not box.has_point((Vector2(k) + Vector2(0.5, 0.5)) * CELL):
						street = true
						continue
					seen[k] = true
					spot.append(k)
				i += 1
			if not street:
				for c in spot:
					res[c] = true
	print("ВНУТРИ %s: %d клеток, %d мс" % [h.sign, res.size(), Time.get_ticks_msec() - t0])
	return res


func _cut(house: Dictionary, on: bool) -> void:
	if house.cut == on:
		return
	house.cut = on
	if house.get("glb", false):
		for r in house.roof_parts:
			r.visible = not on
		for t in house.get("tall", []):
			t.visible = on
		for s in house.far:
			s.set_instance_shader_parameter("cut_y", float(pnt.get("walls", {}).get(house.sign, 1.8)) if on else 100.0)   # walls — где стены нарисованы выше каркаса
		for s in house.near:
			s.set_instance_shader_parameter("cut_y", (0.9 if pnt.is_empty() else 1.0) if on else 100.0)
		return
	house.roof.visible = not on
	for w in house.near_win:
		w.visible = not on
	if arg("--shot") != "" or not pnt.is_empty():     # снимку и нарисованному городу — сразу: плавная стена попадала в кадр недорезанной
		for s in house.far:
			s.scale.y = 1.8 if on else WALL_H
		for s in house.near:
			s.scale.y = (0.5 if data.get("indoor", false) else 0.9) if on else WALL_H   # подвал весь внутри: передние стены ниже
		return
	var tw := create_tween().set_parallel(true)
	for s in house.far:
		tw.tween_property(s, "scale:y", 1.8 if on else WALL_H, 0.25)
	for s in house.near:
		tw.tween_property(s, "scale:y", 0.9 if on else WALL_H, 0.25)


# --- вещи: болванки по смыслу имени (пока нет моделей) ------------------------

func _has(n: String, keys: Array) -> bool:
	for k in keys:
		if k in n:
			return true
	return false


var rules := []           # [RegEx, id модели]
var models := {}          # id → {scene, aabb}


func _load_rules() -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/prop_models.json"))
	for r in j.rules:
		var re := RegEx.new()
		re.compile(r[0])
		rules.append([re, r[1]])


func _model_for(n: String) -> String:
	for r in rules:
		if r[0].search(n):
			return r[1]
	return ""


func _aabb(n: Node, xf := Transform3D.IDENTITY) -> AABB:
	var out := AABB()
	var first := true
	var t: Transform3D = xf * (n.transform if n is Node3D else Transform3D.IDENTITY)
	if n is MeshInstance3D and n.mesh:
		out = t * n.mesh.get_aabb()
		first = false
	for c in n.get_children():
		var b := _aabb(c, t)
		if b.size != Vector3.ZERO:
			out = b if first else out.merge(b)
			first = false
	return out


func _place_model(id: String, p: Dictionary, at: Vector3) -> Node3D:
	if not models.has(id):
		var path := "res://assets/ph/%s/%s.gltf" % [id, id]
		if id.begins_with("lib:"):   # свои предметы из tools/godot/lib_props.py
			path = "res://assets/lib/%s.glb" % id.substr(4)
		if not ResourceLoader.exists(path):
			models[id] = null
		else:
			var sc: PackedScene = load(path)
			var probe := sc.instantiate()
			models[id] = {"scene": sc, "aabb": _aabb(probe)}
			if flags.has("--sizes"):
				print("SIZE ", id, " ", models[id].aabb.size)
			probe.free()
	var m = models[id]
	if m == null:
		return null
	var inst: Node3D = m.scene.instantiate()
	var bb: AABB = m.aabb
	var fw := float(p.fw)
	var fh := float(p.fh)
	# длинной стороной — вдоль длинной стороны пятна; мелочь на земле — чуть повёрнута, не по линейке
	var yaw := 0.0
	if (bb.size.x >= bb.size.z) != (fw >= fh) and abs(fw - fh) > 0.01:
		yaw = PI / 2
	var h := hash(Vector2i(int(p.x), int(p.y)))
	if _has(p.n, ["barrel", "bucket", "crate", "sack", "canister", "stones", "rock", "bush", "tree", "pile", "trash", "log", "tyre", "tire", "cardboard"]):
		yaw += (h % 628) / 100.0
	elif _has(p.n, ["chair", "stool", "armchair"]):
		yaw += (h % 4) * PI / 2
	inst.rotation.y = yaw
	if p.n.begins_with("bush"):      # сухой куст по колено: сквозь него ходят
		inst.set_meta("weed", true)
	# не больше своего места на карте (+30%): в файлах Poly Haven бывает россыпь вариантов
	var k := 1.0
	var span: float = max(bb.size.x, bb.size.z)
	if span > max(fw, fh) * 1.3 + 0.2:
		k = (max(fw, fh) * 1.3 + 0.2) / span
	if bb.size.y * k > 2.4:
		k = 2.4 / bb.size.y
	inst.scale = Vector3.ONE * k
	var c := bb.get_center() * k
	var off := Vector3(c.x, 0, c.z).rotated(Vector3.UP, yaw)
	inst.position = at - off + Vector3(0, -bb.position.y * k, 0)
	if bb.size.y * k < 0.6:
		_no_cast(inst)
	if id.begins_with("lib:sack"):
		_recolor(inst, mat(Color("9c8662")))
	add_child(inst)
	return inst


func _recolor(n: Node, m: Material) -> void:
	if n is MeshInstance3D:
		n.material_override = m
	for c in n.get_children():
		_recolor(c, m)


func _no_cast(n: Node) -> void:
	# мелочь ниже колена тень не отбрасывает: на виде сверху её не видно, а проходов теней — тысячи
	if n is GeometryInstance3D:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for c in n.get_children():
		_no_cast(c)


var house_rules := {}      # вывеска → {replace, dress, add} из prop_models.json "houses"


func _house_at(c: Vector2i) -> String:
	for r in data.roofs:
		if c.x >= int(r.x0) and c.x <= int(r.x1) and c.y >= int(r.y0) and c.y <= int(r.y1):
			return str(r.get("sign", ""))
	return ""


func _house_model(p: Dictionary) -> String:
	# своя обстановка дома: "@x,y" — предмет в этой клетке, иначе регулярка по имени
	var hr: Dictionary = house_rules.get(_house_at(Vector2i(int(p.x), int(p.y))), {})
	for r in hr.get("replace", []):
		var key: String = r[0]
		if key.begins_with("@"):
			if key == "@%d,%d" % [int(p.x), int(p.y)]:
				return r[1]
		elif RegEx.create_from_string(key).search(p.n):
			return r[1]
	return ""


func _house_extras() -> void:
	# дополнительные предметы домов («add» — с местом на карте и препятствием) до сетки проходимости
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/prop_models.json"))
	house_rules = j.get("houses", {})
	for sign in house_rules.keys():           # у каждой карты своя обстановка
		if house_rules[sign].get("map", "town") != map_id:
			house_rules.erase(sign)
	for sign in house_rules:
		for a in house_rules[sign].get("add", []):
			data.props.append({"n": a[0], "x": a[1], "y": a[2], "fw": a[3], "fh": a[4], "b": true, "l": "obj", "lift": 0, "h": 1})
	var keep := []      # «-» в replace: вещи карты нет (и препятствия тоже)
	for p in data.props:
		if _house_model(p) != "-":
			keep.append(p)
	data.props = keep


func _dress() -> void:
	# мелочи по описанию дома: [модель, x, y, поворот, высота над полом, место (м) для подгонки размера]
	# "box:ш,в,г#цвет" — простая форма (матрас, мостки); на полу — препятствие (кроме плоского)
	for sign in house_rules:
		for d in house_rules[sign].get("dress", []):
			var y := float(d[4]) if d.size() > 4 else 0.0
			var id: String = d[0]
			var inst: Node3D
			if id.begins_with("box:"):
				var spec := id.substr(4).split("#")
				var v := spec[0].split(",")
				var sz := Vector3(float(v[0]), float(v[1]), float(v[2]))
				inst = box(sz, Vector3(float(d[1]), y + sz.y / 2.0, float(d[2])), Color(spec[1]) if spec.size() > 1 else Color("6e5440"))
			elif id.begins_with("cyl:"):   # "cyl:радиус,высота#цвет" — бочка, таз, стопка шин
				var cs := id.substr(4).split("#")
				var cv := cs[0].split(",")
				inst = cyl(float(cv[0]), float(cv[1]), Vector3(float(d[1]), y, float(d[2])), Color(cs[1]) if cs.size() > 1 else Color("6d4a32"))
			else:
				var fit := float(d[5]) if d.size() > 5 else 1.0
				inst = _place_model(id, {"fw": fit, "fh": fit, "x": d[1], "y": d[2], "n": id}, Vector3(float(d[1]), y, float(d[2])))
			if inst and d.size() > 6 and str(d[6]) == "roof":
				# навес/козырёк дома: снимается в --cutall и гаснет вместе с крышей
				for h in houses:
					if h.sign == sign and h.get("glb", false):
						var mis: Array = [inst] if inst is MeshInstance3D else inst.find_children("*", "MeshInstance3D", true, false)
						for mi in mis:
							h.roof_parts.append(mi)
			if inst and d.size() > 6 and str(d[6]) == "keep":
				inst.set_meta("keep", true)      # точно нарисовано, хотя в маске предметов его нет
			if inst and d.size() > 6 and str(d[6]) == "shot" and not pnt.is_empty():
				# закрытая створка: прячет героя, пока дверь закрыта ("doors"); проходом ведает сама дверь
				inst.rotation.y = float(d[3])
				inst.set_meta("keep", true)
				inst.set_meta("noblock", true)
				leaves.append(inst)
				continue
			if inst:
				inst.rotation.y = float(d[3])
				if y < 0.1 and not id.begins_with("box:"):
					blocked[Vector2i(int(floor(float(d[1]))), int(floor(float(d[2]))))] = true


const SHEETS := [Color("e8e0cc"), Color("b9c4c8"), Color("d8c49a"), Color("c9a08a"), Color("dcdcd0")]


func _lines() -> void:
	# бельевые верёвки: [[x0,y0],[x1,y1], высота?, столбы?] — столбы, верёвка, простыни и рубахи
	for sign in house_rules:
		var i := 0
		for l in house_rules[sign].get("lines", []):
			var a := Vector3(float(l[0][0]), 0, float(l[0][1]))
			var b := Vector3(float(l[1][0]), 0, float(l[1][1]))
			var hh := float(l[2]) if l.size() > 2 else 1.9
			var posts: bool = l[3] if l.size() > 3 else true
			if posts:
				for p in [a, b]:
					cyl(0.05, hh + 0.1, p, Color("5a4634"))
			var d := b - a
			var len := d.length()
			var rope := box(Vector3(0.015, 0.015, len), (a + b) / 2.0 + Vector3.UP * hh, Color("cfc6b0"))
			rope.look_at_from_position(rope.position, b + Vector3.UP * hh, Vector3.UP)
			rope.set_meta("noblock", true)
			if not pnt.is_empty():
				# нарисованное бельё: сплошное полотно от верёвки почти до земли — через верёвку не пройти,
				# а прячет героя оно только там, где на картине ткань (маска G), — в просветах его видно
				var hc := hh - 0.1
				var mid := (a + b) / 2.0 + Vector3.UP * (0.1 + hc / 2.0)
				var cur := box(Vector3(0.04, hc, len), mid, SHEETS[0])
				cur.look_at_from_position(mid, b + Vector3.UP * (0.1 + hc / 2.0), Vector3.UP)
				cur.set_meta("hang", true)
				continue
			var t := 0.12
			while t < len - 0.3:
				i += 1
				var w := 0.45 + float(hash(i * 31) % 50) / 100.0
				var h2 := 0.5 + float(hash(i * 17) % 45) / 100.0
				var c: Color = SHEETS[hash(i * 7) % SHEETS.size()]
				var sh := box(Vector3(0.02, h2, w), Vector3.ZERO, c)
				sh.position = a + d.normalized() * (t + w / 2.0) + Vector3.UP * (hh - h2 / 2.0 - 0.02)
				sh.look_at_from_position(sh.position, sh.position + d, Vector3.UP)
				t += w + 0.12


func _props() -> void:
	var bulk = load("res://scripts/bulk.gd").new(self)   # крупные уличные вещи в настоящий размер
	_load_rules()
	_house_extras()
	if flags.has("--noprops"):
		return
	_dress()
	_lines()
	for p in data.props:
		var n: String = p.n
		if _is_wall(n) and _in_house(Vector2i(int(p.x), int(p.y))):
			continue
		var fw := float(p.fw)
		var fh := float(p.fh)
		var at := Vector3(float(p.x) + fw / 2.0, 0, float(p.y) + fh / 2.0)
		var lift := float(p.lift)
		if lift > 0.3 or _has(n, ["grass", "clods", "painting", "clock", "newspaper"]):
			continue
		if not _in_house(Vector2i(int(p.x), int(p.y))) and bulk.make(n, p, at):
			continue
		var mid := _house_model(p)
		if mid == "-":       # в этом доме вещи нет: художник её не нарисовал
			continue
		if mid == "":
			mid = _model_for(n)
		if mid == "" and ResourceLoader.exists("res://assets/ph/%s/%s.gltf" % [n, n]):
			mid = n
		if mid != "" and _place_model(mid, p, at):
			continue
		if p.l == "floor" or _has(n, ["rug", "plank_floor", "manhole", "x_garden"]):
			box(Vector3(fw * 0.9, 0.03, fh * 0.9), at + Vector3(0, 0.015, 0), Color("6e4a3a") if "rug" in n else Color("5b544c"))
		elif _is_wall(n) or _has(n, ["fence", "sandbag"]):
			var hh := 1.2 if _has(n, ["fence", "sandbag"]) else 2.0
			var c := Color("8a6d4c") if _has(n, ["plank", "fence"]) else (Color("7d7468") if _has(n, ["metal", "corrug"]) else Color("9a8e80"))
			box(Vector3(max(fw, 0.3), hh, max(fh, 0.3)) * Vector3(1, 1, 1), at + Vector3(0, hh / 2, 0), c)
		elif "barrel" in n:
			cyl(0.32, 0.9, at, Color("6d4a32"))
		elif "lamp_post" in n:
			# деревянный столб, кронштейн и натриевый фонарь — свет улиц пустоши
			cyl(0.09, 3.6, at, Color("5a4634")).material_override = surf(Color("5a4634"), 1, 0.8)
			box(Vector3(0.8, 0.07, 0.07), at + Vector3(0.35, 3.4, 0), Color("3a3530"))
			_place_model("security_light", {"fw": 1, "fh": 1, "x": p.x, "y": p.y, "n": "lamp"}, at + Vector3(0.7, 2.95, 0))
			var l := OmniLight3D.new()
			l.position = at + Vector3(0, 3.0, 0)
			l.light_color = Color("ffc070")
			l.light_energy = 0.0   # днём выключен
			add_child(l)
		elif "bush" in n:
			var s := SphereMesh.new()
			s.radius = 0.55
			s.height = 0.8
			var mi := MeshInstance3D.new()
			mi.mesh = s
			mi.material_override = mat(Color("6b6a3e"))
			mi.position = at + Vector3(0, 0.35, 0)
			add_child(mi)
		elif "tree" in n:
			cyl(0.12, 3.4, at, Color("4a3d33"))
		elif _has(n, ["grave", "tombstone", "cross"]):
			box(Vector3(0.5, 0.7, 0.15), at + Vector3(0, 0.35, 0), Color("7a756c"))
		elif _has(n, ["car_wreck", "car"]):
			box(Vector3(max(fw, 2.0), 1.3, max(fh, 1.2)), at + Vector3(0, 0.65, 0), Color("6b4a36"))
		elif _has(n, ["rack", "shelf", "bookcase", "wardrobe", "filecab", "cabinet", "locker"]):
			box(Vector3(fw * 0.9, 1.8, fh * 0.6), at + Vector3(0, 0.9, 0), Color("5e4636"))
		elif _has(n, ["bed"]):
			box(Vector3(fw * 0.9, 0.5, max(fh, 2.0) * 0.9), at + Vector3(0, 0.25, 0), Color("7c6a58"))
		elif _has(n, ["table", "desk", "counter", "bench", "stove", "cookstove"]):
			var hh2 := 1.0 if _has(n, ["counter"]) else 0.75
			if "bench" in n:
				hh2 = 0.45
			box(Vector3(fw * 0.9, hh2, fh * 0.9), at + Vector3(0, hh2 / 2, 0), Color("6e5440"))
		elif _has(n, ["chair", "stool", "armchair"]):
			box(Vector3(0.5, 0.5, 0.5), at + Vector3(0, 0.25, 0), Color("6e5440"))
		elif "terminal" in n:
			box(Vector3(0.6, 1.1, 0.5), at + Vector3(0, 0.55, 0), Color("4c4f4a"))
		elif _has(n, ["crate", "box"]):
			box(Vector3(0.8, 0.7, 0.8), at + Vector3(0, 0.35, 0), Color("7d6446"))
		elif _has(n, ["pole", "post", "sign"]):
			cyl(0.07, 2.2, at, Color("4a3f35"))
		else:
			var hh3: float = clamp(float(p.h) * 0.4, 0.15, 1.2)
			box(Vector3(min(fw, 1.0) * 0.7, hh3, min(fh, 1.0) * 0.7), at + Vector3(0, hh3 / 2, 0), Color("7a6a58"))


func _in_house(c: Vector2i) -> bool:
	for h in houses:
		if h.rect.has_point(c):
			return true
	return false


# --- проходимость и пути ----------------------------------------------------

var CELL := 1.0          # шаг сетки ходьбы, м; в нарисованном режиме мельче — препятствия по контуру вещей


func _grid() -> void:
	var walls := {}
	for p in data.props:
		if p.b and p.l != "floor":
			for i in int(p.fw):
				for j in int(p.fh):
					var c := Vector2i(int(p.x) + i, int(p.y) + j)
					blocked[c] = true
					if _is_wall(p.n):
						walls[c] = true
	if not pnt.is_empty():
		CELL = 0.25
	var F := int(round(1.0 / CELL))
	astar.region = Rect2i(0, 0, W * F, H * F)
	astar.cell_size = Vector2.ONE
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.update()
	for c in blocked:
		if F > 1 and walls.has(c):
			# стена — тонкая линия по середине клетки и к соседним стенам; проёмы дверей свободны
			var mid := [F / 2 - 1, F / 2]
			for i in mid:
				for j in mid:
					_solid(c * F + Vector2i(i, j))
			for dir in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				if walls.has(c + dir):
					for k in F:
						for m in mid:
							var off := Vector2i(k, m) if dir.y == 0 else Vector2i(m, k)
							if (dir.x > 0 and k >= F / 2) or (dir.x < 0 and k < F / 2) or (dir.y > 0 and k >= F / 2) or (dir.y < 0 and k < F / 2):
								_solid(c * F + off)
		else:
			for i in F:
				for j in F:
					_solid(c * F + Vector2i(i, j))


func _solid(c: Vector2i) -> void:
	if astar.is_in_boundsv(c):
		astar.set_point_solid(c, true)


func map_cell(p: Vector3) -> Vector2i:
	return Vector2i(int(floor(p.x)), int(floor(p.z)))


func walkable(c: Vector2i) -> bool:
	return astar.is_in_boundsv(c) and not astar.is_point_solid(c)


func find_path(a: Vector2i, b: Vector2i) -> PackedVector2Array:
	if not walkable(b):
		return PackedVector2Array()
	var ids := astar.get_id_path(a, b, true)
	var out := PackedVector2Array()
	for v in ids:
		out.append(Vector2(v))
	return out


func _reaches(a: Vector2i, b: Vector2i) -> bool:
	# find_path отдаёт и частичный путь («подойти поближе») — а здесь нужно дойти до самой клетки
	if a == b:
		return true
	var p := find_path(a, b)
	return not p.is_empty() and Vector2i(p[-1]) == b


func cell_pos(c: Vector2i) -> Vector3:
	return Vector3((c.x + 0.5) * CELL, 0, (c.y + 0.5) * CELL)


func cell_of(p: Vector3) -> Vector2i:
	return Vector2i(int(floor(p.x / CELL)), int(floor(p.z / CELL)))


# --- жители -----------------------------------------------------------------

func _spawn(id: String, at: Vector2i) -> Node3D:
	var path := "res://actors/%s/%s.glb" % [city, id]
	if not ResourceLoader.exists(path):
		return null
	var meta := {}
	var mp := "res://actors/%s/%s.json" % [city, id]
	if FileAccess.file_exists(mp):
		meta = JSON.parse_string(FileAccess.get_file_as_string(mp))
	var a := Node3D.new()
	a.set_script(ActorScript)
	a.name = id
	add_child(a)
	var cast: Dictionary = data.cast.get(id, {})
	if not walkable(at):
		for r in range(1, 4):
			for dx in range(-r, r + 1):
				for dy in range(-r, r + 1):
					if walkable(at + Vector2i(dx, dy)):
						at = at + Vector2i(dx, dy)
						break
				if walkable(at):
					break
			if walkable(at):
				break
	a.setup(self, load(path), meta, float(cast.get("height", 130)), at)
	return a


func _actors() -> void:
	if flags.has("--noactors"):
		player = null
		return
	var zones: Dictionary = data.walk_zones
	for e in ([] if not pnt.is_empty() else data.npcs):
		var a := _spawn(e[0], Vector2i(int(e[1]), int(e[2])))
		if a and zones.has(e[0]):
			var z: Array = zones[e[0]]
			a.zone = Rect2i(int(z[0]), int(z[1]), int(z[2]) - int(z[0]), int(z[3]) - int(z[1]))
	for id in ({} if not pnt.is_empty() else data.folk_spots):
		if id.begins_with("critter:"):
			continue
		var s: Array = data.folk_spots[id]
		_spawn(id, Vector2i(int(s[0]), int(s[1])))
	var pl: Array = data.player
	player = _spawn("reed", Vector2i(int(pl[0]), int(pl[1])))
	if player == null:
		player = _spawn("zina", Vector2i(int(pl[0]), int(pl[1])))
	if player:
		player.wander = false
		player.name = "Player"


# --- камера и управление ----------------------------------------------------

func _camera() -> void:
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = zoom
	cam.near = 0.1
	cam.far = 400
	add_child(cam)
	cam.make_current()
	if player:
		cam_target = player.position


func _cam_place() -> void:
	# с юго-востока, наклон 30° — как у спрайтов игры (изометрия 2:1)
	var dir := Vector3(1, 0, 1).normalized() * cos(deg_to_rad(30)) + Vector3.UP * sin(deg_to_rad(30))
	cam.position = cam_target + dir * 80
	cam.look_at(cam_target, Vector3.UP)
	cam.size = zoom


func _keys_dir() -> Vector3:
	# WASD и стрелки — относительно экрана (камера с юго-востока): вверх = от камеры
	var v := Vector3.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): v += Vector3(-1, 0, -1)
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): v += Vector3(1, 0, 1)
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): v += Vector3(-1, 0, 1)
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): v += Vector3(1, 0, -1)
	return v.normalized()


func _process(dt: float) -> void:
	if player:
		player.steer = Vector3.ZERO if story and story.box else _keys_dir()
		player.steer_run = Input.is_key_pressed(KEY_SHIFT)
	if not pnt.is_empty():
		_painted_process(dt)
		return
	if player:
		cam_target = cam_target.lerp(player.position, min(1.0, dt * 4.0))
		for h in houses:
			_cut(h, _under_roof(h, player.position))
	_cam_place()
	hud.text = "FPS %d   кадр %.1f мс   вызовов %d   треугольников %dk\nWASD/стрелки или ЛКМ — идти (Shift — бегом), колесо — масштаб" % [
		Engine.get_frames_per_second(), 1000.0 / max(1, Engine.get_frames_per_second()),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000]


func _unhandled_input(ev: InputEvent) -> void:
	if story and story.box:          # открыт разговор или терминал — всё остальное ждёт
		story.key(ev)
		return
	if ev is InputEventKey and ev.pressed and not ev.echo and ev.keycode == KEY_E and not loot_box and player:
		var near = _door_near()          # E — открыть или закрыть дверь рядом
		if near != null:
			door_then = null
			_door_toggle(near)
			return
	if ev is InputEventKey and ev.pressed and loot_box:
		if ev.keycode == KEY_E:
			_loot_take(loot_box.get_meta("cont"))
		elif ev.keycode == KEY_ESCAPE:
			_loot_close()
	if ev is InputEventMouseButton and ev.pressed:
		if ev.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] and not pnt.is_empty():
			pass
		elif ev.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom = max(6.0, zoom * 0.9)
		elif ev.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom = min(60.0, zoom * 1.1)
		elif ev.button_index == MOUSE_BUTTON_LEFT and player and cont_hover != null:
			_cont_click(cont_hover)
		elif ev.button_index == MOUSE_BUTTON_LEFT and player:
			cont_go = null
			_loot_close()
			var o := cam.project_ray_origin(ev.position)
			var d := cam.project_ray_normal(ev.position)
			if abs(d.y) > 1e-4:
				var hit := o + d * (-o.y / d.y)
				_go_to(cell_of(hit), Input.is_key_pressed(KEY_SHIFT))


func _shot(path: String) -> void:
	# снимок для проверки: --shot=/путь.png [--at=x,y] [--zoom=16] [--shotsize=2720x1530 — кадр больше экрана]
	hud.visible = false
	if arg("--shotsize") != "":
		var sz := arg("--shotsize").split("x")
		get_tree().root.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		get_tree().root.content_scale_size = Vector2i(int(sz[0]), int(sz[1]))
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--at=") and pnt.is_empty():
			var v := a.substr(5).split(",")
			cam_target = cell_pos(Vector2i(int(v[0]), int(v[1])))
			if player:
				player.position = cam_target
		if a.begins_with("--zoom=") and pnt.is_empty():
			zoom = float(a.substr(7))
	if path == "/dev/null":      # проверка без окна: скрипты собрались, сцена построилась
		await get_tree().process_frame
		print("CHECK OK")
		get_tree().quit()
		return
	if flags.has("--novsync"):
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await get_tree().create_timer(float(arg("--wait")) if arg("--wait") != "" else 4.0).timeout
	var vp := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	var t0 := Time.get_ticks_usec()
	var cpu := 0.0
	var gpu := 0.0
	var proc := 0.0
	for i in 120:
		await get_tree().process_frame
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu()
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(vp)
		proc += Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
	print("MS %.1f  логика %.1f  рендер-ЦП %.1f  видеокарта %.1f" % [(Time.get_ticks_usec() - t0) / 120000.0, proc / 120, cpu / 120, gpu / 120])
	var img := get_viewport().get_texture().get_image()
	if arg("--maskshot") != "" and not flags.has("--hardmask"):   # --hardmask: точный силуэт для склейки слоёв
		img = _soft_mask(img)
	img.save_png(path)
	print("SHOT ", path, "  fps ", Engine.get_frames_per_second())
	if player:
		print("HERO ", player.position, " px ", cam.unproject_position(player.position + Vector3.UP * 0.85), " vp ", get_viewport().get_visible_rect().size)
	get_tree().quit()


func _facing_report() -> void:
	# проверка: куда смотрит каждый житель относительно хода (--facing)
	await get_tree().create_timer(6.0).timeout
	for a in get_children():
		if a.get_script() == ActorScript and a.path.size() > 0:
			var d: Vector3 = Vector3(a.path[0].x + 0.5, 0, a.path[0].y + 0.5) - a.position
			var sk: Skeleton3D = a._find_skel(a)
			var f: int = ActorScript.bone(sk, "LeftFoot")
			var t: int = ActorScript.bone(sk, "LeftToeBase")
			var v := (sk.global_transform * sk.get_bone_global_pose(t).origin) - (sk.global_transform * sk.get_bone_global_pose(f).origin)
			v.y = 0
			print("FACE ", a.name, " угол ", int(rad_to_deg(v.normalized().signed_angle_to(d.normalized(), Vector3.UP))))
	get_tree().quit()


# --- нарисованный режим -----------------------------------------------------
# Кадр задаётся json рядом с картинками: {at:[x,y], zoom, start:[x,y], ext, int, mask, house}.
# ext — фон с крышами, int — тот же кадр без крыш (интерьеры), mask — белым дом, где они различаются.

func _frame_img(f: String, size: Vector2i, interp: int) -> Image:
	var img := Image.load_from_file(ProjectSettings.globalize_path(pnt.dir + f))
	img.convert(Image.FORMAT_RGBA8)      # в RGBA: на слой вклеиваются заплатки с прозрачностью
	if img.get_size() != size:
		img.resize(size.x, size.y, interp)
	return img


const MOSAIC_KEYS := ["pic_size", "pic_k", "pic_c", "pnt_signs", "conts", "doors"]


func _mosaic() -> void:
	# собранное полотно лежит в user://mosaic; пересобирается, когда меняется любая картина, json или этот скрипт
	zoom = float(pnt.get("view", pnt.get("zoom", 12.0)))
	_cam_place()
	var t0 := Time.get_ticks_msec()
	var loc := scene_path().get_file()
	var key := ""
	var names := DirAccess.get_files_at(pnt.dir)
	for n in names:
		if n.get_extension() in ["json", "jpg", "png"]:
			key += "%s:%d " % [n, FileAccess.get_modified_time(pnt.dir + n)]
	# пересборка (~50 с) — только если изменились картины или сам код сборки
	var me := FileAccess.get_file_as_string("res://scripts/town.gd")
	var m0 := me.find("\nfunc _mosaic_build")
	key = (key + me.substr(m0, me.find("\nfunc _has_obj") - m0) + FileAccess.get_file_as_string("res://scripts/sheet.gd")).md5_text()
	# обработанное полотно (tools/godot/ground.py): земля без плоских пятен; делается по этим же картинам — сверяем ключ
	var fin: String = pnt.dir + "final/" + loc
	if FileAccess.file_exists(fin + ".json") and not flags.has("--raw"):
		var fj: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(fin + ".json"))
		if fj.key == key:
			pnt.final = fin
			pnt.no_void = fj.get("land", false)      # чёрного за краем нет — камера держит героя в середине
			key += str(FileAccess.get_modified_time(fin + ".json"))
		else:
			print("ПОЛОТНО: картины изменились — запустите tools/godot/ground.py ", loc)
	pnt.key = key
	DirAccess.make_dir_recursive_absolute("user://mosaic")
	var path := "user://mosaic/%s%s.bin" % [loc, "_raw" if flags.has("--raw") else ""]
	var f := FileAccess.open(path, FileAccess.READ)
	sheet = Sheet.new()
	if f and f.get_line() == key:
		var d: Dictionary = f.get_var()
		if sheet.load_from(f):
			for k in MOSAIC_KEYS:
				set(k, d[k])
			pnt.comps = d.comps
			pnt.pieces = d.pieces
			var cz := Vector2i((pic_size / 16.0).ceil())
			pic_cover = Image.create_from_data(cz.x, cz.y, false, Image.FORMAT_L8, d.cover)
			pic_obj = Image.create_from_data(cz.x, cz.y, false, Image.FORMAT_L8, d.has_obj)
			obj_on = not pnt.pieces.is_empty()
			pnt_fades.resize(16)
			print("МОЗАИКА из кэша %d×%d, %d мс" % [pic_size.x, pic_size.y, Time.get_ticks_msec() - t0])
			return
		sheet = Sheet.new()
	if f:
		f.close()
	_mosaic_build()
	var out := {"comps": pnt.comps, "pieces": pnt.pieces, "cover": pic_cover.get_data(), "has_obj": pic_obj.get_data()}
	for k in MOSAIC_KEYS:
		out[k] = get(k)
	f = FileAccess.open(path + ".tmp", FileAccess.WRITE)      # оборвалось на полпути — старый кэш цел
	if f:
		f.store_line(key)
		f.store_var(out)
		sheet.store(f)
		f.close()
		DirAccess.rename_absolute(path + ".tmp", path)


func _mosaic_build() -> void:
	# собрать полотно: {"frames": [{scene, clip, feather_left}], view, start}; поздний кадр ложится поверх раннего.
	# Одиночная сцена — мозаика из одного кадра. После сборки pnt.comps / pnt.pieces / containers — в px полотна
	var t0 := Time.get_ticks_msec()
	var list: Array = pnt.get("frames", [])
	var frames := []
	if list.is_empty():
		frames.append({"j": pnt, "e": {}})
	for e in list:
		if not e.has("scene"):
			continue
		frames.append({"j": JSON.parse_string(FileAccess.get_file_as_string(pnt.dir + e.scene + ".json")), "e": e})
	var b := cam.global_transform.basis
	var all := Rect2i()
	for i in frames.size():
		var j: Dictionary = frames[i].j
		if j.has("rect"):
			j.size = [j.rect[2], j.rect[3]]
			j.zoom = float(j.rect[3]) / pic_k
			j.at = [0, 0]
		var s: Array = j.get("size", [1600, 900])
		var sz := Vector2i(int(s[0]), int(s[1]))
		var k := sz.y / float(j.zoom)
		assert(i == 0 or absf(k - pic_k) < 0.01, "у кадров мозаики разный масштаб")
		pic_k = k
		var c := Vector3(float(j.at[0]) + 0.5, 0, float(j.at[1]) + 0.5)
		var r := Rect2i(Vector2i((Vector2(c.dot(b.x), -c.dot(b.y)) * k - Vector2(sz) / 2.0).round()), sz)
		if j.has("rect"):       # комнаты: рамка прямо в общих px
			r = Rect2i(int(j.rect[0]), int(j.rect[1]), int(j.rect[2]), int(j.rect[3]))
		frames[i].r = r
		all = r if i == 0 else all.merge(r)
	for e in pnt.get("tiles", []):      # куски, дорисованные по полотну (tools/godot/mosaic_tile.py)
		var tr: Array = JSON.parse_string(FileAccess.get_file_as_string(pnt.dir + str(e) + ".json")).rect
		all = all.merge(Rect2i(int(tr[0]), int(tr[1]), int(tr[2]), int(tr[3])))
	pic_size = Vector2(all.size)
	var mid := (Vector2(all.position) + pic_size / 2.0) / pic_k
	pic_c = b.x * mid.x - b.y * mid.y
	for n in ["ext", "int", "bare", "mask", "obj"]:
		pnt_imgs[n] = Image.create(all.size.x, all.size.y, false, {"mask": Image.FORMAT_RG8, "obj": Image.FORMAT_RGB8}.get(n, Image.FORMAT_RGBA8))
	pic_cover = Image.create(int(ceil(pic_size.x / 16.0)), int(ceil(pic_size.y / 16.0)), false, Image.FORMAT_L8)
	pic_obj = Image.create(pic_cover.get_width(), pic_cover.get_height(), false, Image.FORMAT_L8)
	var comps := []
	var pieces := []
	var id0 := 0
	conts = []
	doors = []
	for fr in frames:
		var j: Dictionary = fr.j
		var r: Rect2i = fr.r
		var at: Vector2i = r.position - all.position
		var cl: Array = fr.e.get("clip", [0, 0, r.size.x, r.size.y])
		var clip := Rect2i(int(cl[0]), int(cl[1]), int(cl[2]), int(cl[3]))
		var fe := int(fr.e.get("feather_left", 0))
		var hard := Rect2i(clip.position + Vector2i(fe / 2, 0), clip.size - Vector2i(fe / 2, 0))   # граница предметов и масок
		var base := pnt_signs.size()
		if j.has("rooms"):          # «внутренняя» карта по комнатам: у каждой своя срезка ближних стен (school_paint.py)
			for s in j.rooms:
				pnt_signs.append(str(s))
		else:
			pnt_signs.append(str(j.get("house", "")))
		var f_int: String = j.get("int", j.get("ext", ""))
		var src := {"ext": j.get("ext", ""), "int": f_int, "bare": j.get("bare", f_int)}
		if src.ext == "":       # комната в готовом городе: фасад уже нарисован кусками
			src.erase("ext")
		# "only": "house" — в готовый двор вставить один дом, по его маске (двор кадра не нужен: нарисован соседями)
		var hm: PackedByteArray = []
		if fr.e.get("only", "") == "house":
			var h0 := _frame_img(j.mask, r.size, Image.INTERPOLATE_BILINEAR)
			h0.convert(Image.FORMAT_L8)
			hm = h0.get_data()
		for n in src:
			var im := _frame_img(src[n], r.size, Image.INTERPOLATE_LANCZOS)
			if not hm.is_empty():
				var hb := im.get_data()
				for i in hm.size():
					hb[i * 4 + 3] = hm[i]
				im = Image.create_from_data(r.size.x, r.size.y, false, Image.FORMAT_RGBA8, hb)
				pnt_imgs[n].blend_rect(im, clip, at + clip.position)
			elif fe > 0:       # мягкий левый край: нижний кадр проступает
				for x in fe:
					for y in range(clip.position.y, clip.end.y):
						var q := im.get_pixel(clip.position.x + x, y)
						q.a = smoothstep(0.0, 1.0, (x + 0.5) / fe)
						im.set_pixel(clip.position.x + x, y, q)
				pnt_imgs[n].blend_rect(im, clip, at + clip.position)
			else:
				pnt_imgs[n].blit_rect(im, clip, at + clip.position)
		# маска дома: R — насколько дом, G — номер дома (всюду в своём кадре, чтобы край не смешивался)
		var mk := Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
		if j.has("mask"):
			mk = _frame_img(j.mask, r.size, Image.INTERPOLATE_NEAREST if j.has("rooms") else Image.INTERPOLATE_BILINEAR)
		var rg := PackedByteArray()
		if j.has("rooms"):          # маска комнат: R — насколько стена срезается, G — номер комнаты в "rooms"
			mk.convert(Image.FORMAT_RGB8)
			var cd := mk.get_data()
			rg.resize(cd.size() / 3 * 2)
			for i in cd.size() / 3:
				rg[i * 2] = cd[i * 3]
				rg[i * 2 + 1] = base + cd[i * 3 + 1]
		else:
			mk.convert(Image.FORMAT_L8)
			var md := mk.get_data()
			rg.resize(md.size() * 2)
			rg.fill(pnt_signs.size() - 1)
			for i in md.size():
				rg[i * 2] = md[i]
		mk = Image.create_from_data(r.size.x, r.size.y, false, Image.FORMAT_RG8, rg)
		if hm.is_empty():
			pnt_imgs.mask.blit_rect(mk, hard, at + hard.position)
		else:
			pnt_imgs.mask.blit_rect_mask(mk, _alpha_img(hm, r.size, 1), hard, at + hard.position)
		# предметы: номера кусков сквозные по всем кадрам
		if j.has("obj"):
			var om := Image.load_from_file(ProjectSettings.globalize_path(pnt.dir + j.obj))
			var osz := om.get_size()
			om.convert(Image.FORMAT_RGB8)
			var jt: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(pnt.dir + String(j.obj).get_basename() + ".json"))
			var top := 0
			for pc in jt.pieces:
				top = maxi(top, int(pc.id))
			if id0 > 0:
				var od := om.get_data()
				for i in range(0, od.size(), 3):
					var id := od[i] + 256 * od[i + 1]
					if id > 0:
						id += id0
						od[i] = id % 256
						od[i + 1] = id / 256
				om = Image.create_from_data(osz.x, osz.y, false, Image.FORMAT_RGB8, od)
			om.resize(r.size.x, r.size.y, Image.INTERPOLATE_NEAREST)
			if hm.is_empty():
				pnt_imgs.obj.blit_rect(om, hard, at + hard.position)
			else:
				pnt_imgs.obj.blit_rect_mask(om, _alpha_img(hm, r.size, 128), hard, at + hard.position)
			var ks := Vector2(r.size) / Vector2(osz)
			for src_list in [[jt.comps, comps], [jt.pieces, pieces]]:
				for c in src_list[0]:
					var pts := []
					for p in c.pts:
						var q := Vector2(float(p[0]), float(p[1])) * ks
						if hard.has_point(Vector2i(q)) and (hm.is_empty() or hm[int(q.y) * r.size.x + int(q.x)] > 127):
							pts.append([q.x + at.x, q.y + at.y])
					if pts.size() * 2 < c.pts.size() or pts.is_empty():
						continue
					c.pts = pts
					if c.has("id"):
						c.id = int(c.id) + id0
					if c.has("ids"):
						c.ids = c.ids.map(func(v): return int(v) + id0)
					src_list[1].append(c)
			id0 += top
		for c in j.get("containers", []):
			c.hit[0] += at.x
			c.hit[1] += at.y
			if c.has("patch"):
				c.patch[0] += at.x
				c.patch[1] += at.y
			conts.append(c)
		for d in j.get("doors", []):
			d.hit[0] += at.x
			d.hit[1] += at.y
			for n in d.get("patches", {}):      # слой → [файл «открыто», x, y]
				d.patches[n][1] += at.x
				d.patches[n][2] += at.y
			if d.has("shut"):
				d.shut[1] += at.x
				d.shut[2] += at.y
			if d.has("ext_open"):
				d.ext_open[1] += at.x
				d.ext_open[2] += at.y
			d.pos = [(d.a[0] + d.b[0]) / 2.0, (d.a[1] + d.b[1]) / 2.0]
			d.door = true
			doors.append(d)
		# клетка нарисована, если нарисована её середина: одно правило для кадров и кусков, иначе на стыке ничья тёмная полоса
		var cv := Rect2i(((at + clip.position) / 16.0).round(), Vector2i.ZERO)
		var e := at + clip.end          # неполная клетка у края полотна — нарисована, внутри — нет
		cv.end = Vector2i(pic_cover.get_width() if e.x >= all.size.x else (e.x + 8) / 16, pic_cover.get_height() if e.y >= all.size.y else (e.y + 8) / 16)
		if hm.is_empty():
			pic_cover.fill_rect(cv, Color.WHITE)
			if j.has("obj"):
				pic_obj.fill_rect(cv, Color.WHITE)
		else:
			for y in range(cv.position.y, cv.end.y):
				for x in range(cv.position.x, cv.end.x):
					var hq := Vector2i(x * 16 + 8, y * 16 + 8) - at
					if hm[clampi(hq.y, 0, r.size.y - 1) * r.size.x + clampi(hq.x, 0, r.size.x - 1)] > 127:
						pic_cover.set_pixel(x, y, Color.WHITE)
						pic_obj.set_pixel(x, y, Color.WHITE if j.has("obj") else Color.BLACK)
	for e in pnt.get("tiles", []):
		_tile(str(e), all)
	pnt_fades.resize(16)
	pnt.comps = comps
	pnt.pieces = pieces
	if not pieces.is_empty():
		obj_on = true
	if pnt.has("final"):
		for n in ["ext", "int", "bare"]:
			var im := Image.load_from_file(ProjectSettings.globalize_path("%s_%s.jpg" % [pnt.final, n]))
			im.convert(Image.FORMAT_RGBA8)
			if pnt.get("no_void", false):
				pnt_imgs[n].blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i.ZERO)
			else:
				pnt_imgs[n].blit_rect_mask(im, pnt_imgs[n], Rect2i(Vector2i.ZERO, im.get_size()), Vector2i.ZERO)
	sheet.build(pnt_imgs)
	print("МОЗАИКА %d×%d, кадров %d, домов %s, %d мс" % [all.size.x, all.size.y, frames.size(), pnt_signs, Time.get_ticks_msec() - t0])


func _alpha_img(m: PackedByteArray, sz: Vector2i, lo: int) -> Image:
	var d := PackedByteArray()
	d.resize(m.size() * 4)
	for i in m.size():
		d[i * 4 + 3] = 255 if m[i] >= lo else 0
	return Image.create_from_data(sz.x, sz.y, false, Image.FORMAT_RGBA8, d)


func _tile(name: String, all: Rect2i) -> void:
	# {rect: [x, y, w, h] в общих px, ext, alpha, layers?}: картина поверх полотна по своей альфе;
	# layers: ["int", "bare"] — кусок, нарисованный по слою без крыши
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(pnt.dir + name + ".json"))
	var sz := Vector2i(int(j.rect[2]), int(j.rect[3]))
	var at := Vector2i(int(j.rect[0]), int(j.rect[1])) - all.position
	var al := _frame_img(j.alpha, sz, Image.INTERPOLATE_BILINEAR)
	al.convert(Image.FORMAT_L8)
	var ad := al.get_data()
	# кусок рисуют по фасаду: там, где дом, в слоях без крыши он не действует (иначе крыша ляжет на стены)
	var hd := PackedByteArray()
	var mr: PackedByteArray = pnt_imgs.mask.get_region(Rect2i(at, sz)).get_data()
	hd.resize(ad.size())
	for i in ad.size():
		hd[i] = ad[i] * (255 - mr[i * 2]) / 255
	for n in j.get("layers", ["ext", "int", "bare"]):
		var im := _frame_img(j.ext, sz, Image.INTERPOLATE_LANCZOS)
		var d := im.get_data()
		for i in ad.size():
			d[i * 4 + 3] = ad[i] if n == "ext" or j.has("layers") else hd[i]
		im = Image.create_from_data(sz.x, sz.y, false, Image.FORMAT_RGBA8, d)
		pnt_imgs[n].blend_rect(im, Rect2i(Vector2i.ZERO, sz), at)
	for y in range(maxi(0, at.y / 16), mini(pic_cover.get_height(), int(ceil((at.y + sz.y) / 16.0)))):
		for x in range(maxi(0, at.x / 16), mini(pic_cover.get_width(), int(ceil((at.x + sz.x) / 16.0)))):
			var q := Vector2i(x * 16 + 8, y * 16 + 8) - at
			if q.x >= 0 and q.y >= 0 and al.get_pixel(clampi(q.x, 0, sz.x - 1), clampi(q.y, 0, sz.y - 1)).r > 0.5:
				pic_cover.set_pixel(x, y, Color.WHITE)
				# место перерисовано: маска предметов прежнего кадра врёт (лавки рынка стояли «призраками») — убираем
				if not j.has("layers") and pnt_imgs.mask.get_pixel(mini(x * 16 + 8, all.size.x - 1), mini(y * 16 + 8, all.size.y - 1)).r < 0.5:
					pic_obj.set_pixel(x, y, Color.BLACK)
					pnt_imgs.obj.fill_rect(Rect2i(x * 16, y * 16, 16, 16), Color(0, 0, 0, 0))


func _has_obj(px: Vector2) -> bool:
	return _covered(px) and pic_obj.get_pixel(int(px.x / 16.0), int(px.y / 16.0)).r > 0.5


func _covered(px: Vector2) -> bool:
	if px.x < 0 or px.y < 0 or px.x >= pic_size.x or px.y >= pic_size.y:
		return false
	return pic_cover.get_pixel(int(px.x / 16.0), int(px.y / 16.0)).r > 0.5


func _fog_tex() -> Texture2D:
	# непокрытые углы полотна — в темноту с мягким краем (край темнеет внутри картины, а не снаружи)
	var w := pic_cover.get_width()
	var h := pic_cover.get_height()
	var out := Image.create(w, h, false, Image.FORMAT_L8)
	if pnt.get("no_void", false):         # за краем — нарисованная пустыня (land.py), темнить нечего
		out.fill(Color.WHITE)
		return ImageTexture.create_from_image(out)
	const R := 2
	for y in h:
		for x in w:
			var d := float(R + 1)
			for dy in range(-R, R + 1):
				for dx in range(-R, R + 1):
					var q := Vector2i(x + dx, y + dy)
					if q.x >= 0 and q.y >= 0 and q.x < w and q.y < h and pic_cover.get_pixelv(q).r < 0.5:
						d = minf(d, Vector2(dx, dy).length())
			out.set_pixel(x, y, Color.WHITE * smoothstep(0.5, float(R), d))
	return ImageTexture.create_from_image(out)


const CAM_G := 64.0


func _cam_need(view: Vector2) -> void:
	# первый раз считаем сразу, при смене масштаба — в фоне: до готовности камера живёт по прежней таблице
	if cam_tables.has(view):
		cam_table = cam_tables[view]
		cam_table_for = view
	elif cam_table.is_empty():
		_cam_done(view, _cam_table(view))
	elif cam_job < 0:
		cam_job = WorkerThreadPool.add_task(func(): _cam_done.call_deferred(view, _cam_table(view)))


func _cam_done(view: Vector2, tab: PackedVector2Array) -> void:
	if cam_job >= 0:
		WorkerThreadPool.wait_for_task_completion(cam_job)
		cam_job = -1
	if cam_tables.size() > 24:
		cam_tables.clear()
	cam_tables[view] = tab
	cam_table = tab
	cam_table_for = view


func _cam_table(view: Vector2) -> PackedVector2Array:
	# лучший центр кадра для каждого места героя: ближе к герою, но пустоты полотна в кадр почти не попадают
	var t0 := Time.get_ticks_msec()
	var cw := pic_cover.get_width()
	var ch := pic_cover.get_height()
	var full: bool = pnt.get("no_void", false)
	var sat := PackedInt32Array()       # сумма пустых клеток слева-сверху
	sat.resize((cw + 1) * (ch + 1))
	for y in ch:
		var row := 0
		for x in cw:
			row += 1 if not full and pic_cover.get_pixel(x, y).r < 0.5 else 0
			sat[(y + 1) * (cw + 1) + x + 1] = sat[y * (cw + 1) + x + 1] + row
	var lo := view / 2.0
	var hi := pic_size - view / 2.0
	for a in 2:
		if lo[a] > hi[a]:
			lo[a] = pic_size[a] / 2.0
			hi[a] = lo[a]
	var nx := maxi(1, int(ceil((hi.x - lo.x) / 48.0)))
	var ny := maxi(1, int(ceil((hi.y - lo.y) / 24.0)))
	var cand := PackedFloat32Array()    # доля пустоты в кадре с центром в узле (ix, iy)
	cand.resize((nx + 1) * (ny + 1))
	for iy in ny + 1:
		for ix in nx + 1:
			var c := Vector2(lerpf(lo.x, hi.x, float(ix) / nx), lerpf(lo.y, hi.y, float(iy) / ny))
			var x0 := clampi(roundi((c.x - view.x / 2.0) / 16.0), 0, cw)
			var x1 := clampi(roundi((c.x + view.x / 2.0) / 16.0), 0, cw)
			var y0 := clampi(roundi((c.y - view.y / 2.0) / 16.0), 0, ch)
			var y1 := clampi(roundi((c.y + view.y / 2.0) / 16.0), 0, ch)
			var s := sat[y1 * (cw + 1) + x1] - sat[y0 * (cw + 1) + x1] - sat[y1 * (cw + 1) + x0] + sat[y0 * (cw + 1) + x0]
			cand[iy * (nx + 1) + ix] = s / maxf(1.0, (x1 - x0) * (y1 - y0))
	var gw := int(ceil(pic_size.x / CAM_G)) + 1
	var gh := int(ceil(pic_size.y / CAM_G)) + 1
	var tab := PackedVector2Array()
	tab.resize(gw * gh)
	# от ближайшего узла кольцами наружу, пока кольцо ещё может быть лучше найденного: полный перебор
	# на большом городе шёл 4 минуты. Где полотна рядом нет, героя не бывает — просто ближайший узел
	var step := Vector2((hi.x - lo.x) / nx, (hi.y - lo.y) / ny)
	var hv := view / 2.0
	var du := step / hv
	const NEAR := 12                    # клеток полотна по 16 px = 3 узла таблицы
	for y in gh:
		for x in gw:
			var hero := Vector2(x, y) * CAM_G
			var bx := clampi(roundi((hero.x - lo.x) / maxf(step.x, 0.001)), 0, nx)
			var by := clampi(roundi((hero.y - lo.y) / maxf(step.y, 0.001)), 0, ny)
			tab[y * gw + x] = lo + Vector2(bx, by) * step
			var mx := int(hero.x / 16.0)
			var my := int(hero.y / 16.0)
			var ax := clampi(mx - NEAR, 0, cw)
			var bx2 := clampi(mx + NEAR, 0, cw)
			var ay := clampi(my - NEAR, 0, ch)
			var by2 := clampi(my + NEAR, 0, ch)
			if sat[by2 * (cw + 1) + bx2] - sat[ay * (cw + 1) + bx2] - sat[by2 * (cw + 1) + ax] + sat[ay * (cw + 1) + ax] >= (bx2 - ax) * (by2 - ay):
				continue
			var best := INF
			for r in maxi(nx, ny) + 1:
				var rx := maxf(0.0, (r - 0.5) * du.x) if du.x > 0.0 else INF
				var ry := maxf(0.0, (r - 0.5) * du.y) if du.y > 0.0 else INF
				var m := minf(rx, ry)
				if r > 0 and m * m >= best:
					break
				for iy in range(maxi(by - r, 0), mini(by + r, ny) + 1):
					var edge := absi(iy - by) == r
					var ix := bx - r
					while ix <= bx + r:
						if ix >= 0 and ix <= nx:
							var dx := absf(hero.x - lo.x - ix * step.x) / hv.x
							var dy := absf(hero.y - lo.y - iy * step.y) / hv.y
							var cost := cand[iy * (nx + 1) + ix] * 30.0 + dx * dx + dy * dy
							var far := maxf(dx, dy)
							if far > 0.85:      # герой почти за краем кадра
								cost += 4.0 * (far - 0.85)
							if cost < best:
								best = cost
								tab[y * gw + x] = lo + Vector2(ix, iy) * step
						ix += 1 if edge or r == 0 else 2 * r
	for it in 2:                        # сгладить: камера плывёт, а не прыгает
		var sm := tab.duplicate()
		for y in gh:
			for x in gw:
				var s := Vector2.ZERO
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						s += tab[clampi(y + dy, 0, gh - 1) * gw + clampi(x + dx, 0, gw - 1)]
				sm[y * gw + x] = s / 9.0
		tab = sm
	print("КАМЕРА %s, %d мс" % [view, Time.get_ticks_msec() - t0])
	return tab


func _cam_follow(dt: float) -> void:
	var vs := get_viewport().get_visible_rect().size
	var view := Vector2(vs.x / vs.y, 1.0) * zoom * pic_k     # сколько px полотна видно
	if cam_free.is_finite():
		pass                              # камера проверки (crowd.gd) стоит на месте
	elif cam_table.is_empty() or not cam_table_for.is_equal_approx(view):
		_cam_need(view)
	var goal := pic_size / 2.0
	if cam_free.is_finite():
		goal = cam_free
		cam_px = goal
	elif player:
		var gw := int(ceil(pic_size.x / CAM_G)) + 1
		var gh := int(ceil(pic_size.y / CAM_G)) + 1
		var g := (_obj_px(player.position + Vector3.UP * 0.85) / CAM_G).clamp(Vector2.ZERO, Vector2(gw - 1.001, gh - 1.001))
		var i := int(g.y) * gw + int(g.x)
		var f := g - g.floor()
		goal = cam_table[i].lerp(cam_table[i + 1], f.x).lerp(cam_table[i + gw].lerp(cam_table[i + gw + 1], f.x), f.y)
	cam_px = goal if not cam_px.is_finite() else cam_px.lerp(goal, 1.0 - exp(-dt * 4.0))
	# центр — на целый пиксель экрана: картина не мерцает при движении
	var pp := vs.y / view.y
	var q := ((cam_px - view / 2.0) * pp).round() / pp + view / 2.0
	var b := cam.global_transform.basis
	var d := (q - pic_size / 2.0) / pic_k
	cam_target = pic_c + b.x * d.x - b.y * d.y
	# сдвиг вдоль экрана уводит точку под землю, и далеко на юге герой оказывался за спиной камеры —
	# возвращаем её на землю вдоль взгляда: на экране ничего не меняется
	cam_target -= b.z * (cam_target.y / b.z.y)
	_cam_place()
	for m in _pnt_mats():
		m.set_shader_parameter("uv_o", (q - view / 2.0) / pic_size)
		m.set_shader_parameter("uv_s", view / pic_size)


func _painted_setup() -> void:
	_mosaic()
	story = preload("res://scripts/story.gd").new()
	add_child(story)
	story.setup(self)
	var occ_shader := preload("res://scripts/painted_occ.gdshader")
	pnt_occ = ShaderMaterial.new()       # стены и крыши домов: в ореоле растворяются
	pnt_occ.shader = occ_shader
	pnt_solid = ShaderMaterial.new()     # всё остальное: просто перекрывает
	pnt_solid.shader = occ_shader
	pnt_bg = ShaderMaterial.new()
	pnt_bg.shader = preload("res://scripts/painted_bg.gdshader")
	pnt_halo = ShaderMaterial.new()
	pnt_halo.shader = preload("res://scripts/painted_halo.gdshader")
	pnt_halo.render_priority = 1
	pnt_halo.set_shader_parameter("sand_tex", load("res://painted/sand.jpg"))
	pnt_occ.next_pass = pnt_halo
	pnt_occ.set_shader_parameter("halo_on", true)
	if obj_on:
		pnt_prop = ShaderMaterial.new()
		pnt_prop.shader = occ_shader
		pnt_prop.set_shader_parameter("obj_ch", 1)
	var fog := _fog_tex()
	for m in _pnt_mats():
		m.set_shader_parameter("pic_px", pic_size)
		m.set_shader_parameter("col_tex", sheet.col)
		m.set_shader_parameter("mask_tex", sheet.mask)
		m.set_shader_parameter("house_tex", sheet.mask)
		m.set_shader_parameter("idx_tex", sheet.idx_tex)
		m.set_shader_parameter("fog_tex", fog)
		m.set_shader_parameter("fade", pnt_fades)
	_conts_setup()
	_occlude(self)
	# фон под 3D
	var layer := CanvasLayer.new()
	layer.layer = -1
	add_child(layer)
	var r := TextureRect.new()
	r.texture = ImageTexture.create_from_image(Image.create(1, 1, false, Image.FORMAT_L8))
	r.material = pnt_bg
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(r)
	# свет: каркас без тонмаппинга (пиксели картинки как есть), тень героя — на прозрачном «ловце»
	for n in get_children():
		if n is WorldEnvironment:
			var env: Environment = n.environment
			env.background_mode = Environment.BG_CANVAS
			env.background_canvas_max_layer = -1
			env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
			env.tonemap_exposure = 1.0
			env.adjustment_enabled = false
			env.ssao_enabled = false
			env.ambient_light_energy = 0.38     # больше — тёмное на фигурах выцветает, и они кажутся прозрачными
		if n is DirectionalLight3D:
			n.shadow_opacity = 0.7
			n.light_energy = 1.1
	var cm := ShaderMaterial.new()
	cm.shader = preload("res://scripts/shadow_catch.gdshader")
	var pm := PlaneMesh.new()
	pm.size = Vector2(W, H)
	var g := MeshInstance3D.new()
	g.mesh = pm
	g.position = Vector3(W / 2.0, 0.03, H / 2.0)
	g.material_override = cm
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.set_meta("noblock", true)
	add_child(g)
	# препятствия: стены и предметы каркаса, сверенные с картиной (painted_pipeline.md):
	# двойник, которого нет на картине, не мешает; нарисованное без двойника получает свою коробку;
	# пол, на котором нарисовано препятствие, занят, если каркас не прячет за ним героя законно
	astar.fill_solid_region(astar.region, false)
	if obj_on:
		_obj_reconcile()
	_block_meshes(self)
	_block_outside()
	if obj_on:
		_obj_block()
	_tall_setup()
	_traced_setup()
	_open_setup()
	_doors_setup()
	if arg("--dumpcanvas") != "":       # полотно на диск — для mosaic_tile.py
		for n in ["ext", "int", "bare"]:
			sheet.region(n, Rect2i(Vector2i.ZERO, Vector2i(pic_size))).save_png(arg("--dumpcanvas") + "/%s.png" % n)
		pic_cover.save_png(arg("--dumpcanvas") + "/cover.png")
		var bb := cam.global_transform.basis
		var o := Vector2(pic_c.dot(bb.x), -pic_c.dot(bb.y)) * pic_k - pic_size / 2.0
		print("KEY ", pnt.key)
		print("CANVAS %d %d %d %d" % [roundi(o.x), roundi(o.y), pic_size.x, pic_size.y])
		get_tree().quit()
		return
	if flags.has("--showgrid"):
		_show_grid()
	if arg("--dumpgrid") != "":         # занятые клетки → tools/godot/walk_check.py
		var rows := {"cell": CELL, "o": [0, 0], "solid": [], "obj": []}
		for x in range(astar.region.position.x, astar.region.end.x):
			for y in range(astar.region.position.y, astar.region.end.y):
				if astar.is_point_solid(Vector2i(x, y)):
					rows["obj" if obj_cells.has(Vector2i(x, y)) else "solid"].append([x, y])
		var gf := FileAccess.open(arg("--dumpgrid"), FileAccess.WRITE)
		gf.store_string(JSON.stringify(rows))
		gf.close()
		get_tree().quit()
		return
	if arg("--probe") != "":          # отладка: --probe=x,y;x,y — свободна ли точка пола
		for q in arg("--probe").split(";"):
			var v := q.split(",")
			var c := cell_of(Vector3(float(v[0]), 0, float(v[1])))
			print("PROBE ", q, " ", "свободно" if walkable(c) else "занято")
	if player and pnt.has("start"):
		player.position = Vector3(float(pnt.start[0]) + 0.5, 0, float(pnt.start[1]) + 0.5)
	if player and not trip.is_empty():
		player.position = Vector3(float(trip.start[0]), 0, float(trip.start[1]))
	elif player and arg("--start") != "":
		var v := arg("--start").split(",")
		player.position = Vector3(float(v[0]), 0, float(v[1]))
	if player and not walkable(cell_of(player.position)):
		player.position = nearest_free(player.position)
	if player:
		story.spawn()
		if pnt.has("zones") and arg("--crowd") == "":
			exits = Node3D.new()
			exits.set_script(load("res://scripts/exits.gd"))
			add_child(exits)
			exits.setup(self, pnt.zones)
	_cam_follow(0.0)
	if player and arg("--triptest") != "":
		var tt := Node.new()
		tt.set_script(load("res://scripts/opentest.gd"))
		add_child(tt)
		tt.trip(self)
	if player and flags.has("--opentest"):
		var ot := Node.new()
		ot.set_script(load("res://scripts/opentest.gd"))
		add_child(ot)
		ot.run(self)
	if player and arg("--crowd") != "":
		var cr := Node.new()
		cr.set_script(load("res://scripts/crowd.gd"))
		add_child(cr)
		cr.run.call_deferred(self)
		return
	if player:
		if arg("--go") != "":           # для проверок: --go=x,z — герой идёт сам
			var v := arg("--go").split(",")
			(func(): await get_tree().create_timer(0.5).timeout; _go_to(cell_of(Vector3(float(v[0]), 0, float(v[1]))), true)).call_deferred()


func _stencil_hero(n: Node) -> void:
	# герой пишет в трафарет 7: ореол никогда не рисует поверх него
	if n is MeshInstance3D:
		var mi: MeshInstance3D = n
		for i in mi.mesh.get_surface_count():
			var src := mi.get_active_material(i)
			if src is BaseMaterial3D:
				var m: BaseMaterial3D = src.duplicate()
				m.stencil_mode = BaseMaterial3D.STENCIL_MODE_CUSTOM
				m.stencil_flags = BaseMaterial3D.STENCIL_FLAG_WRITE
				m.stencil_compare = BaseMaterial3D.STENCIL_COMPARE_ALWAYS
				m.stencil_reference = 7
				mi.set_surface_override_material(i, m)
	for c in n.get_children():
		_stencil_hero(c)


func _open_setup() -> void:
	# «open» локации: многоугольники голой земли (общие px G). Каркас бывает выше нарисованного — без этого он срезал ноги
	# «notch» — низкие пролёты в задних стенах комнат: при снятой крыше стена там никого не прячет
	if pnt.has("open"):
		pnt_solid.set_shader_parameter("open_tex", _poly_tex(pnt.open))
	if pnt.has("notch"):
		var t := _poly_tex(pnt.notch)
		for m in [pnt_occ, pnt_solid, pnt_halo]:
			m.set_shader_parameter("notch_tex", t)


func _poly_tex(polys: Array) -> ImageTexture:
	var b := cam.global_transform.basis
	var o := Vector2(pic_c.dot(b.x), -pic_c.dot(b.y)) * pic_k - pic_size / 2.0
	var im := Image.create(int(ceil(pic_size.x / 4.0)), int(ceil(pic_size.y / 4.0)), false, Image.FORMAT_L8)
	for pl in polys:
		var ps := PackedVector2Array()
		var bb := Rect2(Vector2(float(pl[0][0]), float(pl[0][1])) - o, Vector2.ZERO)
		for q in pl:
			ps.append(Vector2(float(q[0]), float(q[1])) - o)
			bb = bb.expand(ps[-1])
		for x in range(int(bb.position.x / 4), int(bb.end.x / 4) + 1):
			for y in range(int(bb.position.y / 4), int(bb.end.y / 4) + 1):
				if Geometry2D.is_point_in_polygon(Vector2(x + 0.5, y + 0.5) * 4.0, ps) and x >= 0 and y >= 0 and x < im.get_width() and y < im.get_height():
					im.set_pixel(x, y, Color.WHITE)
	return ImageTexture.create_from_image(im)


func _traced_setup() -> void:
	# «traced» локации (tools/godot/trace_prop.py): силуэт тонкой вещи снят с картины — закрывает героя точно по веткам
	for d in pnt.get("traced", []):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var right := Vector3(1, 0, -1).normalized()
		for q in d.r:
			var a := right * float(q[0]) + Vector3.UP * float(q[1])
			var b := right * float(q[2]) + Vector3.UP * float(q[1])
			var c := right * float(q[2]) + Vector3.UP * float(q[3])
			var e := right * float(q[0]) + Vector3.UP * float(q[3])
			for v in [a, c, b, a, e, c]:
				st.set_normal(Vector3(1, 0, 1).normalized())
				st.add_vertex(v)
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		mi.position = Vector3(float(d.at[0]), 0, float(d.at[1]))
		mi.material_override = pnt_solid
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.set_meta("noblock", true)
		add_child(mi)


func _tall_setup() -> void:
	# «tall» локации: [вывеска, x0, z0, x1, z1, высота] — что в передней стене нарисовано выше среза (1 м):
	# дверь, столб. Видно только при снятой крыше: прячет тех, кто стоит за ним в доме
	for t in pnt.get("tall", []):
		for h in houses:
			if h.sign != t[0]:
				continue
			var mi := MeshInstance3D.new()
			var bm := BoxMesh.new()
			bm.size = Vector3(float(t[3]) - float(t[1]), float(t[5]), float(t[4]) - float(t[2]))
			mi.mesh = bm
			mi.position = Vector3((float(t[1]) + float(t[3])) / 2.0, float(t[5]) / 2.0, (float(t[2]) + float(t[4])) / 2.0)
			mi.material_override = pnt_occ
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.visible = false
			add_child(mi)
			_big(mi)
			if not h.has("tall"):
				h["tall"] = []
			h.tall.append(mi)


func _block_outside() -> void:
	# за край картины и в дома без нарисованного интерьера хода нет
	var reg := astar.region
	for x in range(reg.position.x, reg.end.x):
		for y in range(reg.position.y, reg.end.y):
			var p := cell_pos(Vector2i(x, y))
			if not _covered(_obj_px(p)) or not _covered(_obj_px(p + Vector3.UP * 1.0)):
				astar.set_point_solid(Vector2i(x, y), true)
	var F := int(round(1.0 / CELL))
	for r in pnt.get("solid", []):       # пустоты каркаса, куда заходить незачем: нутро скалы за воротами
		for x in range(int(float(r[0]) * F), int(float(r[2]) * F)):
			for y in range(int(float(r[1]) * F), int(float(r[3]) * F)):
				_solid(Vector2i(x, y))
	for h in houses:
		if not pnt_signs.has(h.sign) and not data.get("indoor", false):    # «внутри» (подвал, школа) крыш нет: все комнаты — пол
			for x in range(h.rect.position.x * F, h.rect.end.x * F):
				for y in range(h.rect.position.y * F, h.rect.end.y * F):
					_solid(Vector2i(x, y))


const AGENT_R := 0.22    # полуширина героя: препятствия раздуваются на неё — тело не входит в вещь


func _part_name(mi: Node) -> String:
	var nm := String(mi.name)
	var p := mi.get_parent()
	if p and not (p is MeshInstance3D) and nm.begins_with("Mesh"):
		nm = String(p.name)
	return nm


func _world_box(mi: MeshInstance3D) -> Array:
	# [нижняя высота, верхняя высота, след на полу (выпуклый)]
	var bb := mi.get_aabb()
	var xf := mi.global_transform
	var lo := INF
	var hi := -INF
	var pts := PackedVector2Array()
	for i in 8:
		var q := xf * bb.get_endpoint(i)
		lo = min(lo, q.y)
		hi = max(hi, q.y)
		pts.append(Vector2(q.x, q.z))
	return [lo, hi, Geometry2D.convex_hull(pts)]


func _block_meshes(n: Node) -> void:
	if n.get_script() == ActorScript:
		return
	if n is MeshInstance3D and not n.get_meta("noblock", false) and not n.get_meta("ground", false):
		var nm := _part_name(n)
		var skip := "curtain" in nm or nm.begins_with("floor") or (nm.begins_with("roof") and not "leanpost" in nm)
		if flags.has("--blockdebug"):
			var w0 := _world_box(n)
			var hb: PackedVector2Array = w0[2]
			var lo0 := Vector2(INF, INF)
			var hi0 := Vector2(-INF, -INF)
			for v in hb:
				lo0 = lo0.min(v)
				hi0 = hi0.max(v)
			if lo0.x < 36 and hi0.x > 23 and lo0.y < 43 and hi0.y > 33:
				print("BLK ", nm, " skip=", skip, " y=", snapped(w0[0], 0.01), "..", snapped(w0[1], 0.01), " xz=", lo0.snapped(Vector2(0.01, 0.01)), "..", hi0.snapped(Vector2(0.01, 0.01)))
		if not skip:
			var wb := _world_box(n)
			if wb[1] > 0.08 and wb[0] < 1.6:   # не плоское (мостки, коврики) и не над головой
				var mi: MeshInstance3D = n
				blk_aabbs.append(mi.global_transform * mi.get_aabb())
				var grown := Geometry2D.offset_polygon(wb[2], AGENT_R)
				if not grown.is_empty():
					var poly: PackedVector2Array = grown[0]
					var lo := Vector2(INF, INF)
					var hi := Vector2(-INF, -INF)
					for v in poly:
						lo = lo.min(v)
						hi = hi.max(v)
					for cx in range(int(floor(lo.x / CELL)), int(ceil(hi.x / CELL))):
						for cy in range(int(floor(lo.y / CELL)), int(ceil(hi.y / CELL))):
							if Geometry2D.is_point_in_polygon(Vector2((cx + 0.5) * CELL, (cy + 0.5) * CELL), poly):
								_solid(Vector2i(cx, cy))
	for c in n.get_children():
		_block_meshes(c)


# --- нарисованный мир: правда о предметах — на картине (docs/furnish/painted_pipeline.md) ---------------

const FOOT := [Vector3.ZERO, Vector3(0.12, 0, 0), Vector3(-0.12, 0, 0), Vector3(0, 0, 0.12), Vector3(0, 0, -0.12)]


func _pnt_mats() -> Array[ShaderMaterial]:
	var out: Array[ShaderMaterial] = [pnt_occ, pnt_solid, pnt_bg, pnt_halo]
	if pnt_prop:
		out.append(pnt_prop)
	return out


func _prop_mat(n: Node, prop: bool) -> ShaderMaterial:
	# предмет прячет героя только там, где на картине нарисован предмет (а не пустой пол или соседняя вещь)
	if not prop or pnt_prop == null:
		return pnt_solid
	return pnt_prop


func _obj_px(p: Vector3) -> Vector2:
	# точка мира → пиксель полотна; от окна и места камеры не зависит (как px2map.py)
	var b := cam.global_transform.basis
	var v := p - pic_c
	return pic_size / 2.0 + Vector2(v.dot(b.x), -v.dot(b.y)) * pic_k


func _obj_hit(px: Vector2, ch: int) -> bool:
	# ch: 1 — нарисовано препятствие, 2 — бельё, 3 — любое (класс куска — в B: 60 / 120 / 180 плоское)
	var x := int(px.x)
	var y := int(px.y)
	if x < 0 or y < 0 or x >= int(pic_size.x) or y >= int(pic_size.y):
		return false
	var b := sheet.obj_at(Vector2i(x, y)).b8
	return (ch & 1 and b > 30 and b < 90) or (ch & 2 and b >= 90 and b < 150)


func _obj_id(px: Vector2) -> int:
	var c := sheet.obj_at(Vector2i(px))
	return c.r8 + 256 * c.g8


func _blocks(mi: MeshInstance3D) -> bool:
	# та же мерка, что в _block_meshes
	if mi.get_meta("noblock", false) or mi.get_meta("ground", false):
		return false
	var nm := _part_name(mi)
	if "curtain" in nm or nm.begins_with("floor") or (nm.begins_with("roof") and not "leanpost" in nm):
		return false
	var wb := _world_box(mi)
	return wb[1] > 0.08 and wb[0] < 1.6


func _collect_blockers(n: Node, out: Array[AABB]) -> void:
	if n.get_script() == ActorScript:
		return
	if n is MeshInstance3D and _blocks(n):
		var mi: MeshInstance3D = n
		out.append(mi.global_transform * mi.get_aabb())
	for c in n.get_children():
		_collect_blockers(c, out)


func _set_noblock(n: Node) -> void:
	n.set_meta("noblock", true)
	for c in n.get_children():
		_set_noblock(c)


func _ray_hits(p: Vector3, boxes: Array[AABB]) -> bool:
	# закрыта ли точка от камеры чем-то из boxes (луч от точки к камере)
	var d := cam.global_transform.basis.z.normalized()
	for bb in boxes:
		if bb.has_point(p):
			continue
		if bb.intersects_ray(p, d) != null:
			return true
	return false


func _screen_hull(bb: AABB) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 8:
		pts.append(_obj_px(bb.get_endpoint(i)))
	return Geometry2D.convex_hull(pts)


func _hull_cover(hull: PackedVector2Array) -> float:
	# доля проекции двойника, где на картине нарисовано препятствие или бельё; -1 — вне кадра
	var r := Rect2(hull[0], Vector2.ZERO)
	for v in hull:
		r = r.expand(v)
	var st := maxf(1.0, sqrt(r.get_area() / 400.0))
	var inside := 0
	var hit := 0
	var y := r.position.y + st * 0.5
	while y < r.end.y:
		var x := r.position.x + st * 0.5
		while x < r.end.x:
			var q := Vector2(x, y)
			if _has_obj(q) and Geometry2D.is_point_in_polygon(q, hull):
				inside += 1
				if _obj_hit(q, 3):
					hit += 1
			x += st
		y += st
	return -1.0 if inside == 0 else float(hit) / inside


var own_nodes: Array[Node3D] = []
var own_boxes: Array = []


func _solid_mat(n: Node) -> void:
	if n is MeshInstance3D and n.material_override == pnt_prop:
		n.material_override = pnt_solid
		_big(n)
	for c in n.get_children():
		_solid_mat(c)


func _set_own(n: Node, id: int) -> void:
	if n is GeometryInstance3D:
		(n as GeometryInstance3D).set_instance_shader_parameter("own_id", float(id))
	for c in n.get_children():
		_set_own(c, id)


func _ray_depth(q: Vector2, boxes: Array) -> float:
	# расстояние от камеры до двойника по лучу через пиксель q кадра
	var b := cam.global_transform.basis
	var d := (q - pic_size / 2.0) / pic_k
	var o := pic_c + b.x * d.x - b.y * d.y + b.z * 100.0
	var best := INF
	for bb in boxes:
		var hit = (bb as AABB).intersects_ray(o, -b.z)
		if hit != null:
			best = minf(best, ((hit as Vector3) - o).length())
	return best


# мелкий мусор: ниже колена и уже шага — по нему ходят. Бочки, ящики, урны, табуреты выше — препятствие
const LITTER_H := 0.42
const LITTER_W := 0.65
var tall_ids := {}            # столб, вешалка: верхушка на экране накрывает дальний пол — он свободен
var litter_ids := {}          # куски картины, которые не мешают


func _is_litter(bb: AABB) -> bool:
	return bb.position.y < 0.3 and bb.end.y < LITTER_H and maxf(bb.size.x, bb.size.z) < LITTER_W


func _is_flat(p: Vector3) -> bool:
	# «flat» локации: нарисованное плоское (люк в полу) — прямоугольники [x0, z0, x1, z1], по ним ходят
	for f in pnt.get("flat", []):
		if p.x >= f[0] and p.z >= f[1] and p.x <= f[2] and p.z <= f[3]:
			return true
	return false


func _obj_reconcile() -> void:
	# 1) двойник, под которым на картине нет ни препятствия, ни белья, — призрак: художник его не нарисовал
	#    (или нарисовал плоским мусором) — не мешает ходить и не прячет героя
	var seen: Array[AABB] = []
	for n in get_children():
		if not n.get_meta("prop", false):
			_collect_blockers(n, seen)          # стены и дома
	var hulls: Array[PackedVector2Array] = []
	var ghosts := PackedStringArray()
	var litter := 0
	var live: Array[AABB] = []
	for n in get_children():
		if not n.get_meta("prop", false) or not (n is Node3D):
			continue
		var bbs: Array[AABB] = []
		_collect_blockers(n, bbs)
		if bbs.is_empty():
			# навес, козырёк: ходить не мешает, но там, где масок предметов нет, прячет героя как стена
			var mis: Array = [n] if n is MeshInstance3D else n.find_children("*", "MeshInstance3D", true, false)
			for mi in mis:
				if _hull_cover(_screen_hull(mi.global_transform * mi.get_aabb())) < 0.0:
					_solid_mat(mi)
			continue
		var bb := bbs[0]
		for b in bbs:
			bb = bb.merge(b)
		if n.get_meta("weed", false) or _is_litter(bb):
			# кирпич, банка, обломок: перешагивает — не мешает ходить и не прячет ноги
			_set_noblock(n)
			n.visible = false
			litter += 1
			continue
		var hull := _screen_hull(bb)
		var cov := _hull_cover(hull)
		if flags.has("--objdebug"):
			print("OBJDBG ", n.name, " c=", bb.get_center().snapped(Vector3.ONE * 0.01), " size=", bb.size.snapped(Vector3.ONE * 0.01), " cov=", snapped(cov, 0.01), " hidden=", _ray_hits(bb.get_center(), seen))
		if cov >= 0.0 and cov < 0.2 and not n.get_meta("keep", false) and not _ray_hits(bb.get_center(), seen):
			_set_noblock(n)
			n.visible = false
			ghosts.append("%s %.1f,%.1f" % [n.name, bb.get_center().x, bb.get_center().z])
		else:
			if cov < 0.0 or n.get_meta("keep", false):            # маски предметов тут нет — прячет героя целиком, как стена
				_solid_mat(n)
			hulls.append(hull)
			live.append_array(bbs)
			own_nodes.append(n)
			own_boxes.append(bbs)
	seen.append_array(live)
	# 2) нарисованное препятствие без двойника — своя невидимая коробка по пятну, если его низ — на видимом полу
	#    (иначе пятно висит на стене или стоит на другой вещи — тогда хватит правила пола ниже)
	var autos := PackedStringArray()
	for c in pnt.comps:
		var pts: Array = c.pts
		if float(c.box[2]) < LITTER_W and float(c.box[3]) < LITTER_H:
			for id in c.get("ids", []):
				litter_ids[int(id)] = true
			continue
		if float(c.box[2]) < 1.0 and float(c.box[3]) > 1.2 and float(c.box[3]) > float(c.box[2]) * 2.0:
			for id in c.get("ids", []):
				tall_ids[int(id)] = Vector2(float(c.box[0]), float(c.box[1]))
		var cov := 0
		for p in pts:
			var q := Vector2(float(p[0]), float(p[1]))
			for h in hulls:
				if Geometry2D.is_point_in_polygon(q, h):
					cov += 1
					break
		if cov * 2 >= pts.size():
			continue
		var b: Array = c.box
		var sz := float(b[2])
		var hh := float(b[3])
		var base := Vector3(float(b[0]), 0.02, float(b[1]))
		var inside := false
		for bb in seen:
			if bb.has_point(base):
				inside = true
		if inside or _ray_hits(base, seen):
			continue
		var bx := box(Vector3(sz, hh, sz), Vector3(base.x, hh / 2.0, base.z), Color(1, 0, 1))
		bx.set_meta("prop", true)
		bx.set_meta("auto", true)
		bx.material_override = pnt_prop
		bx.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var abb := bx.global_transform * bx.get_aabb()
		hulls.append(_screen_hull(abb))
		own_nodes.append(bx)
		own_boxes.append([abb] as Array[AABB])
		autos.append("%.1f,%.1f %.2fx%.2f" % [base.x, base.z, sz, hh])
	print("OBJ мелкий мусор (по нему ходят): %d вещей, %d пятен" % [litter, litter_ids.size()])
	print("OBJ призраки (в каркасе есть, на картине нет): ", ghosts.size(), " ", ghosts)
	print("OBJ свои коробки (на картине есть, в каркасе нет): ", autos.size(), " ", autos)
	# 3) хозяин каждого куска картины — двойник, который ближе всех к камере под большинством его точек
	# голосуют только двойники того же рода: бельё (полотно верёвки) — за куски-бельё, вещи — за куски-вещи;
	# иначе полотно перед тазом «забирает» таз и рисует его поверх героя, стоящего между ними
	var is_hang := []
	for n in own_nodes:
		is_hang.append(bool(n.get_meta("hang", false)))
	var owner := {}
	for pc in pnt.pieces:
		var votes := {}
		var pts: Array = pc.pts
		var want_hang := int(pc.cls) == 2
		for p in pts:
			var q := Vector2(float(p[0]), float(p[1]))
			var best := -1
			var bd := INF
			for i in hulls.size():
				if is_hang[i] != want_hang:
					continue
				if Geometry2D.is_point_in_polygon(q, hulls[i]):
					var d := _ray_depth(q, own_boxes[i])
					if d < bd:
						bd = d
						best = i
			if best >= 0:
				votes[best] = votes.get(best, 0) + 1
		var top := -1
		for i in votes:
			if top < 0 or votes[i] > votes[top]:
				top = i
		if top >= 0 and votes[top] * 4 >= pts.size():
			owner[int(pc.id)] = top + 1
	# 4) хозяин по пикселям: пиксель куска рисует хозяин куска, если его двойник этот пиксель накрывает;
	# иначе — ближайший к камере двойник, который накрывает (кусок «столб+кронштейн+фонарь» слился в один,
	# хозяин — столб, а фонарь на картине рисует коробка фонаря)
	var t0 := Time.get_ticks_msec()
	var cdir := cam.global_transform.basis.z.normalized()
	# половины одной вещи (стойка из двух моделей): вплотную и одной высоты — хозяин у них общий
	var twin := PackedInt32Array()
	var whole: Array[AABB] = []
	for i in own_boxes.size():
		var u: AABB = own_boxes[i][0]
		for x in own_boxes[i]:
			u = u.merge(x)
		whole.append(u)
		twin.append(i)
		for j in i:
			if u.size.y > 0.6 and is_hang[i] == is_hang[j] and absf(u.end.y - whole[j].end.y) < 0.25 and u.grow(0.03).intersects(whole[j]):
				twin[i] = twin[j]
				break
	var depth := PackedFloat32Array()
	for i in hulls.size():
		depth.append(-cdir.dot(_aabbs_center(own_boxes[i])))
	# пиксель куска рисует хозяин, если его двойник пиксель накрывает; иначе — ближайший к камере накрывающий
	# двойник НА ТОЙ ЖЕ ГЛУБИНЕ (±0.5 м): это та же вещь, слившаяся на картине (столб+кронштейн+фонарь),
	# а вещь заметно ближе (стойка перед тазом) чужие пиксели не рисует — герой между ними виден
	# считаем по кускам полотна (sheet.gd): массив на всё полотно занимал 750 МБ
	var frs := []
	for hl in hulls:
		var mx := _minmax(hl, 0)
		var my := _minmax(hl, 1)
		frs.append(Rect2(mx.x, my.x, mx.y - mx.x, my.y - my.x) if hl.size() > 2 else Rect2(-9, -9, 0, 0))
	var full: int = sheet.FULL
	var none := PackedByteArray()
	none.resize(full * full * 2)
	none.fill(255)
	var own := sheet._array(sheet.obj.size() + 1, Image.FORMAT_RG8, Color.WHITE)
	var oidx := Image.create(sheet.grid.x, sheet.grid.y, false, Image.FORMAT_RF)
	var probe := Vector2i(-1, -1)
	if arg("--ownprobe") != "":
		var v := arg("--ownprobe").split(",")
		probe = Vector2i(int(v[0]), int(v[1]))
	var li := 0
	for cell in sheet.obj:
		li += 1
		var o0: Vector2i = cell * sheet.CH - Vector2i.ONE         # левый верхний px куска вместе с каймой
		var ld: PackedByteArray = sheet.obj[cell].get_data()
		var od := none.duplicate()
		for k in full * full:
			if ld[k * 3] or ld[k * 3 + 1]:
				od[k * 2] = 0
				od[k * 2 + 1] = 0
		var fbd := PackedFloat32Array()
		fbd.resize(full * full)
		fbd.fill(INF)
		var cr := Rect2(o0, Vector2(full, full))
		for i in hulls.size():
			if not cr.intersects(frs[i], true):
				continue
			var hl: PackedVector2Array = hulls[i]
			if hl.size() < 3:
				continue
			var y0 := maxi(0, int(floor(frs[i].position.y)) - o0.y)
			var y1 := mini(full - 1, int(ceil(frs[i].end.y)) - o0.y)
			for y in range(y0, y1 + 1):
				var xr := _hull_row(hl, y + o0.y + 0.5)
				if xr.x > xr.y:
					continue
				for x in range(maxi(0, int(ceil(xr.x - 0.5)) - o0.x), mini(full - 1, int(floor(xr.y - 0.5)) - o0.x) + 1):
					var k := y * full + x
					var id := ld[k * 3] + 256 * ld[k * 3 + 1]
					if id == 0:
						continue
					var o: int = owner.get(id, 0)
					if o == i + 1:
						fbd[k] = -INF          # хозяин нарисован — подмена не перебьёт
						od[k * 2] = (twin[i] + 1) % 256
						od[k * 2 + 1] = (twin[i] + 1) / 256
					elif o > 0 and is_hang[i] == is_hang[o - 1] and (absf(depth[i] - depth[o - 1]) < 0.5 or twin[i] == twin[o - 1]) and depth[i] < fbd[k]:
						fbd[k] = depth[i]
						od[k * 2] = (twin[i] + 1) % 256
						od[k * 2 + 1] = (twin[i] + 1) / 256
		if probe.x >= 0 and probe / sheet.CH == cell:
			var k := (probe.y - o0.y) * full + probe.x - o0.x
			var id := ld[k * 3] + 256 * ld[k * 3 + 1]
			var o: int = owner.get(id, 0)
			print("OWNPROBE piece ", id, " owner ", o, " ", own_nodes[o - 1].name if o > 0 else "-", " d=", depth[o - 1] if o > 0 else 0.0, " box ", own_boxes[o - 1] if o > 0 else [],
				" | рисует ", od[k * 2] + 256 * od[k * 2 + 1])
		own.update_layer(Image.create_from_data(full, full, false, Image.FORMAT_RG8, od), li)
		oidx.set_pixelv(cell, Color(li, 0, 0))
	pnt_prop.set_shader_parameter("own_tex", own)
	pnt_prop.set_shader_parameter("own_idx", ImageTexture.create_from_image(oidx))
	print("OBJ хозяева по пикселям: %d мс" % (Time.get_ticks_msec() - t0))
	for i in own_nodes.size():
		_set_own(own_nodes[i], twin[i] + 1)
	print("OBJ куски картины с хозяином: %d из %d" % [owner.size(), pnt.pieces.size()])


func _aabbs_center(bbs: Array) -> Vector3:
	var c := Vector3.ZERO
	for bb in bbs:
		c += (bb as AABB).get_center()
	return c / max(1, bbs.size())


func _minmax(pts: PackedVector2Array, axis: int) -> Vector2:
	var r := Vector2(INF, -INF)
	for v in pts:
		r.x = min(r.x, v[axis])
		r.y = max(r.y, v[axis])
	return r


func _hull_row(hl: PackedVector2Array, y: float) -> Vector2:
	# пересечение строки y с выпуклым многоугольником: [x_min, x_max]
	var r := Vector2(INF, -INF)
	for i in hl.size():
		var a := hl[i]
		var b := hl[(i + 1) % hl.size()]
		if (a.y <= y and b.y >= y) or (b.y <= y and a.y >= y):
			var x := a.x if absf(b.y - a.y) < 1e-6 else a.x + (b.x - a.x) * (y - a.y) / (b.y - a.y)
			r.x = min(r.x, x)
			r.y = max(r.y, x)
	return r


func _obj_block() -> void:
	# пол, где под ногами героя нарисовано препятствие, занят — если только каркас не прячет его законно
	# (за двойником стоять можно: он закроет ноги; на самом нарисованном предмете — нельзя)
	var reg := astar.region
	var t0 := Time.get_ticks_msec()
	var n := 0
	var w := int(pic_size.x)
	var h := int(pic_size.y)
	for x in range(reg.position.x, reg.end.x):
		for y in range(reg.position.y, reg.end.y):
			var c := Vector2i(x, y)
			if astar.is_point_solid(c):
				continue
			var f := cell_pos(c)
			var p0 := _obj_px(f)
			if p0.x < -20 or p0.y < -20 or p0.x > w + 20 or p0.y > h + 20:
				continue
			if _is_flat(f):
				continue
			for o in FOOT:
				var q: Vector3 = f + o
				if not _obj_hit(_obj_px(q), 1):
					continue
				var id := _obj_id(_obj_px(q))
				if tall_ids.has(id) and tall_ids[id].distance_to(Vector2(q.x, q.z)) > 0.8:
					continue
				if not litter_ids.has(id) and not _ray_hits(q + Vector3.UP * 0.02, blk_aabbs):
					_solid(c)
					obj_cells[c] = true
					n += 1
					break
	print("OBJ пол под нарисованным: %d клеток, %d мс" % [n, Time.get_ticks_msec() - t0])


func nearest_free(p: Vector3) -> Vector3:
	# ближайшая свободная клетка (герой появился или застрял в занятой)
	var c0 := cell_of(p)
	for r in range(1, 16):
		var best := Vector2i(-1, -1)
		var bd := INF
		for dx in range(-r, r + 1):
			for dy in range(-r, r + 1):
				if max(abs(dx), abs(dy)) != r:
					continue
				var c := c0 + Vector2i(dx, dy)
				if walkable(c) and Vector2(dx, dy).length() < bd:
					bd = Vector2(dx, dy).length()
					best = c
		if bd < INF:
			return cell_pos(best)
	return p


func _show_grid() -> void:
	# отладка: красные точки — куда герою нельзя
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var q := QuadMesh.new()
	q.size = Vector2(CELL * 0.5, CELL * 0.5)
	q.orientation = PlaneMesh.FACE_Y
	mm.mesh = q
	var cells: Array[Vector2i] = []
	var reg := astar.region
	for x in range(reg.position.x, reg.end.x):
		for y in range(reg.position.y, reg.end.y):
			if astar.is_point_solid(Vector2i(x, y)):
				cells.append(Vector2i(x, y))
	mm.instance_count = cells.size()
	for i in cells.size():
		mm.set_instance_transform(i, Transform3D(Basis(), cell_pos(cells[i]) + Vector3.UP * 0.05))
		mm.set_instance_color(i, Color(1, 0.85, 0) if obj_cells.has(cells[i]) else Color(1, 0.1, 0.1))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.no_depth_test = true
	mi.material_override = m
	add_child(mi)


const BIG_H := 1.5       # выше — прячет человека: за таким включается ореол

func _big(mi: MeshInstance3D) -> void:
	# крупное (скала, дом, навес, бак, забор, палатка) растворяется в ореоле; сетка-рабица и мелочь — нет
	var bb := mi.global_transform * mi.get_aabb()
	if bb.end.y < BIG_H or maxf(bb.size.x, bb.size.z) < 0.7 or "chain" in str(mi.get_path()) or mi.mesh == null:
		return
	mi.material_override = pnt_occ
	var tm := mi.mesh.generate_triangle_mesh()
	if tm:
		big.append({"mi": mi, "tm": tm, "bb": bb, "inv": mi.global_transform.affine_inverse()})


func _hidden(p: Vector3) -> bool:
	# закрыт ли человек: грудь и голова, лучом к камере по треугольникам крупных вещей
	var dir := cam.global_transform.basis.z.normalized()
	var n := 0
	for y in [0.75, 1.15, 1.55]:
		var a: Vector3 = p + Vector3.UP * y
		for b in big:
			if not b.mi.is_visible_in_tree() or not b.bb.intersects_segment(a, a + dir * 60.0):
				continue
			var hit: Dictionary = b.tm.intersect_segment(b.inv * a, b.inv * (a + dir * 60.0))
			if hit.is_empty():
				continue
			var cut = b.mi.get_instance_shader_parameter("cut_y")
			if cut != null and (b.mi.global_transform * Vector3(hit.position)).y > float(cut):
				continue
			n += 1
			break
	return n >= 2


func _spots(dt: float) -> void:
	# кого открывает ореол: герой всегда, прочие — пока дерутся (actor.fighting)
	var vs := get_viewport().get_visible_rect().size
	var out := PackedVector4Array()
	var who: Array = [player] if player and not cam_free.is_finite() else []
	for a in get_tree().get_nodes_in_group("fighting"):
		if a != player:
			who.append(a)
	for a in who:
		if not a.has_meta("stencil"):
			a.set_meta("stencil", true)
			_stencil_hero(a)
		var px: Vector2 = cam.unproject_position(a.position + Vector3.UP * 0.85)
		if not Rect2(Vector2.ZERO, vs).grow(150).has_point(px):
			continue
		a.halo = move_toward(a.halo, 1.0 if _hidden(a.position) else 0.0, dt / 0.25)
		if a.halo > 0.0 and out.size() < 12:
			out.append(Vector4(px.x, px.y, 1.1 * vs.y / zoom * ease(a.halo, -1.8), a.position.x + a.position.z))
	var n := out.size()
	out.resize(12)
	for m in [pnt_occ, pnt_halo]:
		m.set_shader_parameter("spot_n", n)
		m.set_shader_parameter("spots", out)


func _egg_part(n: Node) -> bool:
	# в ореоле растворяются стены и крыши домов (у нарисованного дома под ними — картинка «без стен»)
	for h in houses:
		if h.get("glb", false) and (h.roof == n or h.roof.is_ancestor_of(n)):
			return not _part_name(n).begins_with("floor")
	return false


func _occlude(n: Node, prop := false) -> void:
	if n.get_script() == ActorScript:
		return
	prop = prop or n.get_meta("prop", false)
	if prop and pnt.get("props3d", false):
		# предметы — настоящие 3D поверх нарисованной коробки дома: свой свет и тени
		if n is Label3D or n is OmniLight3D or n is SpotLight3D:
			n.visible = false
		for c in n.get_children():
			_occlude(c, true)
		return
	if n is MeshInstance3D:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var wb := _world_box(n)
		if n.get_meta("ground", false) or wb[1] < 0.06 or _part_name(n).begins_with("floor") or "curtain" in _part_name(n):
			n.visible = false            # земля, пол, плоское и ткань — только на картинке
		else:
			n.material_override = pnt_occ if _egg_part(n) else _prop_mat(n, prop)
			if n.material_override != pnt_prop:
				_big(n)
	elif n is Label3D or n is OmniLight3D or n is SpotLight3D or n is GPUParticles3D or n is CPUParticles3D:
		n.visible = false
	for c in n.get_children():
		_occlude(c, prop)


func _painted_process(dt: float) -> void:
	if flags.has("--roofmap") and not has_meta("roofmap"):
		set_meta("roofmap", true)
		for h in houses:
			if pnt_signs.has(h.sign):
				for z in range(h.rect.position.y * 2 - 6, h.rect.end.y * 2 + 6):
					var row := "%5.1f " % (z / 2.0 + 0.25)
					for x in range(h.rect.position.x * 2 - 6, h.rect.end.x * 2 + 6):
						var r: bool = h.rect.grow(-1).has_point(Vector2i(floori(x / 2.0), floori(z / 2.0)))
						var u := _under_roof(h, Vector3(x / 2.0 + 0.25, 0, z / 2.0 + 0.25))
						var fr := walkable(cell_of(Vector3(x / 2.0 + 0.25, 0, z / 2.0 + 0.25)))
						row += "x" if not fr else ("#" if r and u else ("R" if r else ("u" if u else ".")))
					print(row)
	var inside := false
	var in_sign := ""
	if player:
		for h in houses:
			var on: bool = _under_roof(h, player.position)
			_cut(h, on)
			if on and pnt_signs.has(h.sign):
				inside = true
				in_sign = h.sign
	# у каждого дома сцены своя крыша: в одном гаснет, в другом возвращается
	pnt_fade = 0.0
	var eased := PackedFloat32Array()
	eased.resize(16)
	for i in pnt_signs.size():
		pnt_fades[i] = move_toward(pnt_fades[i], 1.0 if inside and pnt_signs[i] == in_sign else 0.0, dt / 0.45)
		eased[i] = ease(pnt_fades[i], -1.8)
		pnt_fade = maxf(pnt_fade, pnt_fades[i])
	for m in _pnt_mats():
		m.set_shader_parameter("fade", eased)
	_cam_follow(dt)
	_spots(dt)
	if flags.has("--camlog") and player:
		print("CAM %.3f %.1f %.1f  герой %.2f %.2f" % [dt, cam_px.x, cam_px.y, player.position.x, player.position.z])
	_conts_process(dt)
	hud.text = "FPS %d   %s\nWASD/стрелки или ЛКМ — идти, Shift — бегом; ЛКМ по сундуку, шкафу, ящику — обыскать; дверь — ЛКМ или E" % [Engine.get_frames_per_second(), "внутри" if inside else "снаружи"]


func _mask_mode(sign: String) -> void:
	# снимок маски: дом белым, остальное чёрным (для плавного снятия крыши)
	var black := StandardMaterial3D.new()
	black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	black.albedo_color = Color.BLACK
	var white := black.duplicate()
	white.albedo_color = Color.WHITE
	_paint_all(self, black)
	if sign == "*земля":              # белое — голая земля и дороги, чёрное — всё, что на ней стоит (ground.py)
		for n in find_children("*", "MeshInstance3D", true, false):
			if n.get_meta("ground", false) or (_world_box(n)[1] < 0.06 and not houses.any(func(h): return h.get("glb", false) and h.roof.is_ancestor_of(n))):
				n.material_override = white
	# --maskprops: белые вещи (дом чёрный и заслоняет); --maskhouse: дом целиком, ничто его не заслоняет
	if flags.has("--maskprops"):
		# только вещи снаружи стен: то, что видно в дверь и окна, остаётся частью дома
		var inner := Rect2()
		for r in data.roofs:
			if str(r.get("sign", "")) == sign:
				inner = Rect2(float(r.x0) + 0.5, float(r.y0) + 0.5, float(r.x1) - float(r.x0), float(r.y1) - float(r.y0))
		for n in get_children():
			if n.has_meta("prop") and n is Node3D:
				var p: Vector3 = n.global_position
				if not inner.has_point(Vector2(p.x, p.z)):
					_paint_all(n, white)
	for h in houses:
		if h.sign == sign:
			var whole: Node3D = h.get("root", h.roof)     # дом из коробок (без glb): стены и крыша — в root
			_paint_all(whole, black if flags.has("--maskprops") else white)
			var extra := []     # навесы и вывески из dress с пометкой "roof" — часть дома
			for mi in h.get("roof_parts", []):
				if not whole.is_ancestor_of(mi):
					extra.append(mi)
					mi.material_override = black if flags.has("--maskprops") else white
			if flags.has("--maskhouse"):
				for n in get_children():
					if n != whole and n is Node3D and not extra.has(n):
						n.visible = false
	for n in get_children():
		if n is WorldEnvironment:
			n.environment.background_color = Color(1, 0, 0) if sign == "*земля" else Color.BLACK
			n.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
			n.environment.tonemap_exposure = 1.0
			n.environment.adjustment_enabled = false
			n.environment.ssao_enabled = false


func _paint_all(n: Node, m: Material) -> void:
	if n is MeshInstance3D:
		n.material_override = m
	elif n is Label3D:
		n.visible = false
	for c in n.get_children():
		_paint_all(c, m)


func _soft_mask(img: Image) -> Image:
	# расширить на ~10 px и размыть края: нейросеть рисует свесы крыши шире каркаса
	var w := img.get_width()
	var h := img.get_height()
	var s := img.duplicate()
	s.convert(Image.FORMAT_L8)
	s.resize(w / 8, h / 8, Image.INTERPOLATE_BILINEAR)   # ~200×112
	var d := s.duplicate()
	for y in s.get_height():
		for x in s.get_width():
			var v := 0.0
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					var xx := clampi(x + dx, 0, s.get_width() - 1)
					var yy := clampi(y + dy, 0, s.get_height() - 1)
					v = max(v, s.get_pixel(xx, yy).r)
			d.set_pixel(x, y, Color(1, 1, 1) if v > 0.08 else Color(0, 0, 0))
	d.resize(w / 16, h / 16, Image.INTERPOLATE_BILINEAR)
	d.resize(w, h, Image.INTERPOLATE_BILINEAR)
	return d


# --- обыск: контейнеры нарисованной сцены ------------------------------------------
# Что открывается по логике (сундук, шкаф, тумбочка, ящик с крышкой) — имеет заплатку «открыто»,
# нарисованную нейросетью по вырезу картины (tools/godot/paint_open.sh); при обыске она вклеивается
# прямо в слои картины, поэтому заслонение героем работает как с остальной картиной.
# Открытое и без дверцы (ящик без крышки, бочка, мешок) обыскивается без анимации.

func _conts_setup() -> void:
	inventory = bag
	var was: Dictionary = world.get(scene_path().get_file(), {})      # вернулись: обысканное остаётся обысканным
	for c in conts:                    # собраны в _mosaic по всем кадрам
		c.loot = c.get("loot", {}).duplicate()
		if was.has(c.id):
			c.loot = was[c.id].loot
			c.searched = was[c.id].searched
			if was[c.id].opened:
				_cont_patch(c)
	for d in doors:
		if was.has(d.id):
			d.opened = was[d.id].opened
	var auto := arg("--open")          # для снимков: --open=trunk,stove — открыть сразу
	for c in conts:
		if auto == "all" or c.id in auto.split(","):
			_cont_patch(c)
	if arg("--search") != "":          # для снимков: герой идёт обыскивать (как клик по контейнеру)
		for c in conts:
			if c.id == arg("--search"):
				(func(): await get_tree().process_frame; _cont_click(c)).call_deferred()
	if arg("--loot") != "":            # для снимков: окно добычи контейнера
		for c in conts:
			if c.id == arg("--loot"):
				_loot_show.call_deferred(c)


func _paint_px(screen: Vector2) -> Vector2:
	var vs := get_viewport().get_visible_rect().size
	return _obj_px(cam_target) + (screen - vs / 2.0) / vs.y * zoom * pic_k


func _cont_seen(c) -> bool:
	# под крышей вещи не видно — значит, и мышь её не находит: ни подписи, ни щелчка. Снята крыша — всё доступно.
	# Дверь в дальней (северной, западной) стене крыша тоже заслоняет: снаружи она отзывается, только когда герой рядом
	if c.get("out", false) or c.has("talk") or data.get("indoor", false):    # «внутри» крыш нет — всё видно
		return true
	if not c.has("under"):
		c.under = ""
		c.back = false
		var q := Vector2(float(c.pos[0]), float(c.pos[1]))
		for r in data.roofs:
			var x0 := float(r.x0) + 0.5
			var z0 := float(r.y0) + 0.5
			var x1 := float(r.x1) + 0.5
			var z1 := float(r.y1) + 0.5
			if c.has("door"):
				if q.x > x0 - 0.3 and q.y > z0 - 0.3 and q.x < x1 - 0.3 and q.y < z1 - 0.3:
					c.under = str(r.get("sign", ""))
					c.back = q.x < x0 + 0.3 or q.y < z0 + 0.3
			elif q.x > x0 and q.y > z0 and q.x < x1 and q.y < z1:
				c.under = str(r.get("sign", ""))
	if c.under == "":
		return true
	for i in pnt_signs.size():
		if pnt_signs[i] == c.under and pnt_fades[i] > 0.5:
			return true
	return c.back and player != null and Vector2(player.position.x - float(c.pos[0]), player.position.z - float(c.pos[1])).length() < 3.0


func _cont_at(screen: Vector2):
	var p := _paint_px(screen)
	var best = null
	var bd := INF
	for c in conts + doors:
		if c.get("always", false):      # дверь на невидимой стене: распахнута навсегда, не щёлкается
			continue
		var h: Array = c.hit
		var r := Rect2(h[0], h[1], h[2], h[3])
		if r.has_point(p) and _cont_seen(c):
			var d := p.distance_to(r.get_center())
			if d < bd:
				bd = d
				best = c
	return best


func _conts_process(dt: float) -> void:
	if (conts.is_empty() and doors.is_empty()) or not ui_layer:
		return
	var mp := get_viewport().get_mouse_position()
	cont_hover = null if loot_box or (story and story.box) else _cont_at(mp)
	if tip == null:
		tip = Label.new()
		tip.add_theme_color_override("font_color", Color("f0d79a"))
		tip.add_theme_color_override("font_outline_color", Color.BLACK)
		tip.add_theme_constant_override("outline_size", 5)
		tip.add_theme_font_size_override("font_size", 18)
		ui_layer.add_child(tip)
	tip.visible = cont_hover != null
	if cont_hover != null:
		var done: bool = cont_hover.get("searched", false)
		if cont_hover.has("talk") or cont_hover.has("term"):
			tip.text = cont_hover.name + (" — поговорить" if cont_hover.has("talk") else " — включить")
		elif cont_hover.has("door"):
			tip.text = cont_hover.name + (" — закрыть" if cont_hover.get("opened", false) else " — открыть")
		else:
			tip.text = cont_hover.name + (" — закрыть" if cont_hover.get("opened", false) and not cont_hover.has("to") else "") + (" (обыскано)" if done and cont_hover.loot.is_empty() and not cont_hover.has("to") else "")
		tip.position = mp + Vector2(18, 8)
	elif exits and not loot_box and not (story and story.box):
		var z = exits.hover(mp)
		if z != null:
			tip.visible = true
			tip.text = ("Выход в мир: " if z.kind == "world" else "Переход: ") + z.name
			tip.add_theme_color_override("font_color", exits.TINT[z.kind])
			tip.position = mp + Vector2(18, 8)
	if cont_hover != null:
		tip.add_theme_color_override("font_color", Color("f0d79a"))
	Input.set_default_cursor_shape(Input.CURSOR_POINTING_HAND if cont_hover != null else Input.CURSOR_ARROW)
	if toast == null:                # сообщения — внизу посередине, над окном разговора не мешают
		toast = Label.new()
		toast.add_theme_color_override("font_color", Color("f0d79a"))
		toast.add_theme_color_override("font_outline_color", Color.BLACK)
		toast.add_theme_constant_override("outline_size", 6)
		toast.add_theme_font_size_override("font_size", 20)
		toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		toast.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		toast.mouse_filter = Control.MOUSE_FILTER_IGNORE
		toast.z_index = 5
		ui_layer.add_child(toast)
	var vw := get_viewport().get_visible_rect().size
	toast.size.x = minf(vw.x - 80.0, 900.0)
	toast.position = Vector2((vw.x - toast.size.x) / 2.0, (vw.y - 60.0 if story.who and not story.low else 64.0) if story and story.box else vw.y - 110.0)
	toast.text = msg
	if msg_t > 0.0:
		msg_t -= dt
		if msg_t <= 0.0:
			msg = ""
	if cont_go != null and player:
		if player.steer != Vector3.ZERO:
			cont_go = null               # пошёл клавишами — передумал
			door_then = null
		elif player.path.is_empty() and cell_of(player.position) == cont_cell:
			var c = cont_go
			cont_go = null
			_cont_open(c)


func _cont_click(c, then = null) -> void:
	_loot_close()
	door_then = then
	var p := Vector3(float(c.pos[0]), 0, float(c.pos[1]))
	var here := cell_of(player.position)
	if c.has("talk"):
		_talk_click(c, p, here)
		return
	# клетка рядом с предметом, с которой до него дотянуться: свободная, без стены между
	var best := Vector2i(-1, -1)
	var bd := INF
	var far := 2.0 if c.has("door") else 1.4     # у двери: рядом с проёмом, но не в нём — иначе сам ей мешаешь
	var r := int(ceil(far / CELL))
	var c0 := cell_of(p)
	for dx in range(-r, r + 1):
		for dz in range(-r, r + 1):
			var k := c0 + Vector2i(dx, dz)
			if not walkable(k):
				continue
			var kp := cell_pos(k)
			var d := Vector2(kp.x - p.x, kp.z - p.z).length()
			if d > far or d >= bd or (c.has("to") and c.has("open") and d < 0.85) or (c.has("door") and (d < 0.6 or c.cells.has(k))) or not _reach(kp, p):
				continue
			if not _reaches(here, k):
				continue
			bd = d
			best = k
	if best.x < 0:
		_say("Не подойти к «%s»." % c.name)
		return
	cont_go = c
	cont_cell = best
	if flags.has("--objdebug"):
		print("SEARCH ", c.id, " from ", here, " to ", best, " path ", find_path(here, best).size())
	if best == here:
		player.path.clear()
	else:
		player.go(best, Input.is_key_pressed(KEY_SHIFT))


func _talk_click(c, p: Vector3, here: Vector2i) -> void:
	# к человеку — на шаг-два, с той стороны, откуда идём: через стойку говорить можно, через стену дома нет
	var a: Node3D = story.people[c.id].actor
	a.path.clear()
	a.wander = false
	var near := []
	var c0 := cell_of(p)
	var in_p := _house_of(p)
	for dx in range(-9, 10):
		for dz in range(-9, 10):
			var k := c0 + Vector2i(dx, dz)
			var d := Vector2(dx, dz).length() * CELL
			if d < 0.9 or d > 2.2 or not walkable(k) or _house_of(cell_pos(k)) != in_p:
				continue
			near.append([Vector2(k - here).length(), k])
	near.sort()
	for q in near.slice(0, 40):
		if _reaches(here, q[1]):
			cont_go = c
			cont_cell = q[1]
			if q[1] == here:
				player.path.clear()
			else:
				player.go(q[1], Input.is_key_pressed(KEY_SHIFT))
			return
	_say("Не подойти: %s." % c.name)


func _house_of(p: Vector3) -> String:
	for h in houses:
		if _under_roof(h, p):
			return h.sign
	return ""


func seen_inside(p: Vector3) -> bool:
	# виден ли человек: на улице — всегда, в доме — когда герой там же и крыша снята
	var s := _house_of(p)
	return s == "" or (player != null and _house_of(player.position) == s)


func _reach(from: Vector3, to: Vector3) -> bool:
	# дотянуться: между клеткой и предметом свободно (последние 0.55 м — сам предмет)
	var v := Vector2(to.x - from.x, to.z - from.z)
	var n := int(v.length() / (CELL * 0.5))
	for i in range(1, n + 1):
		var t := float(i) / n
		if v.length() * (1.0 - t) < 0.55:
			break
		var q := from + Vector3(v.x, 0, v.y) * t
		if not walkable(cell_of(q)):
			return false
	return true


func _cont_patch(c) -> void:
	if not c.has("open") or c.get("opened", false):
		return
	c.opened = true
	var patch := Image.load_from_file(ProjectSettings.globalize_path(pnt.dir + str(c.open)))
	patch.convert(Image.FORMAT_RGBA8)
	var at := Vector2i(int(c.patch[0]), int(c.patch[1]))
	var layers := ["int", "bare"]
	if c.get("out", false):
		layers.append("ext")          # снаружи дома предмет виден и на фасаде
	# что было под заплаткой — чтобы закрыть обратно; только её пиксели: соседний шкаф мог открыться в той же рамке
	c.was = {}
	var pd := patch.get_data()
	for f in layers:
		var w := sheet.region(f, Rect2i(at, patch.get_size()))
		w.convert(Image.FORMAT_RGBA8)
		var wd := w.get_data()
		for i in range(3, wd.size(), 4):
			wd[i] = 255 if pd[i] > 0 else 0
		c.was[f] = Image.create_from_data(w.get_width(), w.get_height(), false, Image.FORMAT_RGBA8, wd)
		sheet.blend(f, patch, at)


func _cont_shut(c) -> void:
	for f in c.get("was", {}):
		sheet.blend(f, c.was[f], Vector2i(int(c.patch[0]), int(c.patch[1])))
	c.opened = false
	c.erase("was")


func _doors_setup() -> void:
	# «внутри» считаем до того, как двери закрыты: порог не зависит от створок
	for h in houses:
		if h.get("glb", false) and pnt_signs.has(h.sign) and not h.has("inside"):
			h.inside = _inside_cells(h)
	for d in doors:
		var a := Vector2(float(d.a[0]), float(d.a[1]))
		var b := Vector2(float(d.b[0]), float(d.b[1]))
		d.cells = []
		var c0 := Vector2i(((a.min(b) - Vector2.ONE * 0.5) / CELL).floor())
		var c1 := Vector2i(((a.max(b) + Vector2.ONE * 0.5) / CELL).ceil())
		for x in range(c0.x, c1.x + 1):
			for z in range(c0.y, c1.y + 1):
				var c := Vector2i(x, z)
				var q := (Vector2(c) + Vector2(0.5, 0.5)) * CELL
				if walkable(c) and q.distance_to(Geometry2D.get_closest_point_to_segment(q, a, b)) < AGENT_R + CELL * 0.5:
					d.cells.append(c)
		d.leaves = leaves.filter(func(n: Node3D):
			var p := Vector2(n.position.x, n.position.z)
			return p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)) < 0.25)
		if d.has("shut"):      # на фасаде нарисован открытый проём: створки вклеиваем, «открыто» — сам фасад
			var im := Image.load_from_file(ProjectSettings.globalize_path(pnt.dir + str(d.shut[0])))
			im.convert(Image.FORMAT_RGBA8)
			var at := Vector2i(int(d.shut[1]), int(d.shut[2]))
			var r := Rect2i(at, im.get_size())
			d.img_ext = sheet.region("ext", r)
			sheet.blend("ext", im, at)
			d.was_ext = sheet.region("ext", r)
			if d.has("ext_open"):  # фасад нарисован без двери: shut — закрытая дверь, ext_open — открытая поверх неё
				var op := Image.load_from_file(ProjectSettings.globalize_path(pnt.dir + str(d.ext_open[0])))
				op.convert(Image.FORMAT_RGBA8)
				d.img_ext = d.was_ext.duplicate()
				d.img_ext.blend_rect(op, Rect2i(Vector2i.ZERO, op.get_size()), Vector2i(int(d.ext_open[1]), int(d.ext_open[2])) - at)
			d.get_or_add("patches", {})["ext"] = ["", at.x, at.y]
		_door_set(d, d.get("opened", false) or d.get("always", false) or arg("--doors") == "open")


func _door_set(d, on: bool) -> void:
	d.opened = on
	for c in d.cells:
		astar.set_point_solid(c, not on)
	for n in d.get("leaves", []):
		n.visible = not on
	for n in d.get("patches", {}):
		var p: Array = d.patches[n]
		if not d.has("img_" + n):          # под заплаткой — «закрыто», чтобы вернуть
			var im := Image.load_from_file(ProjectSettings.globalize_path(pnt.dir + str(p[0])))
			im.convert(Image.FORMAT_RGBA8)
			d["img_" + n] = im
			d["was_" + n] = sheet.region(n, Rect2i(Vector2i(int(p[1]), int(p[2])), im.get_size()))
		var at := Vector2i(int(p[1]), int(p[2]))
		if on:
			sheet.blend(n, d["img_" + n], at)
		else:
			sheet.blit(n, d["was_" + n], at)


func _door_toggle(d) -> void:
	if d.get("always", false):
		return
	if d.has("locked"):
		_say(str(d.locked))
		return
	if d.opened and d.cells.has(cell_of(player.position)):
		_say("Мешаю двери закрыться.")
		return
	_door_set(d, not d.opened)
	_sfx("door_open_%d" % randi_range(1, 2) if d.opened else "door_close_%d" % randi_range(1, 4))
	if flags.has("--objdebug"):
		print("ДВЕРЬ ", d.id, " открыта" if d.opened else " закрыта", ", герой ", player.position)


func _door_near():
	var best = null
	var bd := 1.6
	for d in doors:
		var dd := Vector2(player.position.x - float(d.pos[0]), player.position.z - float(d.pos[1])).length()
		if dd < bd:
			bd = dd
			best = d
	return best


func _go_to(to: Vector2i, run: bool) -> void:
	# путь есть — идём; мешает закрытая дверь — сперва подойти и открыть, потом войти
	door_then = null
	var here := cell_of(player.position)
	if walkable(to) and not _reaches(here, to):
		var shut := doors.filter(func(d): return not d.opened)
		for d in shut:
			for c in d.cells:
				astar.set_point_solid(c, false)
		var p := find_path(here, to)
		for d in shut:
			for c in d.cells:
				astar.set_point_solid(c, true)
		for v in p:
			for d in shut:
				if d.cells.has(Vector2i(v)):
					_cont_click(d, [to, run])
					return
	player.go(to, run)


func _cont_open(c) -> void:
	if c.has("door"):
		var then = door_then
		door_then = null
		player.rotation.y = atan2(float(c.pos[0]) - player.position.x, float(c.pos[1]) - player.position.z)
		_door_toggle(c)
		if then != null and c.opened:
			await get_tree().create_timer(0.35).timeout
			if player.steer == Vector3.ZERO and cont_go == null and player.path.is_empty():
				_go_to(then[0], then[1])
		return
	if player:
		var dx := float(c.pos[0]) - player.position.x
		var dz := float(c.pos[1]) - player.position.z
		if abs(dx) + abs(dz) > 0.05:
			player.rotation.y = atan2(dx, dz)
	if c.has("talk"):
		story.talk(c)
		return
	if c.has("term"):
		story.open_term(c.term)
		return
	if story.locked(c) != "":
		_say(story.locked(c))
		_sfx("close_1")
		return
	if c.get("opened", false) and c.has("open") and not c.has("to"):      # второй щелчок закрывает, как дверь; вещи остаются внутри
		_cont_shut(c)
		_sfx("close_%d" % randi_range(1, 2))
		return
	if c.has("open") and not c.get("opened", false):
		_cont_patch(c)
		_sfx("open_%d" % randi_range(1, 2))
	c.searched = true
	if c.has("to"):                # люк, лестница: вещей нет, ведёт в другую сцену
		await get_tree().create_timer(0.45).timeout
		_travel(c.to)
		return
	_loot_show(c)


func _sfx(name: String) -> void:
	var f := ProjectSettings.globalize_path("res://") + "../assets/sounds/%s.ogg" % name
	if not FileAccess.file_exists(f):
		return
	if sfx == null:
		sfx = AudioStreamPlayer.new()
		add_child(sfx)
	sfx.stream = AudioStreamOggVorbis.load_from_file(f)
	sfx.play()


func _say(t: String) -> void:
	msg = t
	msg_t = 3.0 + t.length() / 18.0       # длинное читается дольше


func _loot_show(c) -> void:
	_loot_close()
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.set_meta("cont", c)
	var panel := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.09, 0.07, 0.05, 0.94)
	sb.border_color = Color("8a6a3a")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(3)
	sb.set_content_margin_all(16)
	panel.add_theme_stylebox_override("panel", sb)
	panel.custom_minimum_size = Vector2(320, 0)
	center.add_child(panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	panel.add_child(v)
	var title := Label.new()
	title.text = c.name
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("f0d79a"))
	v.add_child(title)
	var loot: Dictionary = c.loot
	if loot.is_empty():
		var e := Label.new()
		e.text = "Пусто."
		e.add_theme_color_override("font_color", Color("b8a888"))
		v.add_child(e)
	for k in loot:
		var row := Label.new()
		row.text = "•  %s%s" % [k, ("  ×%d" % loot[k]) if int(loot[k]) > 1 else ""]
		row.add_theme_color_override("font_color", Color("e8d9b0"))
		v.add_child(row)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 10)
	v.add_child(hb)
	var take := Button.new()
	take.text = "Взять всё  [E]"
	take.disabled = loot.is_empty()
	take.pressed.connect(func(): _loot_take(c))
	hb.add_child(take)
	var close := Button.new()
	close.text = "Закрыть  [Esc]"
	close.pressed.connect(_loot_close)
	hb.add_child(close)
	ui_layer.add_child(center)
	loot_box = center


func _loot_take(c) -> void:
	var got := []
	for k in c.loot:
		inventory[k] = int(inventory.get(k, 0)) + int(c.loot[k])
		got.append(k if int(c.loot[k]) == 1 else "%s ×%d" % [k, c.loot[k]])
	c.loot.clear()
	if not got.is_empty():
		_sfx("pickup_%d" % randi_range(1, 3))
		_say("Взято: " + ", ".join(got))
	_loot_close()


func _loot_close() -> void:
	if loot_box:
		loot_box.queue_free()
		loot_box = null
