// Невидимый 3D-каркас под нарисованным фоном: рисует ровно пиксели картинки,
// но пишет глубину — поэтому герой прячется за нарисованными стенами и мебелью.
// Внутри маски дома картинка плавно переходит в вариант «без крыши» (fade).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

#define SHEET_COLOR source_color, filter_linear
#include "res://scripts/sheet.gdshaderinc"
// ореол как в Fallout: перед героем (и врагами в бою) в круге каркас уходит во второй, полупрозрачный проход
uniform int spot_n = 0;
uniform vec4 spots[12];               // xy — экран px, z — радиус px, w — глубина по полу: x+z того, кого открываем
uniform bool halo_on = false;         // только крупное: стены, дома, скалы, навесы, баки
instance uniform float cut_y = 100.0;
// куски-предметы с самой картины (paint_objmask.py); own_tex: пиксель → его хозяин (town.gd _obj_reconcile, шаг 4).
// obj_ch 0 — стены и дома: прячут всегда; 1 — 3D-двойник предмета: прячет героя только своими кусками картины,
// поэтому неточный двойник не «стирает» героя пустым полом или соседней вещью за его спиной
// 65535 — вещей на картине тут нет
uniform sampler2DArray own_tex : filter_nearest;
uniform sampler2D own_idx : filter_nearest;
uniform int obj_ch = 0;
instance uniform float own_id = 0.0;

uniform sampler2D open_tex : filter_nearest, hint_default_black;   // «open» локации: на картине голая земля — тут вещи никого не прячут

uniform sampler2D notch_tex : filter_nearest, hint_default_black;   // «notch» локации: низкий пролёт задней стены — срезанный дом тут не прячет

varying vec3 wp;

bool in_spot(vec2 px) {
	for (int i = 0; i < spot_n; i++) {
		if (wp.x + wp.z - spots[i].w > -0.07 && length((px - spots[i].xy) * vec2(1.0, 0.8)) < spots[i].z) {
			return true;
		}
	}
	return false;
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = uv_o + SCREEN_UV * uv_s;
	if (wp.y > cut_y) {
		discard;
	}
	if (texture(open_tex, uv).r > 0.5 || (cut_y < 50.0 && texture(notch_tex, uv).r > 0.5)) {
		discard;
	}
	vec2 px = sheet_px(uv);
	vec2 l = sheet_uv(px);
	if (obj_ch > 0) {
		vec4 w = textureLod(own_tex, vec3(l, texelFetch(own_idx, ivec2(px / 512.0), 0).r), 0.0);
		float owner = round(w.r * 255.0) + 256.0 * round(w.g * 255.0);
		if (abs(owner - own_id) > 0.5) {
			discard;
		}
	}
	if (halo_on && in_spot(FRAGCOORD.xy)) {
		discard;
	}
	vec4 ix = sheet_idx(px);
	float m = sheet_house(ix.a, l);
	ALBEDO = mix(DARK * DARK, mix(sheet_col(ix.r, l), sheet_col(ix.g, l), m), texture(fog_tex, uv).r);
}
