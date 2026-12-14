extends RefCounted
# Крупные уличные вещи каркаса в настоящий размер: фургоны, палатки, навесы, баки, лачуги, заборы, кучи.
# Общий для всех городов: имя вещи карты → простой, но узнаваемый объём. Без этого художник получает
# коробочку вместо дома и рисует пустырь (docs/furnish/painted_pipeline.md, «Каркас генплана»).
# at — середина пятна; то, что глубже пятна, растёт на север (в 2D вещь стояла «подошвой» на нижней клетке).

var t: Node3D          # town.gd: box, cyl, surf
var r := RandomNumberGenerator.new()
var groups: Array[Node3D] = []


func _init(town: Node3D) -> void:
	t = town


func _g(at: Vector3, yaw := 0.0) -> Node3D:
	var n := Node3D.new()
	n.position = at
	n.rotation.y = yaw
	t.add_child(n)
	groups.append(n)
	return n


func _b(g: Node3D, sz: Vector3, at: Vector3, c: Color, mode := 1, rot := Vector3.ZERO) -> MeshInstance3D:
	var m: MeshInstance3D = t.box(sz, at, c, g)
	m.material_override = t.surf(c, mode, 0.8)
	m.rotation = rot
	return m


func _c(g: Node3D, rad: float, h: float, at: Vector3, c: Color, mode := 3, rot := Vector3.ZERO) -> MeshInstance3D:
	var m: MeshInstance3D = t.cyl(rad, h, at, c, g)
	m.material_override = t.surf(c, mode, 0.8)
	m.rotation = rot
	return m


func _prism(g: Node3D, sz: Vector3, at: Vector3, c: Color, mode := 1, yaw := 0.0) -> void:
	var p := PrismMesh.new()
	p.size = sz
	var m := MeshInstance3D.new()
	m.mesh = p
	m.material_override = t.surf(c, mode, 0.8)
	m.position = at
	m.rotation.y = yaw
	g.add_child(m)


func _pick(a: Array) -> Variant:
	return a[r.randi() % a.size()]


const LANDMARKS := {"x_mesa_vault": "mesa57"}
const WOODS := [Color("7a6248"), Color("6b5843"), Color("857055"), Color("5f6a60")]
const CLOTHS := [Color("8a7a52"), Color("6d5a3c"), Color("7d4a36"), Color("5c6650")]
const METALS := [Color("7b4a30"), Color("6f6a60"), Color("8a5a3a"), Color("5e6660")]


func make(n: String, p: Dictionary, at: Vector3) -> bool:
	groups.clear()
	var ok := _make(n, p, at)
	var tree := n.begins_with("dead_tree") or n.begins_with("r_dtree")
	for g in groups:
		if tree:                  # ствол остаётся отдельно — он и преграда; под кроной ходят (иначе закрыта вся её площадь)
			var trunk := g.get_child(0)
			g.remove_child(trunk)
			_merge(g, true)
			for c in g.get_children():
				c.set_meta("noblock", true)
			g.add_child(trunk)
			continue
		_merge(g, not (n.begins_with("shelter") or n.begins_with("r_awning") or "water_t" in n or n.begins_with("r_billboard")))
	return ok


func _merge(g: Node3D, solid: bool) -> void:
	# сотни досок и кирпичей → один меш на материал: у видеокарты предел на число вещей.
	# У навесов и баков на ногах ноги остаются отдельно: под ними ходят, коробка целиком перекрыла бы проход.
	var by := {}
	for c in g.get_children():
		var mi := c as MeshInstance3D
		if mi == null:
			continue
		var bb := mi.transform * mi.get_aabb()
		if not solid and bb.position.y < 1.6:
			continue
		var m := mi.material_override
		if not by.has(m):
			by[m] = []
		by[m].append(mi)
	for m in by:
		if by[m].size() < 2:
			continue
		var st := SurfaceTool.new()
		for mi in by[m]:
			st.append_from(mi.mesh, 0, mi.transform)
		var one := MeshInstance3D.new()
		one.mesh = st.commit()
		one.material_override = m
		g.add_child(one)
		for mi in by[m]:
			g.remove_child(mi)
			mi.free()


