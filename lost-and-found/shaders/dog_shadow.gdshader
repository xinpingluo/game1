shader_type spatial;
// Seen only by the sun: gives a flat dog a full-bodied shadow.
render_mode unshaded, cull_disabled;
uniform sampler2D sheet : filter_linear, repeat_disable;
uniform float columns = 24.0;
uniform vec2 cell;

void vertex() {
	UV = (UV + cell) / vec2(columns, 16.0);
}

void fragment() {
	ALPHA = texture(sheet, UV).a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
