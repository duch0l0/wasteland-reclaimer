shader_type spatial;
// Скала каркаса: тонкие неровные пласты по высоте, потёки и крошка. Цвет плавный — гранями нейросеть рисует «плед».
uniform sampler2D n : repeat_enable, filter_linear_mipmap;
uniform vec3 dark : source_color = vec3(0.40, 0.19, 0.125);
uniform vec3 lite : source_color = vec3(0.64, 0.36, 0.24);
uniform vec3 dust : source_color = vec3(0.60, 0.38, 0.25);
uniform bool mask = false;
varying vec3 w;
varying vec3 wn;
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}
float t2(vec2 p) { return texture(n, p).r; }
void fragment() {
	float bend = (t2(w.xz * 0.03) - 0.5) * 1.6;
	float z = w.y + bend;
	float side = w.x + w.z;
	float band = t2(vec2(0.13, z * 0.16)) * 0.6 + t2(vec2(side * 0.006, z * 0.55)) * 0.4;
	float grit = t2(vec2(side * 0.35, w.y * 0.9)) * 0.5 + t2(vec2(side * 1.3, w.y * 2.6)) * 0.5;
	float drip = t2(vec2(side * 0.22, w.y * 0.03));
	vec3 c = mix(dark, lite, smoothstep(0.25, 0.75, band));
	c *= 0.72 + 0.56 * grit;
	c *= mix(1.0, 0.75, smoothstep(0.55, 0.75, drip));
	float top = smoothstep(0.55, 0.9, normalize(wn).y);
	ALBEDO = mix(c, dust * (0.8 + 0.4 * t2(w.xz * 0.4)), top * 0.85);
	ROUGHNESS = 0.97;
	if (mask) {      // --stonemask: чистая маска камня для вклейки
		ALBEDO = vec3(0.0);
		EMISSION = vec3(40.0, 0.0, 40.0);
	}
}
