extends Node3D
## Цветные выходы на земле: "zones" в painted/<имя>.json —
##   {"id", "name", "kind": "world" | "zone", "rect": [x0, z0, x1, z1] м, "dir": [x, z], "to": {"scene", "start": [x, z]}}
## Герой вошёл в полосу — переход. Появился внутри полосы — сработает, только когда выйдет и войдёт снова.

const TINT := {"world": Color("ffb03a"), "zone": Color("3fd0c0")}
var town
var zones := []
var inside := ""


func setup(t, list: Array) -> void:
	town = t
	for z in list:
		var r: Array = z.rect
		var q := {"id": z.id, "name": z.name, "kind": z.kind, "to": z.get("to", {}), "rect": Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1])}
		var m := ShaderMaterial.new()
		m.shader = preload("res://scripts/exit_zone.gdshader")
		m.render_priority = 1
		m.set_shader_parameter("tint", TINT[z.kind])
		m.set_shader_parameter("size", q.rect.size)
		m.set_shader_parameter("dir", Vector2(z.dir[0], z.dir[1]))
		var pm := PlaneMesh.new()
		pm.size = q.rect.size
		var g := MeshInstance3D.new()
		g.mesh = pm
		g.material_override = m
		g.position = Vector3(q.rect.get_center().x, 0.04, q.rect.get_center().y)
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		g.set_meta("noblock", true)
		add_child(g)
		q.mat = m
		q.near = 0.0
		zones.append(q)
	inside = _at(_hero())


func _hero() -> Vector2:
	return Vector2(town.player.position.x, town.player.position.z) if town.player else Vector2(-99, -99)


func _at(p: Vector2) -> String:
	for z in zones:
		if z.rect.has_point(p):
			return z.id
	return ""


## Полоса под мышью — для подписи
func hover(screen: Vector2):
	var a: Vector3 = town.cam.project_ray_origin(screen)
	var b: Vector3 = town.cam.project_ray_normal(screen)
	if absf(b.y) < 0.001:
		return null
	var p := a - b * (a.y / b.y)
	var id := _at(Vector2(p.x, p.z))
	for z in zones:
		if z.id == id:
			return z
	return null


func _process(dt: float) -> void:
	if not town or not town.player:
		return
	var h := _hero()
	var over = hover(get_viewport().get_mouse_position())
	for z in zones:
		var d: float = h.distance_to(h.clamp(z.rect.position, z.rect.end))
		z.near = move_toward(z.near, 1.0 if d < 5.0 or over == z else 0.0, dt / 0.4)
		z.mat.set_shader_parameter("near", z.near)
	var now := _at(h)
	if now == inside:
		return
	inside = now
	for z in zones:
		if z.id == now:
			_leave(z)


func _leave(z) -> void:
	print("ВЫХОД ", z.id)
	var to: Dictionary = z.to
	if to.has("scene") and FileAccess.file_exists("res://painted/%s.json" % to.scene):
		town.player.path.clear()
		town._travel(to)
	elif z.kind == "world":
		town._say("Дальше — пустошь. Карта мира ещё не готова.")
	else:
		town._say("%s: эта зона ещё не готова." % z.name)
