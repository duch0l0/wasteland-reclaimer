// Невидимый 3D-каркас под нарисованным фоном: рисует ровно пиксели картинки,
// но пишет глубину — поэтому герой прячется за нарисованными стенами и мебелью.
// Внутри маски дома картинка плавно переходит в вариант «без крыши» (fade).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

uniform sampler2D ext_tex : source_color, filter_linear;
uniform sampler2D int_tex : source_color, filter_linear;
uniform sampler2D mask_tex : filter_linear;
uniform float fade[16];               // по домам: насколько снята крыша
uniform sampler2D house_tex : filter_nearest;   // G — номер дома
uniform sampler2D fog_tex : filter_linear;      // 0 — картины здесь нет
uniform vec2 uv_o = vec2(0.0);        // окно камеры на полотне: uv = uv_o + экран * uv_s
uniform vec2 uv_s = vec2(1.0);
const vec3 DARK = vec3(0.055, 0.045, 0.035);
// ореол как в Fallout: перед героем (и врагами в бою) в круге каркас уходит во второй, полупрозрачный проход
uniform int spot_n = 0;
uniform vec4 spots[12];               // xy — экран px, z — радиус px, w — глубина по полу: x+z того, кого открываем
uniform bool halo_on = false;         // только крупное: стены, дома, скалы, навесы, баки
instance uniform float cut_y = 100.0;
// куски-предметы с самой картины (paint_objmask.py): R,G пикселя — номер куска; own_tex: пиксель → его хозяин.
// obj_ch 0 — стены и дома: прячут всегда; 1 — 3D-двойник предмета: прячет героя только своими кусками картины,
// поэтому неточный двойник не «стирает» героя пустым полом или соседней вещью за его спиной
uniform sampler2D obj_tex : filter_nearest;
uniform sampler2D own_tex : filter_nearest;
uniform int obj_ch = 0;
instance uniform float own_id = 0.0;

uniform sampler2D open_tex : filter_nearest, hint_default_black;   // «open» локации: на картине голая земля — тут вещи никого не прячут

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
	if (texture(open_tex, uv).r > 0.5) {
		discard;
	}
	if (obj_ch > 0) {
		vec4 o = texture(obj_tex, uv);
		int id = int(round(o.r * 255.0)) + 256 * int(round(o.g * 255.0));
		vec4 w = texture(own_tex, uv);   // хозяин пикселя (town.gd _obj_reconcile, шаг 4)
		float owner = round(w.r * 255.0) + 256.0 * round(w.g * 255.0);
		if (id == 0 || abs(owner - own_id) > 0.5) {
			discard;
		}
	}
	if (halo_on && in_spot(FRAGCOORD.xy)) {
		discard;
	}
	float m = texture(mask_tex, uv).r * fade[int(round(texture(house_tex, uv).g * 255.0))];
	ALBEDO = mix(DARK * DARK, mix(texture(ext_tex, uv).rgb, texture(int_tex, uv).rgb, m), texture(fog_tex, uv).r);
}