func _make(n: String, p: Dictionary, at: Vector3) -> bool:
	r.seed = hash(n + str(p.x) + "," + str(p.y))
	var fw := float(p.fw)
	var fh := float(p.fh)
	var foot := at + Vector3(0, 0, fh / 2.0)       # южный край пятна
	if LANDMARKS.has(n):                           # суперлокация города: своя модель 1:1, ноль — у фасада
		var m: Node3D = load("res://assets/lib/%s.glb" % LANDMARKS[n]).instantiate()
		m.position = foot
		for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
			var mt := mi.get_active_material(0) as BaseMaterial3D
			if mt and (mt.resource_name == "sandstone" or mt.resource_name.begins_with("rock")):
				mi.material_override = _sandstone()
		t.add_child(m)
	elif n.begins_with("house_"):
		_shack(foot, fw + 1.0, 4.0, 2.5, true)
	elif n.begins_with("ruin_facade"):
		var g := _g(foot)
		var c := Color("8c5a42")
		_b(g, Vector3(fw, 2.9, 0.3), Vector3(0, 1.45, -3.6), c, 0)
		_b(g, Vector3(0.3, 2.0, 3.6), Vector3(-fw / 2, 1.0, -1.8), c, 0)
		_b(g, Vector3(0.3, 1.1, 3.6), Vector3(fw / 2, 0.55, -1.8), c, 0)
		_b(g, Vector3(fw * 0.3, 1.5, 0.3), Vector3(-fw * 0.35, 0.75, 0), c, 0)
		_heap(g, Vector3(0.6, 0, -1.6), 1.2, [Color("7e6a5a"), Color("8c5a42")])
	elif n.begins_with("shack") or n.begins_with("r_shack"):
		_shack(foot, fw, 2.8, 2.3, false)
	elif n.begins_with("r_camper"):
		var g := _g(at)
		var c: Color = _pick([Color("a8a08a"), Color("7d8f88"), Color("9a7a58")])
		_b(g, Vector3(5.4, 1.9, 2.2), Vector3(0, 1.45, 0), c, 3)
		_b(g, Vector3(4.9, 0.25, 1.9), Vector3(0, 2.5, 0), Color("8f8a7c"), 3)
		for x in [-1.6, 1.5]:
			_c(g, 0.36, 2.2, Vector3(x, 0.36, -1.1), Color("2a2826"), 2, Vector3(PI / 2, 0, 0)).position = Vector3(x, 0.36, 0)
		for x in [-1.7, 0.2, 1.8]:
			_b(g, Vector3(0.9, 0.55, 2.26), Vector3(x, 1.75, 0), Color("22201d"), 3)
		_b(g, Vector3(0.7, 1.6, 2.26), Vector3(-0.8, 1.35, 0), Color("6a4a34"), 1)
	elif n.begins_with("r_army_truck") or n.begins_with("r_truck"):
		var g := _g(at)
		_b(g, Vector3(3.6, 0.3, 2.2), Vector3(0.9, 1.0, 0), Color("4e5a44"), 3)
		_b(g, Vector3(3.5, 1.6, 2.1), Vector3(0.9, 1.95, 0), Color("6d6a4c"), 2)
		_b(g, Vector3(1.4, 1.7, 2.1), Vector3(-1.75, 1.35, 0), Color("4e5a44"), 3)
		_b(g, Vector3(1.1, 0.9, 1.8), Vector3(-2.95, 0.95, 0), Color("4e5a44"), 3)
		for x in [-2.7, 0.3, 1.9]:
			for z in [-0.95, 0.95]:
				_c(g, 0.48, 0.35, Vector3.ZERO, Color("24221f"), 2, Vector3(PI / 2, 0, 0)).position = Vector3(x, 0.48, z)
	elif n.begins_with("wreck_"):
		_wreck(n, at)
	elif "tent_round" in n:
		var g := _g(at)
		_cone(g, 1.9, 2.8, Vector3.ZERO, Color("f2eee6") if map_white(p) else Color("9c8558"))
	elif "tent" in n:
		var c := Color("5c6650") if "green" in n else (Color("7f8f96") if "blue" in n else Color("9c8558"))
		if map_white(p):
			c = Color("f2eee6")       # слишком белая палатка Единства
		var g := _g(foot)
		_prism(g, Vector3(2.9, 2.3, 3.4), Vector3(0, 1.15, -1.4), c, 2)
		_b(g, Vector3(0.9, 1.5, 0.04), Vector3(0, 0.75, 0.32), Color("2a2620"), 2)
	elif n.begins_with("shelter") or n.begins_with("r_awning"):
		var g := _g(foot)
		var w := fw + 0.4
		var c: Color = _pick(CLOTHS)
		for x in [-w / 2 + 0.15, w / 2 - 0.15]:
			_c(g, 0.06, 2.1, Vector3(x, 0, 0.6), WOODS[0], 1)
			_c(g, 0.06, 2.5, Vector3(x, 0, -1.6), WOODS[0], 1)
		_b(g, Vector3(w, 0.06, 2.7), Vector3(0, 2.32, -0.5), c, _pick([1, 2, 3]), Vector3(0.18, 0, r.randf_range(-0.04, 0.04)))
		_b(g, Vector3(w - 0.4, 1.5, 0.06), Vector3(0, 0.95, -1.65), c.darkened(0.15), 1)
	elif n.begins_with("display_case") or n == "counter":
		var g := _g(at)
		_b(g, Vector3(max(fw, 1.4), 0.9, 0.7), Vector3(0, 0.45, 0), _pick(WOODS), 1)
		for i in 5:
			_b(g, Vector3(0.22, r.randf_range(0.12, 0.35), 0.22), Vector3(r.randf_range(-0.6, 0.6), 1.02, r.randf_range(-0.2, 0.2)), _pick(CLOTHS + METALS), 3)
	elif "water_tower" in n:
		var g := _g(at)
		_legs(g, 0.95, 3.6)
		_c(g, 1.35, 2.0, Vector3(0, 3.6, 0), Color("7b5a40"), 3)
		_cone(g, 1.5, 0.7, Vector3(0, 5.6, 0), Color("6f4a34"))
	elif n.begins_with("water_tank"):
		var g := _g(foot + Vector3(0, 0, -1.5))
		_legs(g, 1.2, 1.7)
		_c(g, 1.75, 2.5, Vector3(0, 1.7, 0), Color("7a8078") if n.ends_with("a") else Color("8a5a3a"), 3)
		_cone(g, 1.85, 0.5, Vector3(0, 4.2, 0), Color("6b655a"))
		for i in 8:
			_b(g, Vector3(0.6, 0.05, 0.05), Vector3(1.5, 0.4 + i * 0.5, 1.25), Color("3a3530"), 3)
	elif n.begins_with("r_billboard"):
		var g := _g(at)
		for x in [-1.4, 1.4]:
			_c(g, 0.1, 4.2, Vector3(x, 0, 0), Color("4a4038"), 1)
		_b(g, Vector3(4.2, 2.1, 0.12), Vector3(0, 3.0, 0.1), Color("a08c68"), 1, Vector3(0, 0, 0.05))
	elif n == "w_well":
		var g := _g(at)
		_c(g, 0.8, 0.85, Vector3.ZERO, Color("8a8074"), 0)
		_c(g, 0.62, 0.87, Vector3.ZERO, Color("15130f"), 2)
		for x in [-0.8, 0.8]:
			_b(g, Vector3(0.12, 2.1, 0.12), Vector3(x, 1.05, 0), WOODS[0], 1)
		_prism(g, Vector3(1.6, 0.6, 2.1), Vector3(0, 2.3, 0), WOODS[1], 1, PI / 2)
		_c(g, 0.1, 1.6, Vector3.ZERO, WOODS[0], 1, Vector3(0, 0, PI / 2)).position = Vector3(0, 1.5, 0)
	elif n.begins_with("chain"):
		var g := _g(at)
		for x in [-fw / 2, 0.0, fw / 2]:
			_c(g, 0.04, 1.9, Vector3(x, 0, 0), Color("6a6660"), 3)
		if not "broken" in n:
			for y in [0.1, 0.5, 0.95, 1.4, 1.85]:
				_b(g, Vector3(fw, 0.025, 0.025), Vector3(0, y, 0), Color("77736a"), 3)
			# сетка-рабица: косые проволоки крест-накрест
			var q := -1.9
			while q < fw:
				var x0 := maxf(q, 0.0)
				var x1 := minf(q + 1.9, fw)
				if x1 - x0 > 0.05:
					var mid := (x0 + x1) / 2.0
					for s in [1.0, -1.0]:
						_b(g, Vector3((x1 - x0) * 1.414, 0.014, 0.014), Vector3(s * (mid - fw / 2.0), mid - q, 0), Color("77736a"), 3, Vector3(0, 0, s * PI / 4))
				q += 0.2
			if "_v" in n:          # chain_v — вдоль улицы с севера на юг
				g.rotation.y = PI / 2
		else:
			_b(g, Vector3(fw, 0.025, 0.025), Vector3(0, 1.85, 0), Color("77736a"), 3, Vector3(0, 0, 0.25))
	elif _fence(n):
		var g := _g(at)
		if fh > fw:                # забор поперёк улицы
			g.rotation.y = PI / 2
			fw = fh
		var i := -fw / 2 + 0.1
		while i < fw / 2:
			if not "broken" in n or r.randf() < 0.55:
				var h := r.randf_range(0.95, 1.35) if not "post" in n else 1.1
				_b(g, Vector3(0.16, h, 0.04), Vector3(i, h / 2, 0), _pick(WOODS), 1, Vector3(0, 0, r.randf_range(-0.08, 0.08)))
			i += 0.22 if not "post" in n else 0.95
		for y in [0.35, 0.85]:
			_b(g, Vector3(fw, 0.07, 0.05), Vector3(0, y, -0.05), WOODS[1], 1)
	elif n.begins_with("wall_") or n.begins_with("vwall_"):
		_wall(n, fw, fh, at)
	elif n == "x_cross":
		var g := _g(at, r.randf_range(-0.15, 0.15))
		_b(g, Vector3(0.12, 1.15, 0.1), Vector3(0, 0.57, 0), WOODS[0], 1)
		_b(g, Vector3(0.6, 0.11, 0.08), Vector3(0, 0.82, 0), WOODS[1], 1, Vector3(0, 0, r.randf_range(-0.12, 0.12)))
	elif n == "x_grave":
		var g := _g(at)
		_b(g, Vector3(0.8, 0.16, 0.95), Vector3(0, 0.06, 0.3), Color("7a5c40"), 2)
	elif n.begins_with("x_sandbags"):
		var g := _g(at)
		for row in 3:
			for k in int(fw * 2):
				_b(g, Vector3(0.5, 0.24, 0.42), Vector3(-fw / 2 + 0.25 + k * 0.5 + (0.12 if row % 2 else 0.0), 0.13 + row * 0.23, 0), Color("9c8a62").darkened(r.randf() * 0.12), 2, Vector3(0, r.randf_range(-0.12, 0.12), 0))
	elif n == "x_pipe_stack":
		var g := _g(at)
		for q in [[-0.3, 0.16], [0.0, 0.16], [0.3, 0.16], [-0.15, 0.42], [0.15, 0.42]]:
			_c(g, 0.15, 2.4, Vector3.ZERO, Color("7b4a30"), 3, Vector3(0, 0, PI / 2)).position = Vector3(0, q[1], q[0])
	elif n.begins_with("dead_tree") or n.begins_with("r_dtree"):
		var g := _g(at, r.randf() * TAU)
		_branch(g, Vector3.ZERO, Vector3(r.randf_range(-0.15, 0.15), 1, r.randf_range(-0.15, 0.15)).normalized(), 1.5, 0.15, 4)
	elif n.begins_with("pile_") or n.begins_with("rubble") or n.begins_with("brick") or n.begins_with("plank_block") or n.begins_with("metal_sheets"):
		var cols := [Color("8c5a42"), Color("7e6a5a")] if "brick" in n or "rubble" in n else (WOODS if "plank" in n else METALS)
		_heap(_g(at), Vector3.ZERO, 0.45 if fw < 2 else 0.95, cols)
	elif _has(n, ["clothes", "pants", "sock", "bones", "plate", "candles", "x_puddle", "x_carpet"]):
		_g(at)                       # мелочь: художнику генплана не нужна
	else:
		return false
	return true


