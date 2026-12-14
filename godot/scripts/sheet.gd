extends RefCounted
# Полотно города в видеопамяти: куски 512×512 px с каймой в 1 px. Пустые куски не хранятся, «без крыши» и
# «без стен» — только там, где есть дом. Целиком полотно Пятнадцатой (12390×6740) в пяти слоях занимало
# 1.7 ГБ в памяти и ещё столько же на видеокарте; открытая дверь перезаливала по 334 МБ на слой.
const CH := 512
const FULL := CH + 2
const COLOR := ["ext", "int", "bare"]

var size := Vector2i.ZERO
var grid := Vector2i.ZERO
var idx: Image                # RGBAF: номера слоёв кусков (R ext, G int, B bare, A mask)
var idx_tex: ImageTexture
var col: Texture2DArray
var mask: Texture2DArray
var obj := {}                 # клетка → Image RGB8: R,G — номер куска картины, B — класс (только в памяти)
var live := {}                # слой col → Image: куски, которые правят двери и ящики


static func _cut(im: Image, c: Vector2i) -> Image:
	var out := Image.create(FULL, FULL, false, im.get_format())
	out.blit_rect(im, Rect2i(c * CH - Vector2i.ONE, Vector2i(FULL, FULL)), Vector2i.ZERO)
	return out


static func _array(n: int, fmt: int, fill := Color(0, 0, 0, 0)) -> Texture2DArray:
	var blank := Image.create(FULL, FULL, false, fmt)
	blank.fill(fill)
	var l: Array[Image] = []
	l.resize(maxi(n, 1))
	l.fill(blank)
	var t := Texture2DArray.new()
	t.create_from_images(l)
	return t


func build(imgs: Dictionary) -> void:
	# imgs: ext, int, bare — RGBA8, mask — RG8, obj — RGB8; слои освобождаются по мере разборки
	size = imgs.ext.get_size()
	grid = Vector2i((Vector2(size) / CH).ceil())
	idx = Image.create(grid.x, grid.y, false, Image.FORMAT_RGBAF)
	var cols := 1
	var masks := 1
	var put := {"ext": {}, "int": {}, "bare": {}, "mask": {}}
	for y in grid.y:
		for x in grid.x:
			var c := Vector2i(x, y)
			if not imgs.ext.get_region(_rect(c)).is_invisible():
				put.ext[c] = cols
				cols += 1
			var m := _cut(imgs.mask, c)
			var md := m.get_data()
			var any := false
			for i in range(0, md.size(), 2):
				if md[i] > 0:
					any = true
					break
			if any:
				put.mask[c] = masks
				masks += 1
				for n in ["int", "bare"]:
					put[n][c] = cols
					cols += 1
			var o := _cut(imgs.obj, c)
			if o.get_data().count(0) < FULL * FULL * 3:
				obj[c] = o
			var e: float = put.ext.get(c, 0)
			idx.set_pixel(x, y, Color(e, put.int.get(c, e), put.bare.get(c, e), put.mask.get(c, 0)))
	imgs.erase("obj")
	mask = _array(masks, Image.FORMAT_RG8)
	for c in put.mask:
		mask.update_layer(_cut(imgs.mask, c), put.mask[c])
	imgs.erase("mask")
	col = _array(cols, Image.FORMAT_RGBA8)
	for n in COLOR:
		for c in put[n]:
			col.update_layer(_cut(imgs[n], c), put[n][c])
		imgs.erase(n)
	idx_tex = ImageTexture.create_from_image(idx)


func _rect(c: Vector2i) -> Rect2i:
	return Rect2i(c * CH, Vector2i(CH, CH)).intersection(Rect2i(Vector2i.ZERO, size))


