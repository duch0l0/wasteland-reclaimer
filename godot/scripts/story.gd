extends Node
## Разговоры, терминалы, запертые люки: данные — data/story.json (tools/godot/story_export.py).
## Флаги, задания и опыт живут дольше сцены (как Town.bag); сохранения на диск пока нет.

static var flags := {}
static var quests := {}          # id → стадия
static var xp := 0

const INK := Color("e8d9b0")
const GOLD := Color("f0d79a")
const GREEN := Color("7dff9a")
const DUMP_ROWS := 17
const DUMP_COLS := 26
const JUNK := "!@#$%^&*()-_=+{};:'\",.<>/?|"

var town
var db := {}
var people := {}                 # id → {actor, cont}
var box: Control = null          # открытое окно; пока оно есть, герой стоит
var opts: Array[Button] = []
var who := {}                    # с кем говорим: запись контейнера
var term := ""
var low := true                  # окно разговора внизу
var hack := {}
var mono: FontFile


func setup(t) -> void:
	town = t
	db = JSON.parse_string(FileAccess.get_file_as_string("res://data/story.json"))
	mono = FontFile.new()
	mono.load_dynamic_font(_asset("fonts/DejaVuSansMono.ttf"))
	var here: String = town.scene_path().get_file()
	var o: Vector2 = town._obj_px(Vector3.ZERO)
	for e in db.things.get(here, []):
		var c: Dictionary = e.duplicate(true)
		c.hit = [c.hit[0] + o.x, c.hit[1] + o.y, c.hit[2], c.hit[3]]
		town.conts.append(c)
	for c in town.conts:
		if db.locks.has(c.id):
			c.lock = db.locks[c.id]


func spawn() -> void:
	for e in db.people.get(town.scene_path().get_file(), []):
		town.data.cast[e.id] = {"height": e.height}
		var a = town._spawn(e.id, town.cell_of(Vector3(e.at[0], 0, e.at[1])))
		if a == null:
			continue
		var z0: Vector2i = town.cell_of(Vector3(e.zone[0], 0, e.zone[1]))
		a.zone = Rect2i(z0, town.cell_of(Vector3(e.zone[2], 0, e.zone[3])) - z0)
		var c := {"id": e.id, "name": e.name, "talk": e.id, "pos": e.at, "hit": [0, 0, 0, 0], "loot": {}}
		town.conts.append(c)
		people[e.id] = {"actor": a, "cont": c}
	_follow()


func _process(_dt: float) -> void:
	_follow()
	# как sync_story в src/game/quests.py: находка сама двигает задание
	if int(town.inventory.get("чей-то глаз", 0)) > 0 and int(quests.get("mq_grandpa", 0)) < 20:
		apply([{"type": "quest", "id": "mq_grandpa", "stage": 20}])


func _follow() -> void:
	# щелчок ловит человека там, где он сейчас; в закрытом доме его не видно — и не поймать
	for p in people.values():
		var at: Vector3 = p.actor.position
		var px: Vector2 = town._obj_px(at)
		p.cont.pos = [at.x, at.z]
		p.actor.wander = who != p.cont and town.cont_go != p.cont      # к нему идут — ждёт на месте
		p.cont.hit = [px.x - 27, px.y - 125, 54, 130] if town.seen_inside(at) else [0, 0, 0, 0]


func locked(c) -> String:
	if not c.has("lock"):
		return ""
	if c.lock.has("item"):          # заперто, пока в рюкзаке нет предмета (ключ-карта)
		return "" if int(town.inventory.get(c.lock.item, 0)) > 0 else str(c.lock.msg)
	return c.lock.msg if not flags.get(c.lock.flag, false) else ""


# --- условия и последствия: те же имена, что в src/game/quests.py -------------------------

func check(q: Dictionary) -> bool:
	for k in q:
		var v = q[k]
		match k:
			"flag":
				if not flags.get(v, false): return false
			"not_flag":
				if flags.get(v, false): return false
			"flags_any":
				if not v.any(func(f): return flags.get(f, false)): return false
			"flags_all":
				if not v.all(func(f): return flags.get(f, false)): return false
			"not_flags":
				if v.any(func(f): return flags.get(f, false)): return false
			"stage":
				if int(quests.get(v[0], 0)) < int(v[1]): return false
			"stage_lt":
				if int(quests.get(v[0], 0)) >= int(v[1]): return false
			"item":
				if int(town.inventory.get(v, 0)) < int(q.get("count", 1)): return false
			"no_item":
				if int(town.inventory.get(v, 0)) > 0: return false
			"count":
				pass
			_:
				push_error("story: условие «%s» не умеем" % k)
				return false
	return true