var stone: ShaderMaterial


func _sandstone() -> ShaderMaterial:
	if stone == null:
		var f := FastNoiseLite.new()
		f.frequency = 0.012
		f.fractal_octaves = 5
		var nt := NoiseTexture2D.new()
		nt.width = 512
		nt.height = 512
		nt.seamless = true
		nt.noise = f
		stone = ShaderMaterial.new()
		stone.shader = load("res://scripts/sandstone.gdshader")
		stone.set_shader_parameter("n", nt)
		stone.set_shader_parameter("mask", t.flags.has("--stonemask"))
	return stone


func map_white(p: Dictionary) -> bool:
	return t.map_id == "town" and int(p.x) == 102 and int(p.y) == 17


func _has(n: String, a: Array) -> bool:
	for k in a:
		if k in n:
			return true
	return false


func _fence(n: String) -> bool:
	return n.begins_with("fence") or n.begins_with("plank_fence") or n.begins_with("post_fence")


func _cone(g: Node3D, rad: float, h: float, at: Vector3, c: Color) -> void:
	var m := CylinderMesh.new()
	m.top_radius = 0.03
	m.bottom_radius = rad
	m.height = h
	var mi := MeshInstance3D.new()
	mi.mesh = m
	mi.material_override = t.surf(c, 2, 0.6)
	mi.position = at + Vector3.UP * h / 2.0
	g.add_child(mi)