func store(f: FileAccess) -> void:
	f.store_var({"size": size, "idx": idx.get_data(), "cols": col.get_layers(), "masks": mask.get_layers(), "obj": obj.keys()})
	for i in range(1, col.get_layers()):
		f.store_var(col.get_layer_data(i).get_data().compress(FileAccess.COMPRESSION_ZSTD))
	for i in range(1, mask.get_layers()):
		f.store_var(mask.get_layer_data(i).get_data().compress(FileAccess.COMPRESSION_ZSTD))
	for c in obj:
		f.store_var(obj[c].get_data().compress(FileAccess.COMPRESSION_ZSTD))


func load_from(f: FileAccess) -> bool:
	var d = f.get_var()
	if not d is Dictionary:
		return false
	size = d.size
	grid = Vector2i((Vector2(size) / CH).ceil())
	idx = Image.create_from_data(grid.x, grid.y, false, Image.FORMAT_RGBAF, d.idx)
	idx_tex = ImageTexture.create_from_image(idx)
	col = _array(d.cols, Image.FORMAT_RGBA8)
	for i in range(1, d.cols):
		col.update_layer(_read(f, Image.FORMAT_RGBA8, 4), i)
	mask = _array(d.masks, Image.FORMAT_RG8)
	for i in range(1, d.masks):
		mask.update_layer(_read(f, Image.FORMAT_RG8, 2), i)
	for c in d.obj:
		obj[c] = _read(f, Image.FORMAT_RGB8, 3)
	return true


func _read(f: FileAccess, fmt: int, bpp: int) -> Image:
	var raw: PackedByteArray = f.get_var()
	return Image.create_from_data(FULL, FULL, false, fmt, raw.decompress(FULL * FULL * bpp, FileAccess.COMPRESSION_ZSTD))


func layer_of(n: String, c: Vector2i) -> int:
	return int(idx.get_pixelv(c)[COLOR.find(n)])


func blend(n: String, patch: Image, at: Vector2i) -> void:
	_put(n, patch, at, true)


func blit(n: String, patch: Image, at: Vector2i) -> void:
	_put(n, patch, at, false)


func _put(n: String, patch: Image, at: Vector2i, mix_in: bool) -> void:
	# правка картины на ходу (открытая дверь): перезаливаются только задетые куски
	var all := Rect2i(Vector2i.ZERO, patch.get_size())
	for y in range(maxi(0, (at.y - 1) / CH), mini(grid.y - 1, (at.y + all.size.y + 1) / CH) + 1):
		for x in range(maxi(0, (at.x - 1) / CH), mini(grid.x - 1, (at.x + all.size.x + 1) / CH) + 1):
			var c := Vector2i(x, y)
			var i := layer_of(n, c)
			if i == 0 or (n != "ext" and i == layer_of("ext", c)):
				continue              # тут не нарисовано или нет дома — слой не виден
			if not live.has(i):
				live[i] = col.get_layer_data(i)
			var to := at - c * CH + Vector2i.ONE
			if mix_in:
				live[i].blend_rect(patch, all, to)
			else:
				live[i].blit_rect(patch, all, to)
			col.update_layer(live[i], i)


func region(n: String, r: Rect2i) -> Image:
	# кусок полотна обратно картинкой: «было» под дверью, полотно на диск
	var out := Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
	for y in range(maxi(0, r.position.y / CH), mini(grid.y - 1, (r.end.y - 1) / CH) + 1):
		for x in range(maxi(0, r.position.x / CH), mini(grid.x - 1, (r.end.x - 1) / CH) + 1):
			var c := Vector2i(x, y)
			var i := layer_of(n, c)
			if i > 0:
				var im: Image = live[i] if live.has(i) else col.get_layer_data(i)
				out.blit_rect(im, Rect2i(1, 1, CH, CH), c * CH - r.position)
	return out


func obj_at(px: Vector2i) -> Color:
	var im: Image = obj.get(px / CH)
	if im == null or px.x < 0 or px.y < 0:
		return Color(0, 0, 0)
	return im.get_pixelv(px - (px / CH) * CH + Vector2i.ONE)
