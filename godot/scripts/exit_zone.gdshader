// Выход из сцены: ромбы по клеткам пола светятся цветом (янтарный — в мир, бирюзовый — в соседнюю зону).
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, fog_disabled, shadows_disabled;

uniform vec3 tint : source_color = vec3(1.0, 0.7, 0.25);
uniform vec2 size = vec2(3.0, 5.0);   // метры
uniform vec2 dir = vec2(-1.0, 0.0);   // куда уходят: туда бежит волна и там ярче
uniform float near = 0.0;             // 0 — герой далеко, 1 — рядом или наведена мышь

void fragment() {
	vec2 m = UV * size;
	vec2 c = fract(m * 2.0) - 0.5;                       // клетка 0,5 м
	float edge = max(abs(c.x), abs(c.y));
	float line = smoothstep(0.34, 0.38, edge) * (1.0 - smoothstep(0.42, 0.46, edge));
	float fill = 1.0 - smoothstep(0.30, 0.40, edge);
	vec2 cell = (floor(m * 2.0) + 0.5) / 2.0;
	float along = dot(cell / size - 0.5, dir) + 0.5;     // 0 — у города, 1 — у края
	float wave = 0.5 + 0.5 * sin(along * 5.0 - TIME * 2.4);
	float k = mix(0.45, 1.0, along) * mix(0.6, 1.0, wave) * mix(0.7, 1.15, near);
	ALBEDO = tint;
	ALPHA = clamp((line * 0.75 + fill * 0.28) * k, 0.0, 0.9);
}