func _legs(g: Node3D, d: float, h: float) -> void:
	for x in [-d, d]:
		for z in [-d, d]:
			_b(g, Vector3(0.14, h, 0.14), Vector3(x, h / 2, z), Color("5a4634"), 1)
	for z in [-d, d]:
		_b(g, Vector3(d * 2.1, 0.1, 0.08), Vector3(0, h * 0.5, z), Color("5a4634"), 1, Vector3(0, 0, 0.45))
	_b(g, Vector3(d * 2.5, 0.14, d * 2.5), Vector3(0, h - 0.07, 0), Color("6b5843"), 1)


func _shack(foot: Vector3, w: float, d: float, h: float, gable: bool) -> void:
	var g := _g(foot)
	var c: Color = _pick(WOODS)
	_b(g, Vector3(w, h, d), Vector3(0, h / 2, -d / 2), c, 1)
	_b(g, Vector3(w * 0.4, h * 0.8, 0.08), Vector3(w * 0.25, h * 0.45, 0.03), _pick(METALS), 3, Vector3(0, 0, 0.04))
	_b(g, Vector3(0.9, 1.9, 0.1), Vector3(-w * 0.2, 0.95, 0.03), Color("3a2c20"), 1)
	_b(g, Vector3(0.1, 0.8, 0.9), Vector3(w / 2, 1.35, -d / 2), Color("1d1a17"), 1)
	var rc: Color = _pick(METALS)
	if gable:
		_prism(g, Vector3(d + 0.7, 1.1, w + 0.6), Vector3(0, h + 0.55, -d / 2), rc, 3, PI / 2)
		_b(g, Vector3(0.4, 1.4, 0.4), Vector3(w * 0.3, h + 0.9, -d * 0.7), Color("8c5a42"), 0)
	else:
		_b(g, Vector3(w + 0.6, 0.1, d + 0.7), Vector3(0, h + 0.2, -d / 2), rc, 3, Vector3(0.13, 0, r.randf_range(-0.03, 0.03)))


