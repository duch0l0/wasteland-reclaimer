// Нарисованный фон: снаружи — с крышами, внутри маски дома — вариант без крыши.
shader_type canvas_item;

#define SHEET_COLOR filter_linear
#include "res://scripts/sheet.gdshaderinc"

void fragment() {
	vec2 uv = uv_o + UV * uv_s;
	vec2 px = sheet_px(uv);
	vec4 ix = sheet_idx(px);
	vec2 l = sheet_uv(px);
	float m = sheet_house(ix.a, l);
	COLOR = vec4(mix(DARK, mix(sheet_col(ix.r, l), sheet_col(ix.g, l), m), texture(fog_tex, uv).r), 1.0);
}
