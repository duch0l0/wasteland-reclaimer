extends Node3D
## Житель или герой: модель glb со всеми клипами (tools/godot/bake_actor.py), ходит по клеткам.

const WALK := 1.25          # м/с
const RUN := 3.4

var town                    # town.gd: пути и проходимость
var anim: AnimationPlayer
var path: PackedVector2Array = []
var speed := WALK
var home := Vector2i.ZERO
var zone := Rect2i()        # где бродит житель (пусто — вокруг дома)
var wander := true
var rest := 0.0
var fidgets: PackedStringArray = []
var _clip := ""
var steer := Vector3.ZERO   # ход клавишами (герой): направление по полу
var steer_run := false
var halo := 0.0             # ореол сквозь стены, 0..1 (town.gd _spots)
var fighting := false:      # в активной фазе боя: врага видно за стеной и скалой, как героя
	set(v):
		fighting = v
		if v:
			add_to_group("fighting")
		else:
			remove_from_group("fighting")
			halo = 0.0


func setup(t, model: PackedScene, meta: Dictionary, height_px: float, at: Vector2i) -> void:
	town = t
	home = at
	var m: Node3D = model.instantiate()
	add_child(m)
	var b: Array = meta.get("bounds", [[0, 0, 0], [0, 0, 1]])
	var tall: float = max(0.1, float(b[1][2]) - float(b[0][2]))
	m.scale = Vector3.ONE * (height_px / 130.0 * 1.7 / tall)
	# перёд модели — по скелету (от пяток к носкам): у Tripo модели в покое повёрнуты по-разному
	var sk := _find_skel(m)
	if sk:
		var v := Vector3.ZERO
		for side in ["Left", "Right"]:
			var f := bone(sk, side + "Foot")
			var toe := bone(sk, side + "ToeBase")
			if f >= 0 and toe >= 0:
				var xf := sk.global_transform
				v += xf * sk.get_bone_global_rest(toe).origin - xf * sk.get_bone_global_rest(f).origin
		v.y = 0
		if v.length() > 1e-4:
			m.rotation.y = -atan2(v.x, v.z)
	anim = _find_anim(m)
	var fl: Dictionary = town.flags
	if fl.has("--noactorshadow"):
		_no_shadow(m)
	if anim:
		for n in anim.get_animation_list():
			var a := anim.get_animation(n)
			_center(a, sk, n in ["idle", "walk", "run"])
			if n in ["idle", "walk", "run"]:
				a.loop_mode = Animation.LOOP_LINEAR
			if n.begins_with("fidget"):
				fidgets.append(n)
		anim.animation_finished.connect(func(_n): _clip = ""; play("idle"))
	if not town.pnt.is_empty():
		_contact()
	position = town.cell_pos(at)
	if fl.has("--noanim") and anim:
		anim.active = false
	rotation.y = randf() * TAU
	rest = randf_range(0.5, 6.0)
	play("idle")


static var _contact_mat: ShaderMaterial


func _contact() -> void:
	# тёмное пятно под ступнями: без него фигура на картине висит в воздухе, как призрак
	if _contact_mat == null:
		_contact_mat = ShaderMaterial.new()
		_contact_mat.shader = Shader.new()
		_contact_mat.shader.code = """shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_never, shadows_disabled, fog_disabled;
void fragment() {
	float d = length(UV - 0.5) * 2.0;
	ALBEDO = mix(vec3(0.22, 0.18, 0.15), vec3(1.0), smoothstep(0.15, 1.0, d));
}"""
	var q := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(0.75, 0.75)
	q.mesh = pm
	q.material_override = _contact_mat
	q.position.y = 0.04
	q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(q)


