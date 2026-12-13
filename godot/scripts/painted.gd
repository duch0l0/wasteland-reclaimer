extends Node3D
## Нарисованный фон (godot/painted/<id>.jpg) + 3D-герой поверх. Где ходить — многоугольники в пикселях
## картинки (<id>.json, "walk"), выход — "exit". Камера та же, что в городе: орто, 30°, с юго-востока;
## масштаб — по росту человека на картинке ("man_px").

@export var scene_id := "mouth_cave"

const ActorScript := preload("res://scripts/actor.gd")
const CELL := 0.25

var cfg: Dictionary
var img_size := Vector2.ZERO
var cam: Camera3D
var astar := AStarGrid2D.new()
var origin := Vector3.ZERO          # мировой угол сетки
var gw := 0
var gh := 0
var player: Node3D
var flags := {}
var hud: Label
var note: Label
var polys: Array[PackedVector2Array] = []
var exit_poly := PackedVector2Array()


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--scene="):
			scene_id = a.substr(8)
	cfg = JSON.parse_string(FileAccess.get_file_as_string("res://painted/%s.json" % scene_id))
	var tex: Texture2D = load("res://painted/%s.jpg" % scene_id)
	img_size = tex.get_size()
	for p in cfg.walk:
		polys.append(_poly(p))
	exit_poly = _poly(cfg.get("exit", []))
	_background(tex)
	_light()
	_camera()
	_grid()
	_hero()
	_hud()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot="):
			_shot(a.substr(7))