func _wall(n: String, fw: float, fh: float, at: Vector3) -> void:
	# уличная стена: тонкая, секции разной высоты, у «broken/crumble» — обрушенный верх
	var mode := 1
	var c := Color("7a6248")
	var h := 1.9
	if _has(n, ["brick"]):
		mode = 0
		c = Color("8c5a42")
		h = 2.2
	elif _has(n, ["concrete", "grey"]):
		mode = 2
		c = Color("858178")
		h = 2.2
	elif _has(n, ["metal", "corrug"]):
		mode = 3
		c = Color("7b5238")
	var along_x := not n.begins_with("vwall")
	var L := fw if along_x else fh
	var bad := _has(n, ["broken", "crumble"])
	var g := _g(at)
	var u := -L / 2
	while u < L / 2 - 0.01:
		var hh := h * (r.randf_range(0.35, 0.9) if bad else r.randf_range(0.92, 1.06))
		var th := 0.3 if mode in [0, 2] else 0.1
		var cc := c if mode != 3 else Color(_pick(METALS))
		var sz := Vector3(1.04, hh, th) if along_x else Vector3(th, hh, 1.04)
		var pos := Vector3(u + 0.5, hh / 2, 0) if along_x else Vector3(0, hh / 2, u + 0.5)
		_b(g, sz, pos, cc, mode)
		u += 1.0


func _extrude(g: Node3D, prof: Array, w0: float, w1: float, c: Color) -> void:
	# боковой профиль [[x, y], …] (выпуклый) → тело шириной w0 внизу и w1 вверху
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var lo := INF
	var hi := -INF
	for q in prof:
		lo = minf(lo, q[1])
		hi = maxf(hi, q[1])
	var p := []
	for q in prof:
		var w := lerpf(w0, w1, (q[1] - lo) / (hi - lo)) / 2.0
		p.append([Vector3(q[0], q[1], -w), Vector3(q[0], q[1], w)])
	var k := p.size()
	for i in k:
		var a: Array = p[i]
		var b: Array = p[(i + 1) % k]
		for v in [a[0], a[1], b[1], a[0], b[1], b[0]]:
			st.add_vertex(v)
		if i > 0 and i < k - 1:
			for v in [p[0][1], p[i + 1][1], p[i][1], p[0][0], p[i][0], p[i + 1][0]]:
				st.add_vertex(v)
	st.generate_normals()
	var m := MeshInstance3D.new()
	m.mesh = st.commit()
	m.material_override = t.surf(c, 3, 0.9)
	g.add_child(m)