func _center(a: Animation, sk: Skeleton3D, mean: bool) -> void:
	# таз — над точкой, где стоит герой: в запечённых клипах остаётся сдвиг начала движения (у бега почти метр),
	# и фигура шла бы мимо своей клетки — сквозь вещи. Кольцевые клипы — по среднему, прочие — по первому кадру.
	if sk == null:
		return
	var hips := bone(sk, "Hips")
	if hips < 0:
		return
	var par := sk.get_bone_parent(hips)          # ключи — в системе кости-родителя (Root бывает повёрнут)
	var xf := sk.transform
	var up_node := sk.get_parent()
	while up_node != self and up_node is Node3D:
		xf = up_node.transform * xf
		up_node = up_node.get_parent()
	if par >= 0:
		xf *= sk.get_bone_global_rest(par)
	for i in a.get_track_count():
		if a.track_get_type(i) != Animation.TYPE_POSITION_3D or not str(a.track_get_path(i)).ends_with("Hips"):
			continue
		var n := a.track_get_key_count(i)
		var off := Vector3.ZERO
		for k in (n if mean else mini(n, 1)):
			off += a.track_get_key_value(i, k)
		off /= float(n if mean else 1)
		off = xf * off                             # где таз относительно героя; высоту не трогаем
		off.y = 0.0
		off = xf.basis.inverse() * off
		for k in n:
			a.track_set_key_value(i, k, a.track_get_key_value(i, k) - off)


func _no_shadow(n: Node) -> void:
	if n is GeometryInstance3D:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for c in n.get_children():
		_no_shadow(c)


static func bone(sk: Skeleton3D, tail: String) -> int:
	# импорт Godot меняет «mixamorig:LeftFoot» на «mixamorig_LeftFoot» — ищем по концу имени
	for i in sk.get_bone_count():
		var n := sk.get_bone_name(i)
		if n == tail or n.ends_with(":" + tail) or n.ends_with("_" + tail):
			return i
	return -1


func _find_skel(n: Node) -> Skeleton3D:
	if n is Skeleton3D:
		return n
	for c in n.get_children():
		var a := _find_skel(c)
		if a:
			return a
	return null


func _find_anim(n: Node) -> AnimationPlayer:
	if n is AnimationPlayer:
		return n
	for c in n.get_children():
		var a := _find_anim(c)
		if a:
			return a
	return null


func play(n: String, blend := 0.25) -> void:
	if anim == null or _clip == n or not anim.has_animation(n):
		return
	_clip = n
	anim.play(n, blend)
	if n == "walk" or n == "run":
		anim.speed_scale = 1.0


func go(to: Vector2i, run := false) -> void:
	var from: Vector2i = town.cell_of(position)
	path = town.find_path(from, to)
	if path.size() > 0:
		path.remove_at(0)
	speed = RUN if run else WALK


func _process(dt: float) -> void:
	if steer != Vector3.ZERO:
		# клавиши: шаг, если клетка свободна; упёрся — скользит вдоль препятствия
		path.clear()
		speed = RUN if steer_run else WALK
		var v := steer * speed * dt
		if not town.walkable(town.cell_of(position)):
			position = town.nearest_free(position)   # застрял в занятом — на ближайший свободный пол, а не сквозь вещи
		for d in [v, Vector3(v.x, 0, 0), Vector3(0, 0, v.z)]:
			if d.length() > 1e-5 and town.walkable(town.cell_of(position + d)):
				position += d
				break
		rotation.y = lerp_angle(rotation.y, atan2(steer.x, steer.z), min(1.0, dt * 12.0))
		play("run" if steer_run else "walk", 0.15)
		return
	if path.size() > 0:
		var tgt: Vector3 = town.cell_pos(Vector2i(path[0]))
		var d := tgt - position
		d.y = 0
		var step := speed * dt
		if d.length() <= step:
			position = tgt
			path.remove_at(0)
		else:
			position += d.normalized() * step
			var want := atan2(d.x, d.z)
			rotation.y = lerp_angle(rotation.y, want, min(1.0, dt * 10.0))
		play("run" if speed > WALK else "walk", 0.15)
		if path.size() == 0:
			play("idle")
			rest = randf_range(3.0, 9.0)
		return
	if not wander:
		if _clip != "idle" and not _clip.begins_with("fidget") and not _clip.begins_with("die"):
			play("idle")
		return
	rest -= dt
	if rest > 0:
		return
	if fidgets.size() > 0 and randf() < 0.35:
		play(fidgets[randi() % fidgets.size()])
		rest = randf_range(4.0, 8.0)
		return
	var r := zone if zone.size != Vector2i.ZERO else Rect2i(home - Vector2i(4, 4), Vector2i(9, 9))
	for _i in 8:
		var c := r.position + Vector2i(randi() % max(1, r.size.x + 1), randi() % max(1, r.size.y + 1))
		if town.walkable(c):
			go(c)
			break
	rest = randf_range(2.0, 5.0)
