extends Node
## Проверка куска толпой героев: --crowd=x,y,w,h (общие px G) --crowdout=/путь/имя [--crowdn=60] [--crowdtime=24] [--seed=1]
## 1) герои встают вплотную ко всем вещам и стенам куска → имя_stand.png (+ имя_stand0.png без героев);
## 2) все сразу бегут к случайным точкам; каждый кадр проверяется пол под ногами; снимки имя_walkN.png.
## Внутри дома: добавить --crowdhouse=ВЫВЕСКА --doors=open — крыша снята, герои стоят и бегают только в нём.
## --crowdfight: первые 12 — «в бою»: их видно сквозь стены (ореол).
## Метка под ногами видна сквозь всё: метка есть, героя нет — его закрыла вещь (верно ли — смотреть глазами).

var town
var heroes: Array[Node3D] = []
var free_cells: Array[Vector2i] = []
var rect := Rect2()


func px_g(p: Vector3) -> Vector2:
	return Vector2((p.x - p.z) * 53.033, (p.x + p.z) * 26.5165 - 65.0 * p.y)


func run(t) -> void:
	town = t
	var v: PackedStringArray = town.arg("--crowd").split(",")
	rect = Rect2(float(v[0]), float(v[1]), float(v[2]), float(v[3]))
	var out: String = town.arg("--crowdout")
	var n := int(town.arg("--crowdn")) if town.arg("--crowdn") != "" else 60
	var secs := float(town.arg("--crowdtime")) if town.arg("--crowdtime") != "" else 24.0
	seed(int(town.arg("--seed")) if town.arg("--seed") != "" else 1)
	var root := get_tree().root
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
	root.content_scale_size = Vector2i(rect.size)
	town.hud.visible = false
	town.zoom = rect.size.y / 75.0
	var mid := rect.get_center()
	var a := mid.x / 53.033
	var b := mid.y / 26.5165
	town.cam_free = town._obj_px(Vector3((a + b) / 2.0, 0, (b - a) / 2.0))
	town.player.visible = false
	var sign: String = town.arg("--crowdhouse")

	# куда вообще можно дойти от начала игры
	var c0: Vector2i = town.cell_of(town.player.position)
	var seen := {c0: true}
	var q: Array[Vector2i] = [c0]
	while not q.is_empty():
		var c: Vector2i = q.pop_back()
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if not seen.has(c + d) and town.walkable(c + d):
				seen[c + d] = true
				q.append(c + d)
	if sign != "":                       # крышу снимает сам герой — невидимый, в середине дома
		for h in town.houses:
			if h.sign == sign:
				town.player.position = town.nearest_free(Vector3(h.rect.get_center().x, 0, h.rect.get_center().y))
	var edge: Array[Vector2i] = []
	var lost := 0
	for x in town.astar.region.size.x:
		for y in town.astar.region.size.y:
			var c := Vector2i(x, y)
			var p: Vector3 = town.cell_pos(c)
			if not rect.grow(-30).has_point(px_g(p)) or not town.walkable(c) or _indoor(p) != sign:
				continue
			if not seen.has(c):
				lost += 1
				continue
			free_cells.append(c)
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, -1)]:
				if not town.walkable(c + d):
					edge.append(c)
					break
	print("ТОЛПА свободных клеток %d, у препятствий %d, недостижимых %d" % [free_cells.size(), edge.size(), lost])
	await get_tree().create_timer(2.0).timeout
	await _snap(out + "_stand0.png")

	edge.shuffle()
	var at: Array[Vector2i] = []
	for gap in [9.0, 7.0, 5.0, 4.0]:     # сперва пореже, чтобы хватило на весь кусок
		for c in edge:
			if at.size() >= n:
				break
			if at.all(func(o): return Vector2(o - c).length() >= gap):
				at.append(c)
	for c in at:
		var h: Node3D = town._spawn("reed", c)
		h.wander = false
		h.fighting = town.flags.has("--crowdfight") and heroes.size() < 12    # первые 12 — «враги в бою», с ореолом
		h.position = town.cell_pos(c)
		h.add_child(_dot())
		heroes.append(h)
	await get_tree().create_timer(1.5).timeout
	await _snap(out + "_stand.png")

	var bad := {}
	var visited := {}
	var arrived := 0
	var trips := 0
	var shots := 0
	var last := []
	var still := []
	for h in heroes:
		last.append(h.position)
		still.append(0.0)
	var t0 := Time.get_ticks_msec()
	var left := secs
	while left > 0.0:
		await get_tree().process_frame
		var dt := get_process_delta_time()
		left -= dt
		for i in heroes.size():
			var h := heroes[i]
			var c: Vector2i = town.cell_of(h.position)
			visited[c] = true
			if not town.walkable(c):
				bad[c] = true
			if h.path.is_empty():
				arrived += 1
				for _k in 20:
					var to: Vector2i = free_cells[randi() % free_cells.size()]
					if Vector2(to - c).length() < 60:
						h.go(to, true)
						if not h.path.is_empty():
							trips += 1
							break
				still[i] = 0.0
			elif h.position.distance_to(last[i]) < 1e-4:
				still[i] += dt
				if still[i] > 2.0:
					bad[c] = true
					print("ТОЛПА застрял ", h.position)
					h.path.clear()
			else:
				still[i] = 0.0
			last[i] = h.position
		if secs - left > (shots + 1) * secs / 4.0 and shots < 3:
			shots += 1
			await _snap(out + "_walk%d.png" % shots)
	print("ТОЛПА героев %d, переходов %d, пройдено клеток %d, на занятом или застряли: %d %s" % [heroes.size(), trips, visited.size(), bad.size(), bad.keys().slice(0, 10)])
	get_tree().quit()


func _indoor(p: Vector3) -> String:
	for h in town.houses:
		if h.rect.has_point(Vector2i(floori(p.x), floori(p.z))):
			return h.sign
	return ""


func _dot() -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := CylinderMesh.new()
	m.top_radius = 0.07
	m.bottom_radius = 0.07
	m.height = 0.01
	mi.mesh = m
	var s := StandardMaterial3D.new()
	s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	s.albedo_color = Color(0, 1, 1)
	s.no_depth_test = true
	s.render_priority = 100
	mi.material_override = s
	return mi


func _snap(path: String) -> void:
	await get_tree().process_frame
	RenderingServer.force_draw(false)      # экран спит — окно само не рисуется
	get_viewport().get_texture().get_image().save_png(path)
	print("ТОЛПА снимок ", path)
