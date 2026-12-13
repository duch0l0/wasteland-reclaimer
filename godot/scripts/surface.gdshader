// Стены и крыши без текстур: кирпич, доски, бетон, жесть — рисунок по мировым координатам,
// грязь снизу, выгорание сверху. Режим: 0 кирпич, 1 доски, 2 бетон, 3 профнастил.
shader_type spatial;

uniform vec3 tint : source_color = vec3(0.6, 0.35, 0.25);
uniform int mode = 0;
uniform float wear = 0.5;
uniform sampler2D grit : repeat_enable, filter_linear_mipmap;

varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

void fragment() {
	// координата по грани: горизонталь вдоль стены, вертикаль — высота
	// наклонный скат: волна профнастила идёт поперёк ската (вдоль конька)
	vec2 uv = abs(wn.y) < 0.5 ? (abs(wn.x) > abs(wn.z) ? wp.zy : wp.xy) : (abs(wn.x) > abs(wn.z) ? wp.zx : wp.xz);
	vec3 c = tint;
	float rough = 0.9;
	float metal = 0.0;
	float g = texture(grit, uv * 0.35).r;
	float g2 = texture(grit, uv * 2.1).r;
	if (mode == 0) {
		vec2 b = uv / vec2(0.25, 0.085);
		b.x += step(1.0, mod(b.y, 2.0)) * 0.5;
		vec2 id = floor(b);
		vec2 f = fract(b);
		float mortar = step(f.x, 0.06) + step(f.y, 0.12);
		c *= 0.82 + 0.36 * hash(id);
		c = mix(c, vec3(0.62, 0.58, 0.52), clamp(mortar, 0.0, 1.0) * 0.75);
	} else if (mode == 1) {
		float w = 0.2;
		float id = floor(uv.x / w);
		float seam = step(fract(uv.x / w), 0.05);
		c *= 0.78 + 0.4 * hash(vec2(id, 3.0));
		c *= 0.9 + 0.2 * texture(grit, vec2(uv.x * 4.0, uv.y * 0.4)).r;
		c = mix(c, c * 0.45, seam);
	} else if (mode == 2) {
		c *= 0.85 + 0.25 * g2;
		float joint = step(fract(uv.y / 0.6), 0.02) + step(fract(uv.x / 1.2), 0.012);
		c = mix(c, c * 0.6, clamp(joint, 0.0, 1.0));
	} else {
		float rib = 0.5 + 0.5 * sin(uv.x * 6.2831 / 0.16);
		c *= 0.72 + 0.4 * rib;
		// ржавчина — редкие пятна и потёки от швов, не сплошной узор
		float streak = texture(grit, vec2(uv.x * 3.0, uv.y * 0.25)).r;
		float rust = smoothstep(0.7, 0.95, g * 0.6 + streak * 0.5);
		// латки: листы разного оттенка по 1×2 м
		vec2 sheet = floor(uv / vec2(1.0, 2.0));
		c *= 0.85 + 0.3 * hash(sheet);
		c = mix(c, vec3(0.42, 0.22, 0.12), rust * wear);
		metal = 0.35 * (1.0 - rust);
		rough = mix(0.55, 0.95, rust);
	}
	// грязь у земли и потёки, выгорание сверху
	float dirt = smoothstep(0.7, 0.0, wp.y) * 0.35 + smoothstep(0.6, 0.9, g) * 0.08 * wear;
	c = mix(c, vec3(0.35, 0.29, 0.22), dirt);
	c *= 0.95 + 0.1 * g;
	// торец стены сверху (срез) — светлее: на него падает свет, кладка читается толщиной
	if (wn.y > 0.9 && mode != 3 && wp.y > 0.5) { c = mix(c, vec3(0.7, 0.64, 0.56), 0.35); }
	ALBEDO = c;
	ROUGHNESS = rough;
	METALLIC = metal;
}
