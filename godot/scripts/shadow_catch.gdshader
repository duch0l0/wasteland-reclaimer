// «Ловец тени»: прозрачная земля над картиной, видна только тень солнца от людей и вещей.
// Умножает картину; shadow_to_opacity здесь нельзя — с ним фигуры бледнеют и просвечивают, а тени нет.
shader_type spatial;
render_mode blend_mul, depth_draw_never, ambient_light_disabled, specular_disabled, fog_disabled;

void fragment() {
	ALBEDO = vec3(1.0);
}

void light() {
	if (LIGHT_IS_DIRECTIONAL) {
		DIFFUSE_LIGHT += mix(vec3(0.12, 0.08, 0.05), vec3(1.0), ATTENUATION);
	}
}