func apply(list: Array) -> void:
	for e in list:
		if not check(e.get("if", {})):
			continue
		match e.type:
			"set_flag":
				flags[e.flag] = e.get("value", true)
			"xp":
				xp += int(e.amount)
				town._say("Опыт: +%d" % int(e.amount))
			"caps":
				_give("крышки", int(e.count))
			"give":
				_give(e.item, int(e.get("count", 1)))
			"take":
				_give(e.item, -int(e.get("count", 1)))
			"quest":
				var was := int(quests.get(e.id, 0))
				if int(e.stage) > was:
					quests[e.id] = int(e.stage)
					var q: Dictionary = db.quests[e.id]
					town._sfx("quest")
					town._say(("Задание выполнено: «%s»" if int(e.stage) >= int(q.done) else ("Новое задание: «%s»" if was == 0 else "Задание обновлено: «%s»")) % q.title)
			_:
				push_error("story: последствие «%s» не умеем" % e.type)


func _give(item: String, n: int) -> void:
	var left := int(town.inventory.get(item, 0)) + n
	if left > 0:
		town.inventory[item] = left
	else:
		town.inventory.erase(item)
	town._say(("Получено: %s" if n > 0 else "Отдано: %s") % item + (" ×%d" % absi(n) if absi(n) > 1 else ""))


func _once(key: String, list: Array) -> void:
	if not flags.get("read_" + key, false):
		flags["read_" + key] = true
		apply(list)


# --- окна -------------------------------------------------------------------------------

func _asset(p: String) -> String:
	return ProjectSettings.globalize_path("res://") + "../assets/" + p


func _pic(p: String) -> Texture2D:
	if not FileAccess.file_exists(_asset(p)):
		return null
	var im := Image.load_from_file(_asset(p))
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


func close() -> void:
	if box:
		box.queue_free()
		box = null
	opts.clear()
	who = {}
	term = ""
	hack = {}


func _window(size: Vector2, place: int, back: Color, edge: Color) -> VBoxContainer:
	var keep := who
	var t := term
	if box:
		box.queue_free()
	opts.clear()
	who = keep
	term = t
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP          # щелчок мимо окна героя не уводит
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = back
	sb.border_color = edge
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(3)
	sb.set_content_margin_all(18)
	p.add_theme_stylebox_override("panel", sb)
	p.custom_minimum_size = size
	p.set_anchors_and_offsets_preset(place, Control.PRESET_MODE_MINSIZE, 24)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = {Control.PRESET_CENTER_BOTTOM: Control.GROW_DIRECTION_BEGIN, Control.PRESET_CENTER_TOP: Control.GROW_DIRECTION_END}.get(place, Control.GROW_DIRECTION_BOTH)
	root.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	p.add_child(v)
	town.ui_layer.add_child(root)
	box = root
	return v


