// Ореол как в Fallout: в круге вокруг героя стены и крыша нарисованного дома растворяются —
// там показывается картинка «без стен» (bare): пол за стеной, земля за домом.
// Герой пишет трафарет 7 — поверх него ореол не рисует; каждый пиксель ореола — один раз.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
stencil_mode read, write, compare_not_equal, 7;

#define SHEET_COLOR source_color, filter_linear
#include "res://scripts/sheet.gdshaderinc"
// ореол как в Fallout: перед героем (и врагами в бою) в круге каркас уходит во второй, полупрозрачный проход
uniform int spot_n = 0;
uniform vec4 spots[12];               // xy — экран px, z — радиус px, w — глубина по полу: x+z того, кого открываем
uniform sampler2D sand_tex : source_color, filter_linear, repeat_enable;   // что за скалой, не нарисовано — там песок
instance uniform float cut_y = 100.0;
uniform sampler2D notch_tex : filter_nearest, hint_default_black;   // «notch» локации: низкий пролёт задней стены — срезанный дом тут не прячет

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
	if (cut_y < 50.0 && texture(notch_tex, uv).r > 0.5) {
		discard;
	}
	vec2 px = sheet_px(uv);
	vec4 ix = sheet_idx(px);
	vec2 l = sheet_uv(px);
	float in_house = sheet_house(ix.a, l);
	vec3 base = mix(sheet_col(ix.r, l), sheet_col(ix.g, l), in_house);
	// в доме — картинка «без стен»; на улице — песок сквозь полупрозрачную скалу или крышу
	vec3 sand = mix(base, texture(sand_tex, uv * pic_px / vec2(512.0, 256.0)).rgb * 0.8, 0.62);
	vec3 under = mix(sand, sheet_col(ix.b, l), in_house);
	ALBEDO = mix(DARK * DARK, mix(base, under, k), texture(fog_tex, uv).r);
}