func _wreck(n: String, at: Vector3) -> void:
	# остовы довоенных легковушек — все разные: на кирпичах, с открытым капотом, осевший без колёс
	var yaw: float = {"wreck_brick": 0.35, "wreck_hood": -0.5, "wreck_flat": 1.9}.get(n, 0.0)
	var up: float = {"wreck_brick": 0.2, "wreck_flat": -0.22}.get(n, 0.0)
	var c: Color = {"wreck_brick": Color("5f7d78"), "wreck_hood": Color("8a5236"), "wreck_flat": Color("a89c7c")}.get(n, Color("7b4a30"))
	var g := _g(at, yaw)
	var y := func(q: Array) -> Array: return q.map(func(v): return [v[0], v[1] + up])
	_extrude(g, y.call([[-2.1, 0.32], [2.1, 0.32], [2.25, 0.6], [2.05, 0.88], [1.0, 0.98], [-1.5, 0.96], [-2.15, 0.82], [-2.25, 0.55]]), 1.75, 1.55, c)
	_extrude(g, y.call([[-1.35, 0.95], [0.95, 0.96], [0.4, 1.4], [-0.85, 1.4]]), 1.45, 1.2, Color("211f1c"))
	_extrude(g, y.call([[-0.95, 1.37], [0.48, 1.37], [0.3, 1.5], [-0.75, 1.5]]), 1.3, 1.1, c.darkened(0.12))
	for x in [-1.4, 1.35]:
		for z in [-0.78, 0.78]:
			if n == "wreck_hood" and not (x > 0 and z > 0):
				_c(g, 0.33, 0.2, Vector3.ZERO, Color("24221f"), 2, Vector3(PI / 2, 0, 0)).position = Vector3(x, 0.33, z)
			elif n == "wreck_brick":
				for i in 3:
					_b(g, Vector3(0.42, 0.15, 0.26), Vector3(x, 0.08 + i * 0.16, z * 0.8), Color("8c5a42"), 0, Vector3(0, i * 0.5, 0))
	if n == "wreck_hood":
		_b(g, Vector3(1.0, 0.1, 1.2), Vector3(1.5, 0.95, 0), Color("1c1a18"), 3)
		_b(g, Vector3(1.05, 0.05, 1.35), Vector3(0.95, 1.4, 0), c.lightened(0.08), 3, Vector3(0, 0, 1.15))
	if n == "wreck_flat":
		_c(g, 0.34, 0.2, Vector3(-0.6, 0.0, 1.5), Color("24221f"), 2)


func _heap(g: Node3D, at: Vector3, rad: float, cols: Array) -> void:
	for i in int(14 * rad) + 5:
		var a := r.randf() * TAU
		var d := sqrt(r.randf()) * rad
		var s := r.randf_range(0.15, 0.5)
		_b(g, Vector3(s * r.randf_range(0.8, 2.2), s * 0.4, s), at + Vector3(cos(a) * d, (1.0 - d / rad) * rad * 0.45 + 0.08, sin(a) * d * 0.7), _pick(cols), 3, Vector3(r.randf_range(-0.4, 0.4), r.randf() * TAU, r.randf_range(-0.4, 0.4)))


func _branch(g: Node3D, a: Vector3, dir: Vector3, len: float, rad: float, lvl: int) -> void:
	var m := CylinderMesh.new()
	m.top_radius = rad * 0.65
	m.bottom_radius = rad
	m.height = len
	m.radial_segments = 7
	var mi := MeshInstance3D.new()
	mi.mesh = m
	mi.material_override = t.surf(Color("5c4b3c"), 1, 0.8)
	var q := Quaternion(Vector3.UP, dir)
	mi.transform = Transform3D(Basis(q), a + dir * len / 2)
	g.add_child(mi)
	if lvl <= 1:
		return
	for i in 3:
		var d2 := (dir + Vector3(r.randf_range(-0.9, 0.9), r.randf_range(-0.1, 0.4), r.randf_range(-0.9, 0.9))).normalized()
		_branch(g, a + dir * len * r.randf_range(0.75, 1.0), d2, len * r.randf_range(0.55, 0.75), rad * 0.6, lvl - 1)
