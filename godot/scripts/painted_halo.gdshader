// Ореол как в Fallout: в круге вокруг героя стены и крыша нарисованного дома растворяются —
// там показывается картинка «без стен» (bare): пол за стеной, земля за домом.
// Герой пишет трафарет 7 — поверх него ореол не рисует; каждый пиксель ореола — один раз.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
stencil_mode read, write, compare_not_equal, 7;

uniform sampler2D ext_tex : source_color, filter_linear;
uniform sampler2D int_tex : source_color, filter_linear;
uniform sampler2D mask_tex : filter_linear;
uniform sampler2D bare_tex : source_color, filter_linear;
uniform float fade[16];               // по домам: насколько снята крыша
uniform sampler2D house_tex : filter_nearest;   // G — номер дома
uniform sampler2D fog_tex : filter_linear;      // 0 — картины здесь нет
uniform vec2 uv_o = vec2(0.0);        // окно камеры на полотне: uv = uv_o + экран * uv_s
uniform vec2 uv_s = vec2(1.0);
const vec3 DARK = vec3(0.055, 0.045, 0.035);
// ореол как в Fallout: перед героем (и врагами в бою) в круге каркас уходит во второй, полупрозрачный проход
uniform int spot_n = 0;
uniform vec4 spots[12];               // xy — экран px, z — радиус px, w — глубина по полу: x+z того, кого открываем
uniform sampler2D sand_tex : source_color, filter_linear, repeat_enable;   // что за скалой, не нарисовано — там песок
uniform vec2 pic_px = vec2(1.0);
instance uniform float cut_y = 100.0;

varying vec3 wp;

// 1 — середина круга, 0 — край или вне круга
float spot_k(vec2 px) {
	float k = -1.0;
	for (int i = 0; i < spot_n; i++) {
		if (spots[i].z > 0.0 && wp.x + wp.z - spots[i].w > -0.07) {
			float d = length((px - spots[i].xy) * vec2(1.0, 0.8)) / spots[i].z;
			if (d < 1.0) {
				k = max(k, 1.0 - smoothstep(0.62, 1.0, d));
			}
		}
	}
	return k;
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float k = spot_k(FRAGCOORD.xy);
	if (wp.y > cut_y || k < 0.0) {
		discard;
	}
	vec2 uv = uv_o + SCREEN_UV * uv_s;
	float mk = texture(mask_tex, uv).r;
	float in_house = mk * fade[int(round(texture(house_tex, uv).g * 255.0))];
	vec3 base = mix(texture(ext_tex, uv).rgb, texture(int_tex, uv).rgb, in_house);
	// в доме — картинка «без стен»; на улице — песок сквозь полупрозрачную скалу или крышу
	vec3 sand = mix(base, texture(sand_tex, uv * pic_px / vec2(512.0, 256.0)).rgb * 0.8, 0.62);
	vec3 under = mix(sand, texture(bare_tex, uv).rgb, in_house);
	ALBEDO = mix(DARK * DARK, mix(base, under, k), texture(fog_tex, uv).r);
}