func _poly(p: Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for v in p:
		out.append(Vector2(v[0], v[1]))
	return out


func _background(tex: Texture2D) -> void:
	var layer := CanvasLayer.new()
	layer.layer = -1
	add_child(layer)
	var r := TextureRect.new()
	r.texture = tex
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(r)


func _light() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_CANVAS
	env.background_canvas_max_layer = -1
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("b8a68a")
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.95
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	# солнце — как на картинке: слева сверху, тени ложатся вправо-вниз
	var sun := DirectionalLight3D.new()
	sun.light_color = Color("ffe2b8")
	sun.light_energy = 1.1
	sun.shadow_enabled = true
	sun.shadow_opacity = 0.55
	add_child(sun)
	sun.look_at_from_position(Vector3(-10, 9, -3), Vector3.ZERO)
	# ловец тени: прозрачная земля, на которой видна только тень героя
	var m := StandardMaterial3D.new()
	m.shadow_to_opacity = true
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(0.12, 0.08, 0.05, 1)
	var pm := PlaneMesh.new()
	pm.size = Vector2(200, 200)
	var g := MeshInstance3D.new()
	g.mesh = pm
	g.material_override = m
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(g)


func _vp_scale() -> float:
	var vs := get_viewport().get_visible_rect().size
	return max(vs.x / img_size.x, vs.y / img_size.y)


func _vp_offset() -> Vector2:
	var vs := get_viewport().get_visible_rect().size
	return (vs - img_size * _vp_scale()) / 2.0


func to_img(screen: Vector2) -> Vector2:
	return (screen - _vp_offset()) / _vp_scale()


func to_screen(img: Vector2) -> Vector2:
	return img * _vp_scale() + _vp_offset()


func _camera() -> void:
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	add_child(cam)
	var dir := Vector3(1, 0, 1).normalized() * cos(deg_to_rad(30)) + Vector3.UP * sin(deg_to_rad(30))
	cam.position = dir * 60
	cam.look_at(Vector3.ZERO, Vector3.UP)
	# рост 1,7 м на экране = man_px картинки
	var vs := get_viewport().get_visible_rect().size
	var man_screen := float(cfg.get("man_px", 85)) * _vp_scale()
	cam.size = vs.y / man_screen * 1.7 * cos(deg_to_rad(30))
	cam.make_current()


func ground_at(screen: Vector2) -> Vector3:
	var o := cam.project_ray_origin(screen)
	var d := cam.project_ray_normal(screen)
	return o + d * (-o.y / d.y)


func _grid() -> void:
	var vs := get_viewport().get_visible_rect().size
	var pts := [ground_at(Vector2.ZERO), ground_at(Vector2(vs.x, 0)), ground_at(vs), ground_at(Vector2(0, vs.y))]
	var mn := Vector2(1e9, 1e9)
	var mx := Vector2(-1e9, -1e9)
	for p in pts:
		mn = Vector2(min(mn.x, p.x), min(mn.y, p.z))
		mx = Vector2(max(mx.x, p.x), max(mx.y, p.z))
	origin = Vector3(mn.x, 0, mn.y)
	gw = int((mx.x - mn.x) / CELL) + 1
	gh = int((mx.y - mn.y) / CELL) + 1
	astar.region = Rect2i(0, 0, gw, gh)
	astar.cell_size = Vector2.ONE
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.update()
	for i in gw:
		for j in gh:
			if not _walk_img(to_img(cam.unproject_position(cell_pos(Vector2i(i, j))))):
				astar.set_point_solid(Vector2i(i, j), true)


func _walk_img(p: Vector2) -> bool:
	for poly in polys:
		if Geometry2D.is_point_in_polygon(p, poly):
			return true
	return false


# --- то, что нужно actor.gd ---------------------------------------------------

func cell_pos(c: Vector2i) -> Vector3:
	return origin + Vector3((c.x + 0.5) * CELL, 0, (c.y + 0.5) * CELL)


func cell_of(p: Vector3) -> Vector2i:
	return Vector2i(int(floor((p.x - origin.x) / CELL)), int(floor((p.z - origin.z) / CELL)))


func walkable(c: Vector2i) -> bool:
	return astar.is_in_boundsv(c) and not astar.is_point_solid(c)


func find_path(a: Vector2i, b: Vector2i) -> PackedVector2Array:
	if not walkable(b) or not walkable(a):
		return PackedVector2Array()
	var out := PackedVector2Array()
	for v in astar.get_id_path(a, b, true):
		out.append(Vector2(v))
	return out


func _nearest_walkable(c: Vector2i) -> Vector2i:
	if walkable(c):
		return c
	for r in range(1, 40):
		for dx in range(-r, r + 1):
			for dy in [-r, r]:
				if walkable(c + Vector2i(dx, dy)):
					return c + Vector2i(dx, dy)
				if walkable(c + Vector2i(dy, dx)):
					return c + Vector2i(dy, dx)
	return c


# --- герой ----------------------------------------------------------------------

func _hero() -> void:
	var s: Array = cfg.get("start", [img_size.x / 2, img_size.y / 2])
	var at := _nearest_walkable(cell_of(ground_at(to_screen(Vector2(s[0], s[1])))))
	player = Node3D.new()
	player.set_script(ActorScript)
	add_child(player)
	var meta := {}
	if FileAccess.file_exists("res://actors/fifteen/reed.json"):
		meta = JSON.parse_string(FileAccess.get_file_as_string("res://actors/fifteen/reed.json"))
	player.setup(self, load("res://actors/fifteen/reed.glb"), meta, 130.0, at)
	player.wander = false


func _hud() -> void:
	var ui := CanvasLayer.new()
	ui.layer = 1
	add_child(ui)
	hud = Label.new()
	hud.position = Vector2(12, 10)
	hud.text = "ЛКМ — идти (Shift — бегом).  Нарисованный фон, Рид — 3D."
	hud.add_theme_color_override("font_outline_color", Color.BLACK)
	hud.add_theme_constant_override("outline_size", 5)
	ui.add_child(hud)
	note = Label.new()
	note.add_theme_font_size_override("font_size", 30)
	note.add_theme_color_override("font_color", Color("f1e2c0"))
	note.add_theme_color_override("font_outline_color", Color.BLACK)
	note.add_theme_constant_override("outline_size", 8)
	note.set_anchors_preset(Control.PRESET_CENTER_TOP)
	note.position = Vector2(0, 60)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.size = Vector2(get_viewport().get_visible_rect().size.x, 40)
	note.position.x = 0
	ui.add_child(note)


func _process(_dt: float) -> void:
	if player and exit_poly.size() > 2:
		var sp := to_img(cam.unproject_position(player.position))
		note.text = "Уста Матери. Вход в пещеру…" if Geometry2D.is_point_in_polygon(sp, exit_poly) else ""


func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT and player:
		var c := _nearest_walkable(cell_of(ground_at(ev.position)))
		player.go(c, Input.is_key_pressed(KEY_SHIFT))


func _shot(path: String) -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--walk="):
			var v := a.substr(7).split(",")
			player.go(_nearest_walkable(cell_of(ground_at(to_screen(Vector2(float(v[0]), float(v[1])))))))
	if path == "/dev/null":
		await get_tree().process_frame
		print("CHECK OK")
		get_tree().quit()
		return
	await get_tree().create_timer(3.0).timeout
	get_viewport().get_texture().get_image().save_png(path)
	print("SHOT ", path)
	get_tree().quit()
