// Нарисованный фон: снаружи — с крышами, внутри маски дома — вариант без крыши.
shader_type canvas_item;

uniform sampler2D ext_tex : filter_linear;
uniform sampler2D int_tex : filter_linear;
uniform sampler2D mask_tex : filter_linear;
uniform float fade[16];               // по домам: насколько снята крыша
uniform sampler2D house_tex : filter_nearest;   // G — номер дома
uniform sampler2D fog_tex : filter_linear;      // 0 — картины здесь нет
uniform vec2 uv_o = vec2(0.0);        // окно камеры на полотне: uv = uv_o + экран * uv_s
uniform vec2 uv_s = vec2(1.0);
const vec3 DARK = vec3(0.055, 0.045, 0.035);

void fragment() {
	vec2 uv = uv_o + UV * uv_s;
	float m = texture(mask_tex, uv).r * fade[int(round(texture(house_tex, uv).g * 255.0))];
	COLOR = vec4(mix(DARK, mix(texture(ext_tex, uv).rgb, texture(int_tex, uv).rgb, m), texture(fog_tex, uv).r), 1.0);
}
