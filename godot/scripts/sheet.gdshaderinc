// Полотно города кусками (scripts/sheet.gd): куски 512 px с каймой в 1 px лежат слоями массива,
// idx_tex: клетка полотна → слой (R фасад, G без крыши, B без стен, A маска домов), own_idx — хозяева предметов.
// Перед #include объявить SHEET_COLOR: для spatial — «source_color, filter_linear», для canvas_item — «filter_linear».
uniform sampler2DArray col_tex : SHEET_COLOR;
uniform sampler2DArray mask_tex : filter_linear;
uniform sampler2DArray house_tex : filter_nearest;   // та же маска: G — номер дома
uniform sampler2D idx_tex : filter_nearest;
uniform vec2 pic_px = vec2(1.0);
uniform float fade[16];               // по домам: насколько снята крыша
uniform sampler2D fog_tex : filter_linear;      // 0 — картины здесь нет
uniform vec2 uv_o = vec2(0.0);        // окно камеры на полотне: uv = uv_o + экран * uv_s
uniform vec2 uv_s = vec2(1.0);
const vec3 DARK = vec3(0.055, 0.045, 0.035);

vec2 sheet_px(vec2 uv) {
	return clamp(uv * pic_px, vec2(0.5), pic_px - 0.5);
}

vec2 sheet_uv(vec2 px) {              // место внутри куска
	return (px - floor(px / 512.0) * 512.0 + 1.0) / 514.0;
}

vec4 sheet_idx(vec2 px) {
	return texelFetch(idx_tex, ivec2(px / 512.0), 0);
}

vec3 sheet_col(float layer, vec2 l) {
	return textureLod(col_tex, vec3(l, layer), 0.0).rgb;
}

float sheet_house(float layer, vec2 l) {   // насколько здесь снята крыша
	return textureLod(mask_tex, vec3(l, layer), 0.0).r
		* fade[int(round(textureLod(house_tex, vec3(l, layer), 0.0).g * 255.0))];
}