func _label(text: String, size: int, c: Color, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	if font:
		l.add_theme_font_override("font", font)
	return l


func _option(to: Container, text: String, c: Color, font: Font, f: Callable) -> void:
	var b := Button.new()
	b.text = "%d. %s" % [opts.size() + 1, text]
	b.set_meta("text", text)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var off := StyleBoxEmpty.new()
	off.set_content_margin_all(5)
	var on := StyleBoxFlat.new()
	on.bg_color = Color(c, 0.16)
	on.set_content_margin_all(5)
	for s in ["normal", "focus", "disabled"]:
		b.add_theme_stylebox_override(s, off)
	for s in ["hover", "pressed"]:
		b.add_theme_stylebox_override(s, on)
	b.add_theme_color_override("font_color", c)
	b.add_theme_color_override("font_hover_color", c.lightened(0.35))
	b.add_theme_color_override("font_pressed_color", c.lightened(0.35))
	b.add_theme_font_size_override("font_size", 18)
	if font:
		b.add_theme_font_override("font", font)
	b.pressed.connect(f)
	opts.append(b)
	to.add_child(b)


func key(ev: InputEvent) -> void:
	if not (ev is InputEventKey and ev.pressed and not ev.echo):
		return
	if ev.keycode == KEY_ESCAPE or ev.keycode == KEY_BACKSPACE:
		if term != "" and not box.has_meta("menu"):
			_menu()
		else:
			close()
	elif ev.keycode >= KEY_1 and ev.keycode <= KEY_9 and ev.keycode - KEY_1 < opts.size():
		opts[ev.keycode - KEY_1].pressed.emit()


# --- разговор ---------------------------------------------------------------------------

func talk(c) -> void:
	who = c
	town.msg = ""
	town.msg_t = 0.0
	var a: Node3D = people[c.id].actor
	a.wander = false
	a.path.clear()
	var to: Vector3 = town.player.position - a.position
	a.create_tween().tween_property(a, "rotation:y", a.rotation.y + angle_difference(a.rotation.y, atan2(to.x, to.z)), 0.3)
	town._sfx("dialog")
	var st = db.talks[c.talk].start
	if st is Array:
		for s in st:
			if check(s.get("if", {})):
				st = s.node
				break
	_node(st)


func _node(id: String) -> void:
	var n: Dictionary = db.talks[who.talk].nodes[id]
	# окно — с той половины экрана, где собеседника нет
	var y: float = town.cam.unproject_position(people[who.id].actor.position).y / town.get_viewport().get_visible_rect().size.y
	low = y < (0.62 if low else 0.5)
	var v := _window(Vector2(940, 0), Control.PRESET_CENTER_BOTTOM if low else Control.PRESET_CENTER_TOP, Color(0.09, 0.07, 0.05, 0.95), Color("8a6a3a"))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 18)
	v.add_child(h)
	var face := _pic("portraits/fifteen/%s.png" % who.talk)
	if face:
		var r := TextureRect.new()
		r.texture = face
		r.custom_minimum_size = Vector2(150, 150)
		r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		r.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		h.add_child(r)
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 8)
	h.add_child(right)
	right.add_child(_label(who.name, 22, GOLD))
	var text: String = n.text
	right.add_child(_label(text.trim_prefix(text.get_slice(":", 0) + ": ") if text.begins_with(who.name.get_slice(" ", 0)) else text, 18, INK))
	v.add_child(HSeparator.new())
	for o in n.options:
		if check(o.get("if", {})):
			_option(v, o.label, Color("d9b86a"), null, func(): _pick(o))


func _pick(o: Dictionary) -> void:
	apply(o.get("effects", []))
	if o.get("next") == null:
		close()
	else:
		_node(o.next)


# --- терминал ---------------------------------------------------------------------------

func open_term(id: String) -> void:
	term = id
	town.msg = ""
	town.msg_t = 0.0
	town._sfx("terminal_key_1")
	apply(db.terms[id].get("on_open", []))
	_menu()


func _screen() -> VBoxContainer:
	var v := _window(Vector2(900, 560), Control.PRESET_CENTER, Color(0.015, 0.06, 0.03, 0.97), Color("4a5a48"))
	for s in db.terms[term].header:
		var l := _label(s, 17, Color(GREEN, 0.75), mono)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(l)
	var sep := HSeparator.new()
	sep.modulate = GREEN
	v.add_child(sep)
	return v


func _menu() -> void:
	hack = {}
	var v := _screen()
	box.set_meta("menu", true)
	var list: Array = db.terms[term].entries
	for i in list.size():
		if check(list[i].get("if", {})):
			var shut: bool = list[i].has("lock") and not flags.get(_lock_key(i) + "_open", false)
			_option(v, "[%s]%s" % [list[i].label, "  — закрыто" if shut else ""], GREEN, mono, func(): _entry(i))
	_option(v, "Выключить", Color(GREEN, 0.7), mono, close)


func _lock_key(i: int) -> String:
	return "term_%s_%s" % [term, db.terms[term].entries[i].lock.id]


func _entry(i: int) -> void:
	town._sfx("terminal_key_%d" % randi_range(1, 4))
	var e: Dictionary = db.terms[term].entries[i]
	if e.has("lock") and not flags.get(_lock_key(i) + "_open", false):
		_locked(i)
		return
	var d: Dictionary = db.docs[e.doc] if e.has("doc") else e
	var v := _screen()
	v.add_child(_label("> " + e.label, 19, GREEN, mono))
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(0, 400)
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(sc)
	var h := HBoxContainer.new()
	h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_theme_constant_override("separation", 18)
	sc.add_child(h)
	var t := _label(d.text, 17, GREEN, mono)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	h.add_child(t)
	var im: Texture2D = _pic(d.illustration) if d.has("illustration") else null
	if im:
		var r := TextureRect.new()
		r.texture = im
		r.modulate = Color("8dffa8")
		r.custom_minimum_size = Vector2(300, 300.0 * im.get_height() / im.get_width())
		r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		r.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		h.add_child(r)
	_option(v, "Назад", Color(GREEN, 0.7), mono, _menu)
	_once("doc_" + e.doc if e.has("doc") else "%s_%d" % [term, i], d.get("effects", []))


