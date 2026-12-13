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
uniform vec2 hero_px = vec2(-9999.0);
// герой на полу: перед ним — всё, что по полу ближе к камере (камера с юго-востока, +x +z), высота не важна
uniform vec3 hero_pos = vec3(-9999.0);
uniform float halo_r = 0.0;
instance uniform float cut_y = 100.0;

varying vec3 wp;

bool in_front() {
	return dot(wp.xz - hero_pos.xz, vec2(0.70710678)) > -0.05;
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float d = length((FRAGCOORD.xy - hero_px) * vec2(1.0, 0.8));
	if (wp.y > cut_y || halo_r <= 0.0 || !in_front() || d >= halo_r) {
		discard;
	}
	vec2 uv = uv_o + SCREEN_UV * uv_s;
	float mk = texture(mask_tex, uv).r;
	vec3 base = mix(texture(ext_tex, uv).rgb, texture(int_tex, uv).rgb, mk * fade[int(round(texture(house_tex, uv).g * 255.0))]);
	vec3 under = mix(base, texture(bare_tex, uv).rgb, mk);
	ALBEDO = mix(DARK * DARK, mix(under, base, smoothstep(halo_r * 0.62, halo_r, d)), texture(fog_tex, uv).r);
}
