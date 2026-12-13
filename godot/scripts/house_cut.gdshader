// Материал домов из tools/godot/shanty.py: текстура × цвет вершин, срез по высоте (герой внутри).
// Срез: всё выше cut_y отбрасывается, а изнанка куска (видна в разрезе) красится как торец — стена
// читается толщиной, а не пустой коробкой.
shader_type spatial;
render_mode cull_disabled;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec4 albedo_color : source_color = vec4(1.0);
uniform bool has_albedo = false;
uniform bool has_orm = false;
uniform bool has_normal = false;
uniform float roughness = 0.85;
uniform vec3 rim_color : source_color = vec3(0.42, 0.36, 0.3);
instance uniform float cut_y = 100.0;

varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (wp.y > cut_y) {
		discard;
	}
	if (!FRONT_FACING) {
		ALBEDO = rim_color;
		NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
		ROUGHNESS = 1.0;
	} else {
		vec4 c = albedo_color;
		if (has_albedo) {
			c *= texture(albedo_tex, UV);
		}
		ALBEDO = c.rgb * COLOR.rgb;
		if (has_orm) {
			vec4 o = texture(orm_tex, UV);
			ROUGHNESS = o.g;
			METALLIC = o.b;
			AO = o.r;
		} else {
			ROUGHNESS = roughness;
		}
		if (has_normal) {
			NORMAL_MAP = texture(normal_tex, UV).rgb;
		}
	}
}