func _locked(i: int) -> void:
	var l: Dictionary = db.terms[term].entries[i].lock
	var out: bool = flags.get(_lock_key(i) + "_lockout", false)
	var v := _screen()
	v.add_child(_label("> " + db.terms[term].entries[i].label, 19, GREEN, mono))
	v.add_child(_label("ТЕРМИНАЛ ЗАБЛОКИРОВАН. Остаётся узнать пароль." if out else "ДОСТУП ЗАКРЫТ. Введите пароль.", 17, GREEN, mono))
	if flags.get(l.get("know_flag", ""), false):
		_option(v, "Ввести пароль: " + l.password, GREEN, mono, func(): _unlock(i))
	if not out:
		_option(v, "Взломать", GREEN, mono, func(): _hack_start(i))
	_option(v, "Назад", Color(GREEN, 0.7), mono, _menu)


func _unlock(i: int) -> void:
	flags[_lock_key(i) + "_open"] = true
	town._sfx("terminal_ok")
	_entry(i)


func _hack_start(i: int) -> void:
	# дамп памяти у записи всегда один и тот же; у каждого слова своя строка
	var pw: String = db.terms[term].entries[i].lock.password
	var rnd := RandomNumberGenerator.new()
	rnd.seed = ("%s:%d" % [term, i]).hash()
	var pool: Array = db.hack[str(pw.length())].filter(func(w): return w != pw)
	var pick := func(a: Array, n: int) -> Array:
		a = a.duplicate()
		var r := []
		while r.size() < n and not a.is_empty():
			r.append(a.pop_at(rnd.randi_range(0, a.size() - 1)))
		return r
	var words: Array = pick.call(pool, int(db.terms[term].entries[i].lock.get("words", 12)) - 1) + [pw]
	words = pick.call(words, words.size())
	var rows: Array = pick.call(range(DUMP_ROWS * 2), words.size())
	var dump := []
	for r in DUMP_ROWS * 2:
		var s := ""
		for _k in DUMP_COLS:
			s += JUNK[rnd.randi_range(0, JUNK.length() - 1)]
		var w: String = words[rows.find(r)] if r in rows else ""
		var at := rnd.randi_range(0, DUMP_COLS - w.length())
		dump.append([s.substr(0, at), w, s.substr(at + w.length())])
	hack = {"i": i, "pw": pw, "words": words, "dump": dump, "tries": 4, "tried": [], "log": []}
	_hack_draw()


func _hack_draw() -> void:
	var v := _screen()
	v.add_child(_label("Попыток осталось: %d  %s" % [hack.tries, "■ ".repeat(hack.tries)], 17, GREEN, mono))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 22)
	h.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(h)
	for col in 2:
		var t := RichTextLabel.new()
		t.bbcode_enabled = true
		t.scroll_active = false
		t.autowrap_mode = TextServer.AUTOWRAP_OFF
		t.custom_minimum_size = Vector2(330, 0)
		t.add_theme_font_override("normal_font", mono)
		t.add_theme_font_size_override("normal_font_size", 16)
		t.add_theme_color_override("default_color", Color(GREEN, 0.55))
		var s := ""
		for r in range(col * DUMP_ROWS, (col + 1) * DUMP_ROWS):
			var d: Array = hack.dump[r]
			var w: String = d[1]
			s += "0x%X " % (0xF4A0 + r * 12)
			s += d[0]
			if w != "":
				s += ".".repeat(w.length()) if w in hack.tried else "[color=#b8ffc8][url=%s]%s[/url][/color]" % [w, w]
			s += d[2] + "\n"
		t.text = s
		t.meta_clicked.connect(func(w): _guess(str(w)))
		h.add_child(t)
	h.add_child(_label("\n".join(hack.log.slice(-14)), 15, GREEN, mono))
	h.get_child(2).custom_minimum_size = Vector2(230, 0)
	h.get_child(2).size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	_option(v, "Назад", Color(GREEN, 0.7), mono, _menu)


func _guess(w: String) -> void:
	if w in hack.tried or hack.tries <= 0:
		return
	hack.log.append(">" + w)
	if w == hack.pw:
		xp += 10
		town._say("Терминал взломан. Опыт: +10")
		_unlock(hack.i)
		return
	var same := 0
	for k in w.length():
		same += int(w[k] == hack.pw[k])
	hack.tried.append(w)
	hack.tries -= 1
	hack.log.append_array([">Отказ в доступе", ">Совпадение: %d" % same])
	town._sfx("terminal_err")
	if hack.tries <= 0:
		flags[_lock_key(hack.i) + "_lockout"] = true
		town._say("Терминал заблокирован. Остаётся узнать пароль.")
		_locked(hack.i)
		return
	_hack_draw()
